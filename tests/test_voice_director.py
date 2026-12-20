import copy
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

from mechanical_video_next import channel_narration, directed_narration as directed
from mechanical_video_next import episode
from mechanical_video_next import joint_timeline as joint
from mechanical_video_next import remotion_build, voice_direction, voice_engines, voice_quality
from scripts.common import ROOT, writejson


class VoiceDirectorTests(unittest.TestCase):
    def test_subtitle_position_keeps_cues_whole_at_cuts(self):
        source = self.root / 'source.mp4'
        source.touch()
        audio = self.root / 'voice.wav'
        audio.touch()
        public = self.root / 'public'
        public.mkdir()
        edit = {'title': '八音盒', 'shots': [{'id': 'score', 'source_start_frame': 0},
                                            {'id': 'gears', 'source_start_frame': 30}],
                'subtitle_center_y': {'score': 0.561}}
        measured = {'narration_audio': joint.binding(audio), 'speech': [
            {'start_sample': 0, 'end_sample': 24000, 'subtitle': '展开谱'},
            {'start_sample': 38400, 'end_sample': 57600, 'subtitle': '跨镜继续'},
            {'start_sample': 57600, 'end_sample': 96000, 'subtitle': '齿轮转动'},
        ]}
        props, _ = episode.edit_props(edit, [source, source], [], public, 'test',
                                      measured=measured, counts=[30, 30])
        self.assertEqual(props['cues'], [
            {'start': 0, 'end': .5, 'text': '展开谱', 'center_y': 0.561},
            {'start': .8, 'end': 1.2, 'text': '跨镜继续'},
            {'start': 1.2, 'end': 2, 'text': '齿轮转动'},
        ])

    def test_ffmpeg_picture_composition_keeps_frames_and_timed_text(self):
        picture, audio, output = (self.root / name for name in ('source.mp4', 'voice.wav', 'cut.mp4'))
        subprocess.run([
            'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=black:size=960x540:rate=30',
            '-frames:v', '9', '-c:v', 'libx264', picture,
        ], check=True)
        subprocess.run([
            'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=sample_rate=48000:duration=0.2', audio,
        ], check=True)
        props = {
            'shots': [{'media': str(picture), 'audio': str(audio), 'seconds': 0.3}],
            'cues': [{'text': '两处搭接', 'start': 0.1, 'end': 0.2}],
            'annotations': [],
        }
        episode.compose_ffmpeg(props, output, self.root / 'ffmpeg.log', preview=True)
        streams = {row['codec_type']: row for row in episode.probe(output)['streams']}
        self.assertEqual(streams['video']['nb_frames'], '9')
        self.assertEqual(streams['audio']['sample_rate'], '48000')
        self.assertAlmostEqual(float(streams['audio']['duration']), 0.3, places=2)
        frames = subprocess.check_output([
            'ffmpeg', '-v', 'error', '-i', output, '-an', '-f', 'framemd5', '-',
        ], text=True)
        hashes = [line.rsplit(',', 1)[-1].strip() for line in frames.splitlines() if not line.startswith('#')]
        self.assertEqual(hashes[0], hashes[-1])
        self.assertNotEqual(hashes[4], hashes[0])

    def test_episode_v7_uses_the_registered_loop_only_when_needed(self):
        song = self.root / 'v7.wav'
        with wave.open(str(song), 'wb') as wav:
            wav.setparams((2, 2, 48000, 0, 'NONE', 'not compressed'))
            wav.writeframes(bytes(4 * 48000))
        catalog = self.root / 'v7.json'
        writejson(catalog, {'source': joint.binding(song), 'loop_samples': [6000, 42000],
                            'loop_crossfade_samples': 2000})
        with patch.object(episode, 'V7_CATALOG', catalog):
            self.assertIsNone(episode.v7_loop(song, .75))
            self.assertEqual(episode.v7_loop(song, 1.2), (6000, 42000, 2000, 1))
            self.assertEqual(episode.v7_loop(song, 2.0), (6000, 42000, 2000, 2))

    def test_recut_reuses_at_speed_interval_of_verified_render(self):
        source = self.root / 'source.mp4'
        subprocess.run([
            'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=1920x1080:rate=30',
            '-frames:v', '8', '-c:v', 'libx264', '-preset', 'ultrafast', source,
        ], check=True)
        ref = joint.binding(source)
        self.assertEqual(episode.recut_picture(self.root, ref, 8, self.root), source.resolve())
        ref['start_frame'] = 3
        with patch.object(episode, 'run_blender') as blender:
            (cut,) = episode.picture_sources(
                self.root, [(None, [], 4)], self.root, shots=[{'picture': ref}], preview_step=5)
        blender.assert_not_called()
        self.assertEqual(episode.recut_picture(self.root, ref, 4, self.root), cut)
        video = episode.probe(cut)['streams'][0]
        self.assertEqual((video['nb_frames'], video['avg_frame_rate']), ('4', '30/1'))
        with self.assertRaisesRegex(ValueError, 'complete 1080p30 frame interval'):
            episode.recut_picture(self.root, ref, 6, self.root)
        with self.assertRaisesRegex(ValueError, 'hash differs'):
            episode.recut_picture(self.root, dict(ref, sha256='wrong'), 4, self.root)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.profile = voice_engines.load_profile(ROOT / 'config/voice-profile.json')
        self.profile['knowledge_terms'] = {'hook': ['门把手'], 'reveal': ['压簧']}
        motion = self.root / 'motion.json'
        motion.write_text('{}')
        self.plan = {
            'frame_count': 120,
            'shots': [{'id': 'wide', 'start_frame': 0, 'end_frame': 120, 'action_views': {'release': 0}}],
            'actions': [{'id': 'release', 'start_frame': 0, 'end_frame': 60, 'source_start_frame': 0,
                         'start_state': {'handle': 'pressed'}, 'end_state': {'handle': 'rest'},
                         'curve': 'native clock', 'constraints': ['fixed pivot'], 'source': joint.binding(motion)}],
            'narration': [{'id': 'hook', 'start_frame': 0, 'deadline_frame': 60,
                           'text': '门把手怎么回正？', 'knowledge_ids': ['hook']},
                          {'id': 'answer', 'start_frame': 61, 'deadline_frame': 120,
                           'text': '看看压簧。', 'knowledge_ids': ['reveal']}],
        }
        self.beats = [
            {'story_purpose': '提出问题', 'emotion': 'curious', 'emotion_intensity': .4,
             'pause_before_ms': 100, 'pause_after_ms': 50, 'speaking_rate': 1.05,
             'segments': [{'segment_id': 'hook', 'action_anchors': [
                 {'action_id': 'release', 'frame': 15, 'phrase': '回正'}]}]},
            {'story_purpose': '指向答案', 'emotion': 'explanatory', 'emotion_intensity': .2,
             'segments': [{'segment_id': 'answer'}]},
        ]

    def direction(self, engine='cosyvoice3'):
        return voice_direction.plan_direction(self.plan, self.beats, self.profile, engine)

    def test_channel_recording_preserves_original_and_only_retakes_bad_group(self):
        lines = ['游标每格差0.05 mm。', '第7格对齐，就要加0.35 mm。', '换到IBM Selectric II的字球。']
        plan = dict(frame_count=180, shots=[dict(id='wide', start_frame=0, end_frame=180)], actions=[],
                    narration=[dict(id=f'line-{i}', text=line, start_frame=(i - 1) * 60,
                                    deadline_frame=i * 60, knowledge_ids=['尺' if i < 3 else '字球'])
                               for i, line in enumerate(lines, 1)])
        good, bad = self.root / 'good.wav', self.root / 'bad.wav'
        for path in (good, bad):
            with wave.open(str(path), 'wb') as wav:
                wav.setparams((1, 2, joint.SAMPLE_RATE, 0, 'NONE', 'not compressed'))
                wav.writeframes(b'\x00\x10' * joint.SAMPLE_RATE)

        def reading(text):
            tokens = list(voice_quality.normalized(text))
            return dict(tokens=tokens, seconds=[index * .025 for index in range(len(tokens))])

        first = '游标每格差零点零五毫米。第七格对齐,就要加零点三五毫米。'
        second = '换到IBM Selectric 二型的字球。'
        cache = dict(inference=dict(speaker_reference_cosine=.8))
        with (patch.object(voice_engines.Synthesizer, 'synthesize', side_effect=[
                  (good, cache), (bad, cache), (good, cache)]) as synthesize,
              patch.object(voice_quality, 'recognize_audio', side_effect=[
                  [reading(first), reading('这段文字与旁白完全无关')], [reading(second)]]),
              patch.object(voice_quality, 'measure_rhythm', return_value=dict(
                  cues=[], internal_low_level_spans_seconds=[], han_per_active_second=5, han_characters=30))):
            measured = channel_narration.record(plan, self.root / 'narration.wav', self.profile,
                                                voice_engines.Synthesizer(), source_root=self.root)

        requests = [item.args[0] for item in synthesize.call_args_list]
        self.assertEqual([item['text'] for item in requests], [first, second, second])
        self.assertEqual([item.get('take') for item in requests], [None, None, channel_narration.RECOVERY_TAKE])
        self.assertEqual(measured['plan'], plan)
        self.assertEqual([caption['text'] for row in measured['speech'] for caption in row['subtitles']], lines)
        self.assertGreater(measured['speech'][0]['subtitles'][1]['offset_samples'], 0)
        self.assertEqual(measured['speech'][1]['start_sample'], 120 * joint.SAMPLES_PER_FRAME)

    def test_story_defaults_and_anchor_validation(self):
        rows = self.direction()['segments']
        self.assertEqual(rows[0]['emphasis_words'], ['门把手'])
        self.assertEqual(rows[0]['target_duration_ms'], 1850)
        self.assertEqual(rows[1]['emphasis_words'], ['压簧'])
        self.beats[0]['segments'][0]['action_anchors'][0]['frame'] = 61
        with self.assertRaisesRegex(ValueError, 'Action anchor'):
            self.direction()

    def test_sensevoice_word_clock_ignores_punctuation_and_special_tokens(self):
        result = {
            'tokens': ['<|zh|>', '松', '开', '，', '松开'],
            'seconds': [0, .15, .27, .40, .75],
        }
        anchors = [{'phrase': '松开'}, {'phrase': '松开', 'occurrence': 2}, {'phrase': '方轴'}]
        self.assertEqual(voice_quality.phrase_observations(result, anchors), [
            {'phrase': '松开', 'offset_ms': 150}, {'phrase': '松开', 'offset_ms': 750},
        ])

    def test_adapters_map_controls_with_explicit_degradations(self):
        row = self.direction()['segments'][0]
        row['pronunciations'] = {'正': 'ZHENG4'}
        cosy, unsupported = voice_engines.controls(row, 'cosyvoice3')
        self.assertIn(voice_engines.PERFORMANCE['curious'], cosy['instruction'])
        self.assertTrue(cosy['instruction'].endswith('<|endofprompt|>'))
        self.assertEqual(cosy['text'], row['text'])
        self.assertEqual(cosy['speed'], 1.05)
        self.assertIn('pronunciation_override_not_mapped_for_cosyvoice3', unsupported)
        self.assertIn('word_emphasis_not_mapped_for_cosyvoice3', unsupported)
        self.assertNotIn('performance_instruction_not_applied', unsupported)
        for emotion in ('neutral', 'surprised'):
            mapped, unsupported = voice_engines.controls(dict(row, emotion=emotion), 'cosyvoice3')
            self.assertIn(voice_engines.PERFORMANCE[emotion], mapped['instruction'])
            self.assertNotIn('performance_instruction_not_applied', unsupported)
        cosy, unsupported = voice_engines.controls(dict(row, direct_performance=False), 'cosyvoice3')
        self.assertEqual(cosy['instruction'], 'You are a helpful assistant.<|endofprompt|>')
        self.assertIn('performance_instruction_not_applied', unsupported)
        with self.assertRaisesRegex(ValueError, 'Neil is archived'):
            voice_engines.controls(row, 'neil')

    @unittest.skipUnless(shutil.which('ffmpeg'), 'requires FFmpeg')
    def test_production_retries_measured_gap_once_and_keeps_pinned_recording(self):
        text = '两边大轮都有七十颗齿'
        sound = b'\x00\x20\x00\xe0' * 28800
        clean = self.root / 'clean.wav'
        hesitant = self.root / 'hesitant.wav'
        for path, gap in ((clean, b''), (hesitant, bytes(2 * 38400))):
            with wave.open(str(path), 'wb') as wav:
                wav.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
                wav.writeframes(sound + gap + sound)

        request = dict(self.direction()['segments'][0], text=text, pause_before_ms=0, pause_after_ms=0)
        spec = {'start_frame': 0, 'deadline_frame': 120}
        primary, alternate = (hesitant, {'key': 'first'}), (clean, {'key': 'second'})
        with patch.object(voice_engines.Synthesizer, 'synthesize', side_effect=[primary, alternate]) as synth:
            with voice_engines.Synthesizer() as service:
                path, receipt = directed.production_take(service, request, self.profile, 'cosyvoice3', spec)
        self.assertEqual(path, clean)
        self.assertEqual(synth.call_count, 2)
        self.assertEqual(synth.call_args.args[0]['speaking_rate'], request['speaking_rate'])
        original = receipt['rhythm_retry']['original']['rhythm']
        self.assertEqual(original['pcm_seconds'], 3.2)
        self.assertAlmostEqual(original['active_estimate_seconds'], 2.4, places=3)
        self.assertIn('pronounced_internal_gap', original['cues'])
        self.assertIsNone(voice_quality.measure_rhythm(clean, 'TT-02用了70齿')['han_per_pcm_second'])

        for slot, expected_calls in ((dict(spec, subtitle_audio_sha256='pinned'), 1),
                                     (dict(spec, deadline_frame=60), 2)):
            with patch.object(voice_engines.Synthesizer, 'synthesize', side_effect=[primary, alternate]) as synth:
                with voice_engines.Synthesizer() as service:
                    path, _ = directed.production_take(service, request, self.profile, 'cosyvoice3', slot)
            self.assertEqual(synth.call_count, expected_calls)
            self.assertEqual(path, hesitant)

    def test_episode_blocks_disclaimer_before_synthesis(self):
        edit = self.root / 'edit.json'
        (self.root / 'narration.txt').write_text('下喷臂从轴心进水。', encoding='utf-8')
        shot = {'labels': [[0, 1, '进水路径示 意']]}
        writejson(edit, {'output': 'arm.mp4', 'shots': [shot]})
        with patch.object(episode, 'measure_narration') as synthesize:
            with self.assertRaisesRegex(ValueError, '免责声明'):
                episode.produce(self.root)
            synthesize.assert_not_called()
        shot['labels'][0][-1] = '下喷臂 · 直径 28 cm'
        writejson(edit, {'output': 'arm.mp4', 'shots': [shot]})
        with patch.object(episode, 'select_visual_pipeline', side_effect=RuntimeError('past text check')):
            with self.assertRaisesRegex(RuntimeError, 'past text check'):
                episode.produce(self.root)

    def test_direct_remotion_render_checks_visible_graphic_fields(self):
        props = self.root / 'props.json'
        with patch.object(remotion_build, 'run') as render:
            for field in ('note', 'formula', 'chapter', 'scienceLabel', 'prefix', 'credit'):
                with self.subTest(field=field):
                    writejson(props, {'shots': [{field: '结构示意'}]})
                    with self.assertRaisesRegex(ValueError, '免责声明'):
                        remotion_build.render(props, 'unused.mp4', 'unused.log')
            render.assert_not_called()
            writejson(props, {'shots': [{'prefix': '转速', 'unit': 'rpm'}]})
            remotion_build.render(props, 'unused.mp4', 'unused.log')
            render.assert_called_once()

    def test_legacy_engine_rejected_before_loading_a_model(self):
        obsolete = 'indextts25'
        direction = self.direction()
        direction['segments'][0]['selected_tts'] = obsolete
        profile_path = self.root / 'old-profile.json'
        writejson(profile_path, dict(self.profile, engines={**self.profile['engines'], obsolete: {}}))
        with self.assertRaisesRegex(ValueError, 'IndexTTS 2.5 is no longer supported'):
            voice_engines.load_profile(profile_path)
        with self.assertRaisesRegex(ValueError, 'IndexTTS 2.5 is no longer supported'):
            voice_direction.validate(direction, self.plan, self.profile)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
    def test_render_failure_pcm_subtitles_timing_and_single_replacement(self):
        sentence = self.root / 'clip.wav'
        directed.ffmpeg('-f', 'lavfi', '-i', 'sine=frequency=431:sample_rate=48000:duration=1.2', sentence)
        picture = self.root / 'picture.mp4'
        directed.ffmpeg('-f', 'lavfi', '-i', 'color=black:size=160x90:rate=30:duration=4',
                        '-c:v', 'libx264', picture)
        direction = self.direction()
        cache = {'engine': 'cosyvoice3', 'inference': {'speaker_reference_cosine': .7},
                 'runtime': {'reference_sha256': 'fixture'}}
        with voice_engines.Synthesizer(models=self.root / 'missing', cache=self.root / 'cache') as service:
            with self.assertRaisesRegex(voice_engines.EngineError, 'Model unavailable'):
                directed.measure(self.plan, direction, self.profile, service, self.root / 'missing.wav')
            with patch.object(service, 'synthesize', side_effect=[
                (sentence, cache), voice_engines.EngineError('worker inference failed'),
            ]) as adapter:
                with self.assertRaisesRegex(voice_engines.EngineError, 'worker inference failed'):
                    directed.measure(self.plan, direction, self.profile, service, self.root / 'failed.wav')
                self.assertEqual([call.args[2] for call in adapter.call_args_list], ['cosyvoice3', 'cosyvoice3'])
                self.assertFalse((self.root / 'failed.wav').exists())
            self.enterContext(patch.object(service, 'engine_identity',
                                          return_value=(None, None, cache['runtime'])))
            with patch.object(service, 'synthesize', return_value=(sentence, cache)) as adapter:
                first = directed.write_audition(self.plan, direction, self.profile, service,
                                                self.root / 'first', picture=picture)
                self.assertEqual(adapter.call_count, 2)
                prior = joint.receipt(self.plan, joint.binding(self.root / 'first/timeline.json'), directed=True)
                retimed = copy.deepcopy(direction)
                retimed['segments'][0]['pause_before_ms'] = 250
                retimed['segments'][0]['target_duration_ms'] = 1700
                adapter.reset_mock()
                replay = directed.write_audition(self.plan, retimed, self.profile, service,
                                                 self.root / 'retimed', prior=prior)
                adapter.assert_not_called()
                self.assertEqual([row['audio'] for row in replay['speech']],
                                 [row['audio'] for row in first['speech']])
                self.assertEqual(replay['speech'][0]['start_sample'], 12000)
                adjusted = copy.deepcopy(direction)
                adjusted['segments'][0]['take'] = 'alternate'
                second = directed.write_audition(self.plan, adjusted, self.profile, service,
                                                 self.root / 'second', prior=prior, segment_id='hook')
                self.assertEqual(adapter.call_count, 1)
        self.assertEqual(first['speech'][0]['start_sample'], 4800)
        self.assertEqual(first['speech'][0]['end_sample'], 62400)
        self.assertEqual(first['speech'][1]['audio'], second['speech'][1]['audio'])
        self.assertTrue(second['speech'][1]['cache']['reused_from_prior'])
        self.assertEqual(joint.pcm_frames(self.root / 'second/narration.wav'), 192000)
        self.assertIn('00:00:00,100 --> 00:00:01,300', (self.root / 'second/narration.srt').read_text())
        self.assertEqual(directed.decoded_video_hash(picture),
                         directed.decoded_video_hash(self.root / 'first/audition.mp4'))
        self.assertEqual(second['quality']['pronunciation'], 'UNKNOWN')
        observations = {'hook': {'audio_sha256': second['speech'][0]['audio']['sha256'],
                                 'text': '门把手怎么回整？', 'phrases': [{'phrase': '回正', 'offset_ms': 400}]}}
        quality = voice_quality.measure_quality(second, adjusted, observations)
        self.assertEqual(quality['rows'][0]['asr_status'], 'NEEDS_REVIEW')
        self.assertEqual(quality['rows'][0]['action_anchors'][0]['delta_ms'], 0)
        self.assertEqual(quality['pronunciation'], 'UNKNOWN')
        observations['hook']['audio_sha256'] = 'stale'
        with self.assertRaisesRegex(ValueError, 'different audio'):
            voice_quality.measure_quality(second, adjusted, observations)

    def test_cache_seals_and_checks_wav_and_receipt(self):
        direction = self.direction()
        row = direction['segments'][0]
        model = self.root / 'model'
        ref = self.root / 'reference.wav'
        identity = model, ref, {'reference_sha256': 'ref', 'weights_bytes': 1}

        def generate(engine, config, model, reference, args, scratch, wav, key, runtime, processing, *, take=None):
            wav.write_bytes(b'fixture PCM')
            return {'engine': engine, 'key': key, 'samples': 310, 'inference': {}, 'runtime': runtime}

        with voice_engines.Synthesizer(cache=self.root / 'cache') as service:
            with patch.object(service, 'engine_identity', return_value=identity):
                with patch.object(service, '_generate', side_effect=generate) as engine:
                    wav, initial = service.synthesize(row, self.profile, 'cosyvoice3')
                    self.assertFalse(initial['cache_hit'])
                    _, repeat = service.synthesize(row, self.profile, 'cosyvoice3')
                    self.assertTrue(repeat['cache_hit'])
                    self.assertEqual(engine.call_count, 1)
                    wav.write_bytes(b'corrupted')
                    _, rebuilt = service.synthesize(row, self.profile, 'cosyvoice3')
                    self.assertFalse(rebuilt['cache_hit'])
                    self.assertEqual(engine.call_count, 2)
                    self.assertEqual(list(wav.parent.glob('tmp-*')), [])

    def test_text_direction_reference_and_model_are_sentence_dependencies(self):
        row = self.direction()['segments'][0]
        original = {'reference_sha256': 'reference-a', 'model_files': {'llm.pt': 'weights-v1'}}

        def generate(engine, config, model, reference, args, scratch, wav, key, runtime, processing, *, take=None):
            wav.write_bytes(b'fixture PCM')
            return dict(engine=engine, key=key, runtime=runtime)

        with voice_engines.Synthesizer(cache=self.root / 'identity') as service:
            with patch.object(service, '_generate', side_effect=generate):
                with patch.object(service, 'engine_identity', side_effect=[
                    (None, None, original), (None, None, original), (None, None, original),
                    (None, None, dict(original, reference_sha256='reference-b')),
                    (None, None, dict(original, model_files={'llm.pt': 'weights-v2'})),
                ]):
                    changed_text = dict(row, text='换一条旁白。')
                    changed_delivery = dict(row, speaking_rate=1.02)
                    keys = [service.synthesize(entry, self.profile, 'cosyvoice3')[1]['key']
                            for entry in (row, changed_text, changed_delivery, row, row)]
        self.assertEqual(len(set(keys)), 5)

    def test_episode_entry_reads_measured_cosyvoice_pcm(self):
        self.plan['shots'][0]['end_frame'] = 60
        self.plan['shots'].append({'id': 'detail', 'start_frame': 60, 'end_frame': 120})
        clip = self.root / 'sentence.wav'
        with wave.open(str(clip), 'wb') as audio:
            audio.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
            audio.writeframes(b'\x40\x00' * 48000)
        direction = self.direction()
        timeline = joint.measure(self.plan, None, self.root / 'master.wav', voice=self.profile['id'],
                                 directed_sentence=lambda row: (clip, {'engine': 'cosyvoice3'}, 4800 if row['id'] == 'hook' else 0, 0))
        timeline.update(voice_direction=direction, actual_engine='cosyvoice3', selected_engine='cosyvoice3')
        writejson(self.root / 'timeline.json', timeline)
        (self.root / 'narration.txt').write_text('门把手怎么回正？\n\n看看压簧。\n', encoding='utf-8')
        edit_path = self.root / 'edit.json'
        edit = {'output': 'test.mp4', 'shots': [{'frames': 60}, {'frames': 60}]}
        writejson(edit_path, dict(edit, directed_timeline='timeline.json'))

        def inspect_picture(directory, speech, work, *, shots, preview_step, coverage, visual_quality, stats):
            self.assertEqual(directory, self.root.resolve())
            self.assertEqual(shots, edit['shots'])
            self.assertIsNone(preview_step)
            self.assertIn(episode.VISUAL_DEFAULTS_SCRIPT.name, visual_quality)
            self.assertEqual([frames for _, _, frames in speech], [60, 60])
            self.assertAlmostEqual(speech[0][1][0]['start'], .1)
            self.assertAlmostEqual(speech[1][1][0]['start'], 1 / 30)
            for audio, _, _ in speech:
                self.assertEqual(joint.pcm_frames(audio), 96000)
            with wave.open(str(joint.bound(timeline['narration_audio'])), 'rb') as master:
                for audio, _, _ in speech:
                    with wave.open(str(audio), 'rb') as shot:
                        self.assertEqual(shot.readframes(96000), master.readframes(96000))
            return ['picture-1', 'picture-2']

        with patch.object(episode, 'measure_narration') as legacy, \
                patch.object(episode.episode_evidence, 'coverage', return_value=({'kind': 'core'}, None)), \
                patch.object(episode, 'picture_sources', side_effect=inspect_picture), \
                patch.object(episode, 'assemble', return_value='video') as assemble:
            self.assertEqual(episode.produce(self.root), 'video')
            legacy.assert_not_called()
            self.assertEqual(assemble.call_args.args[2], ['picture-1', 'picture-2'])
        writejson(edit_path, edit)
        with patch.object(episode, 'load_directed_narration') as directed_load, \
                patch.object(episode, 'measure_narration', return_value=[(clip, [], 60)] * 2) as legacy, \
                patch.object(episode.episode_evidence, 'coverage', return_value=({'kind': 'core'}, None)), \
                patch.object(episode, 'picture_sources'), patch.object(episode, 'assemble', return_value='video'):
            self.assertEqual(episode.produce(self.root), 'video')
            directed_load.assert_not_called()
            legacy.assert_called_once_with(self.root.resolve(), edit, limit=None)
