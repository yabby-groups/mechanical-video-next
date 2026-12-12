"""Build the teardown episode's editable joint timeline."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.episode_evidence import shot_signature

ROOT = Path(__file__).resolve().parent
TITLE = '拆开自动卷收购物袋'
# ID, source script, Blender shot number, edit frames, full source frames, story purpose.
SHOTS = [
    ('opening', 'scene.py', 0, 240, 240, '整只袋子卷回小圆筒'),
    ('open-shell', 'teardown_scene.py', 10, 330, 330, '两片壳沿接缝拉开'),
    ('lift-assembly', 'teardown_extract_scene.py', 11, 345, 345, '整组取出，看清并排的两根导杆'),
    ('bare-assembly', 'explode_scene.py', 17, 285, 285, '分开端盘和双导杆，直视卷轴长槽'),
    ('unwind', 'drive_scene.py', 15, 375, 375, '沿卷轴看到卷簧收紧，布层逐渐变薄'),
    ('rewind', 'drive_scene.py', 16, 360, 360, '卷簧带卷轴回转，布带经过双杆连续卷入'),
    ('reassemble', 'teardown_scene.py', 14, 390, 390, '卷轴组件对准开口并装回'),
    ('close', 'close_scene.py', 9, 315, 524, '合拢后回到外观'),
]
WINDOWS = {
    'opening': [{'free_cm': [42.04, 42.06]}, {'free_cm': [0, .02]}],
    'open-shell': [{'free_cm': [0, .02], 'spring_present': [0, 0]}],
    'lift-assembly': [{'free_cm': [0, .02], 'spring_present': [0, 0]}],
    'bare-assembly': [{'end_spread_cm': [0, .01], 'rod_gap_cm': [.76, .78]},
                      {'end_spread_cm': [5.89, 5.91], 'rod_gap_cm': [3.44, 3.46],
                       'slot_present': [1, 1]}],
    'unwind': [{'free_cm': [0, .02], 'axle_angle': [25, 27], 'spring_present': [1, 1]},
               {'free_cm': [42.04, 42.06], 'axle_angle': [2, 3], 'spring_present': [1, 1]}],
    'rewind': [{'free_cm': [42.04, 42.06], 'radius_cm': [1.48, 1.51],
                'axle_angle': [2, 3], 'spring_present': [1, 1]},
               {'free_cm': [0, .02], 'radius_cm': [2.12, 2.14],
                'axle_angle': [25, 27], 'spring_present': [1, 1]}],
    'reassemble': [{'free_cm': [0, .02], 'spring_present': [0, 0]}],
    'close': [{'free_cm': [0, .02], 'radius_cm': [2.12, 2.14]}],
}


def file_hash(name):
    return sha256((ROOT / name).read_bytes()).hexdigest()


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def captions(line, speech_samples, measured_offsets=None):
    phrases = re.findall(r'[^、，。！？；]+[、，。！？；]?', line)
    if measured_offsets is not None:
        return [dict(text=phrase, offset_samples=offset)
                for phrase, offset in zip(phrases, measured_offsets, strict=True)]
    weights = [len(phrase) + (1.5 if phrase.endswith(('。', '？', '！')) else .3)
               for phrase in phrases]
    return [dict(text=phrase, offset_samples=round(sum(weights[:i])*speech_samples/sum(weights)))
            for i, phrase in enumerate(phrases)]


def main():
    lines = (ROOT / 'narration.txt').read_text().splitlines()
    durations_file = ROOT / 'teardown-speech-lengths.json'
    durations = json.loads(durations_file.read_text()) if durations_file.exists() else {}
    captions_file = ROOT / 'teardown-caption-offsets.json'
    caption_offsets = json.loads(captions_file.read_text()) if captions_file.exists() else {}
    directions, shots, actions, narration, edit, sounds = [], [], [], [], [], []
    coverage = {}
    start = 0
    for i, ((shot, scene, source_shot, planned_frames, source_frames, purpose), line) in enumerate(
            zip(SHOTS, lines, strict=True)):
        previous_id = i + 1 - (i >= 4)
        segment = 'bare-assembly' if shot == 'bare-assembly' else f'teardown-{previous_id}'
        spoken = durations.get(segment, min(planned_frames*1600-16000, len(line)*8500))
        frames = max(planned_frames, ceil(spoken/1600)+15)
        end = start + frames
        dependencies = ['mechanism.py', '../../blender/cinematic.py', 'mechanics_review.py']
        if scene != 'scene.py':
            dependencies.append('scene.py')
        if scene in ('teardown_extract_scene.py', 'drive_scene.py', 'explode_scene.py'):
            dependencies.append('teardown_scene.py')
        evidence = 'teardown.md'
        shots.append(dict(id=shot, start_frame=start, end_frame=end, source_start_frame=0,
                          action_views={shot: 0}))
        actions.append(dict(id=shot, start_frame=start, end_frame=end, source_start_frame=0,
                            source=dict(path=scene, sha256=file_hash(scene)),
                            start_state=purpose, end_state=purpose, curve='连续运动',
                            constraints='织物和圆杆、卷轴保持相对位置'))
        speech_start = start + {'unwind': 20, 'rewind': 10}.get(shot, 4)
        narration.append(dict(id=segment, text=line, start_frame=speech_start, deadline_frame=end - 6,
                              shot_id=shot, knowledge_ids=[shot],
                              subtitles=captions(line, spoken, caption_offsets.get(segment))))
        directions.append(dict(
            segment_id=segment, text=line, story_purpose=purpose, emotion='neutral',
            emotion_intensity=.25, delivery_style='近距离观察正在发生的动作，语气自然克制，短句之间轻停顿',
            speaking_rate=1.04, emphasis_words=[], pause_before_ms=0, pause_after_ms=0,
            target_duration_ms=(end-6-speech_start)*1000//30, scene_id=shot, voice_id='junge-mandarin-v1',
            selected_tts='cosyvoice3', review_required=True))
        cut = dict(id=shot, scene=scene, scene_shot=source_shot, frames=frames,
                   scene_inputs=dependencies, mechanics=dict(evidence=evidence))
        if source_frames != frames:
            cut['source_frames'] = max(source_frames, frames)
        if shot == 'open-shell':
            cut['labels'] = [[.45, 3.8, '三维拆解 · 据结构图复原']]
        if scene == 'drive_scene.py':
            cut['labels'] = [[0., frames/30, '卷簧回卷示意']]
        if shot == 'bare-assembly':
            cut['labels'] = [[.2, 4.4, '卷轴组件拆解'], [4.4, 8.8, '端盘 × 2 · 开槽卷轴 · 导杆 × 2']]
        edit.append(cut)
        signature = shot_signature(ROOT, dict(cut, source_start_frame=0), i, line)
        channels = sorted({key for row in WINDOWS[shot] for key in row})
        if scene == 'drive_scene.py':
            channels += ['spring_length_cm', 'spring_inner_error_cm', 'spring_outer_error_cm',
                         'core_clearance_cm', 'roller1_clearance_cm', 'roller2_clearance_cm']
        relation = 'exploded' if shot == 'bare-assembly' else 'mechanism'
        coverage[signature] = dict(kind='core', relations={relation: dict(
            channels=channels, events=[dict(ranges=row, hold_frames=2) for row in WINDOWS[shot]])})
        if shot == 'opening':
            sounds.append(dict(action_id=shot, kind='contact', event='拉片到达壳口',
                               start_frame=start+179, end_frame=start+182, witness=dict(
                                   channel='review.mechanism.free_cm',
                                   previous_range=[1e-6, .01], range=[0, 0])))
        start = end
    write('timeline.json', dict(plan=dict(shots=shots, actions=actions, narration=narration,
                                         frame_count=start), sounds=sounds))
    write('voice_direction.json', dict(schema_version=1, script_feedback=[], segments=directions))
    write('edit.json', dict(title=TITLE, output=f'{TITLE}-回卷修订.mp4', visual_pipeline=1, composition='ffmpeg',
                            bgm='assets/audio/bgm/君哥拆机器-V7.wav', timeline='timeline.json',
                            voice_direction='voice_direction.json', preview_step=5, shots=edit))
    write('mechanics-plan.json', dict(
        evidence=dict(path='teardown.md', sha256=file_hash('teardown.md')),
        verifier_sha256=file_hash('mechanics_review.py'),
        claims={'mechanism': dict(
            source='中央卷轴、双圆杆的结构图及卷簧回卷示意的 Blender 网格求值',
            quote='布带穿过双杆间隙。示意中，卷簧外端固定，内端随轴转动。',
            expectation='检查织物净距、布长、卷径、卷轴转向、卷簧长度和端点。'),
            'exploded': dict(
                source='参考图右下的轴组',
                quote='一根带长槽的中央卷轴、轴向两端圆盘及靠出袋口的两根平行圆杆',
                expectation='检查端盘沿轴分离、两根导杆拉开和槽口露出。')},
        shots=coverage))


if __name__ == '__main__':
    main()
