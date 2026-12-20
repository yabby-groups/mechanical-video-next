"""The Blueprint's joint 30 fps picture/action and 48 kHz speech timeline."""

import json
import math
from fractions import Fraction
from pathlib import Path
import wave

from scripts.common import ROOT, check_output, filehash, probe, read_input_json

FIELD = 'timeline_policy_version'
VERSION = 1
FPS = 30
SAMPLE_RATE = 48000
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS
INTEGRITY = 'film_integrity_version'


def integrity(plan):
    value = plan.get(INTEGRITY, 0)
    if type(value) is not int or value not in (0, 1):
        raise ValueError('Unsupported film integrity policy')
    return bool(value)


def enabled(data):
    value = data.get(FIELD, 0)
    if type(value) is not int or value not in (0, VERSION):
        raise ValueError('Unsupported timeline policy')
    return bool(value)


def binding(path):
    return {'path': str(Path(path).resolve()), 'sha256': filehash(path)}


def bound(ref, *, root=ROOT):
    path = root / ref['path']
    if not path.is_file() or filehash(path) != ref['sha256']:
        raise ValueError('Timeline source is missing or changed: ' + str(path))
    return path


def frame_number(seconds):
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds):
        raise ValueError('Invalid picture time')
    frames = round(seconds * FPS)
    if frames < 0 or abs(frames - seconds * FPS) > 1e-6:
        raise ValueError('Picture times must be on the 30 fps grid')
    return frames


def interval(row, limit, end='end_frame'):
    start, stop = row.get('start_frame'), row.get(end)
    if type(start) is not int or type(stop) is not int or not 0 <= start < stop <= limit:
        raise ValueError('Invalid frame interval: ' + str(row.get('id')))
    return start, stop


def validate(plan, blueprint_shots=None, *, source_root=ROOT, check_sources=True):
    locked = integrity(plan)
    count = plan.get('frame_count')
    if type(count) is not int or count < 1:
        raise ValueError('Joint timeline needs positive output frames')
    shots, speech, actions = (plan.get(field) for field in ('shots', 'narration', 'actions'))
    if not isinstance(shots, list) or not shots or not isinstance(speech, list) or not isinstance(actions, list):
        raise ValueError('Joint timeline needs ordered picture, narration and action tracks')
    for rows in (shots, speech, actions):
        ids = [row.get('id') for row in rows]
        if any(not isinstance(key, str) or not key.strip() for key in ids) or len(set(ids)) != len(ids):
            raise ValueError('Timeline rows require unique IDs within their track')
    cursor = 0
    for shot in shots:
        start, stop = interval(shot, count)
        offset = shot.get('source_start_frame', 0)
        if start != cursor or type(offset) is not int or offset < 0:
            raise ValueError('Picture track needs contiguous output ranges and valid source offsets')
        cursor = stop
    if cursor != count:
        raise ValueError('Picture track must cover the entire film')
    if blueprint_shots is not None:
        expected = [(s['shot_id'], *(frame_number(t) for t in s['time_range'])) for s in blueprint_shots]
        actual = [(s['id'], s['start_frame'], s['end_frame']) for s in shots]
        if expected != actual:
            raise ValueError('Joint timeline cuts differ from Blueprint')
    cursor = 0
    for segment in speech:
        start, deadline = interval(segment, count, 'deadline_frame')
        words = segment.get('text')
        knowledge = segment.get('knowledge_ids')
        if (start < cursor or not isinstance(words, str) or not words.strip()
                or not isinstance(knowledge, list) or not knowledge
                or not all(isinstance(key, str) and key.strip() for key in knowledge)):
            raise ValueError('Speech slots need ordered non-overlapping windows, text and knowledge')
        cursor = deadline
    action_intervals = {}
    for action in actions:
        start, stop = interval(action, count)
        source_start = action.get('source_start_frame')
        if (type(source_start) is not int or source_start < 0
                or not all(action.get(key) for key in ('start_state', 'end_state', 'curve', 'constraints'))):
            raise ValueError('Action needs its own source clock, endpoint states, curve and constraints')
        if locked:
            if (type(action.get('source_end_frame')) is not int
                    or action['source_end_frame'] - source_start != stop - start):
                raise ValueError('Mechanical event is compressed, extended or truncated: ' + action['id'])
            for field in ('input', 'direction', 'transmission', 'intermediate_state', 'contact', 'knowledge_id'):
                if not isinstance(action.get(field), str) or not action[field].strip():
                    raise ValueError(f'Mechanical event {action["id"]} requires {field}')
            if action_intervals and start < next(reversed(action_intervals.values()))[0]:
                raise ValueError('Mechanical events must be in output order')
        if check_sources:
            action_source(action, locked=locked, source_root=source_root)
        action_intervals[action['id']] = (start, stop, source_start)
    for shot in shots:
        start, stop = interval(shot, count)
        expected = {key: source_frame + max(0, start - left)
                    for key, (left, right, source_frame) in action_intervals.items()
                    if start < right and stop > left}
        origin = shot.get('source_clock_origin', 0)
        if (type(origin) is not int or shot.get('action_views', {}) != expected
                or any(frame != origin + shot.get('source_start_frame', 0)
                       + max(0, action_intervals[key][0] - start) for key, frame in expected.items())):
            raise ValueError('Action clock discontinuity at shot ' + shot['id'])
    return plan


def action_source(action, *, locked, source_root):
    source = bound(action['source'], root=source_root)
    if locked:
        from .science_shots import source_binding
        source_binding(action.get('evidence'))
    return source


def validate_rendered_film(path, plan, *, require_audio=True):
    """Check the actual video clock and decode both streams through the last beat."""
    streams = probe(path)['streams']
    videos = [stream for stream in streams if stream['codec_type'] == 'video']
    if len(videos) != 1:
        raise ValueError('The complete film needs exactly one picture track')
    video = videos[0]
    duration = plan['frame_count'] / FPS
    if (video.get('avg_frame_rate') != '30/1'
            or video.get('r_frame_rate') != '30/1'
            or video.get('nb_frames') != str(plan['frame_count'])
            or abs(float(video.get('start_time', 'inf'))) > 1e-6
            or abs(float(video.get('duration', 'inf')) - duration) > 1e-6):
        raise ValueError('Actual MP4 picture clock differs from the complete joint timeline')
    audio_stream = '0:a:0' if require_audio else '0:a:0?'
    progress = check_output(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path),
                                        '-map', '0:v:0', '-map', audio_stream, '-fps_mode', 'passthrough',
                                        '-nostats', '-progress', 'pipe:1', '-f', 'null', '-'], text=True)
    frames = [int(line.split('=', 1)[1]) for line in progress.splitlines() if line.startswith('frame=')]
    if not frames or frames[-1] != plan['frame_count']:
        raise ValueError('Decoded frames differ from the complete joint picture track')
    validate_decoded_picture_clock(path, plan['frame_count'], video['time_base'])
    return video


def validate_decoded_picture_clock(path, frame_count, time_base):
    timestamps = json.loads(check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_frames',
        '-show_entries', 'frame=pts', '-of', 'json', str(path),
    ]))['frames']
    ticks_per_frame = 1 / (FPS * Fraction(time_base))
    if len(timestamps) != frame_count:
        raise ValueError('Decoded picture timestamps differ in count from the joint track')
    for index, frame in enumerate(timestamps):
        if abs(frame.get('pts', math.inf) - index * ticks_per_frame) > Fraction(1, 2):
            raise ValueError(f'Decoded picture timestamps leave the joint 30 fps clock at frame {index}')


def validate_rendered_audio(path, plan, measured, playback=None, *, mix=False):
    from .audio_acceptance import compare_waveforms, decode_aac

    expected_samples = plan['frame_count'] * SAMPLES_PER_FRAME
    samples, identity = decode_aac(path, expected_samples)
    if playback is None:
        playback = bound(measured['narration_audio'])
    comparison = compare_waveforms(playback, samples, identity['audio_pcm_format']['channels'],
                                   measured, expected_samples, mix=mix)
    return {'pcm': identity, 'waveform': comparison}


def validate_source_clip(path, source_start, frame_count):
    """Source windows use output frames, including for lower-rate animatics."""
    video = next(stream for stream in probe(path)['streams'] if stream['codec_type'] == 'video')
    try:
        rate = Fraction(video['avg_frame_rate'])
        count = int(video['nb_frames'])
    except (ValueError, ZeroDivisionError, KeyError):
        rate, count = 0, 0
    duration = video.get('duration')
    track = Fraction(duration) if duration not in (None, 'N/A') else 0
    if rate > 0 and count > 0:
        samples = count / rate
        track = min(track, samples) if track > 0 else samples
    # ffprobe publishes decimal seconds to six places and may round down.
    if (type(source_start) is not int or type(frame_count) is not int or source_start < 0
            or frame_count < 1 or track <= 0 or Fraction(source_start + frame_count, FPS) > track + Fraction(1, 1_000_000)):
        raise ValueError(f'Picture source does not cover the selected output interval: {path}')


def pcm_frames(path):
    with wave.open(str(path), 'rb') as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            raise ValueError('Expected mono 48 kHz 16-bit speech PCM')
        return audio.getnframes()


def measure(plan, sentence, output, *, directed_sentence=None, voice='Neil', source_root=ROOT):
    """Place complete measured utterances. Overruns leave the visual plan unchanged."""
    validate(plan, source_root=source_root)
    from .text_layout import load_style, measure_text
    style = load_style()
    box = style['subtitle']['safe_box']
    measured = []
    for row in plan['narration']:
        subtitle = row.get('subtitle', row['text'])
        start = row['start_frame'] * SAMPLES_PER_FRAME
        deadline = row['deadline_frame'] * SAMPLES_PER_FRAME
        if directed_sentence is None:
            wav, cache = sentence(row['text'])
        else:
            wav, cache, before, after = directed_sentence(row)
            if min(before, after) < 0:
                raise ValueError('Directed pauses must be nonnegative')
            start += before
            deadline -= after
        stop = start + pcm_frames(wav)
        if stop > deadline:
            need = (stop - start) / SAMPLE_RATE
            budget = (row['deadline_frame'] - row['start_frame']) / FPS
            raise ValueError(f'{row["id"]}: measured speech takes {need:.3f}s in a {budget:.3f}s slot. '
                             'Give the complete recording more time in the joint edit.')
        subtitles = row.get('subtitles', [{'text': subtitle, 'offset_samples': 0}])
        if (not isinstance(subtitles, list) or not subtitles
                or any(not isinstance(item, dict) or not isinstance(item.get('text'), str)
                       or not item['text'].strip() or '\n' in item['text']
                       or measure_text(item['text'], style=style)['width'] > box[2] - box[0]
                       or type(item.get('offset_samples')) is not int for item in subtitles)):
            raise ValueError('Rewrite or split the subtitle with measured timing: ' + row['id'])
        offsets = [item['offset_samples'] for item in subtitles]
        if offsets[0] != 0 or offsets != sorted(set(offsets)) or offsets[-1] >= stop - start:
            raise ValueError('Subtitle split leaves the measured utterance: ' + row['id'])
        if 'subtitles' in row and ''.join(item['text'] for item in subtitles) != row['text']:
            raise ValueError('Split subtitles must match the spoken wording: ' + row['id'])
        audio = binding(wav)
        if row.get('subtitle_audio_sha256', audio['sha256']) != audio['sha256']:
            raise ValueError('Subtitle timing belongs to a different recording: ' + row['id'])
        measured.append(dict(id=row['id'], text=row['text'], subtitle=subtitle, subtitles=subtitles, start_sample=start,
                             end_sample=stop, audio=audio, cache=cache))
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output.with_suffix('.tmp.wav')), 'wb') as master:
        master.setparams((1, 2, SAMPLE_RATE, 0, 'NONE', 'not compressed'))
        cursor = 0
        for row in measured:
            master.writeframesraw(bytes(2 * (row['start_sample'] - cursor)))
            with wave.open(str(bound(row['audio'])), 'rb') as clip:
                master.writeframesraw(clip.readframes(clip.getnframes()))
            cursor = row['end_sample']
        master.writeframesraw(bytes(2 * (plan['frame_count'] * SAMPLES_PER_FRAME - cursor)))
    output.with_suffix('.tmp.wav').replace(output)
    return dict(schema_version=2, timeline_policy_version=VERSION, voice=voice, fps=FPS,
                frame_count=plan['frame_count'], seconds=plan['frame_count'] / FPS,
                shots=plan['shots'], plan=plan, speech=measured, narration_audio=binding(output),
                listening='UNKNOWN')


def receipt(plan, ref, *, directed=False):
    data = read_input_json(bound(ref))
    from .channel_narration import BASIS, specs
    continuous = data.get('synthesis_basis') == BASIS
    expected = specs(plan, {}) if continuous else plan['narration']
    pauses = [(0, 0)] * len(expected)
    if directed or (data.get('actual_engine') == 'cosyvoice3' and plan['narration']):
        from .voice_direction import require_engine
        requests = data['voice_direction']['segments']
        if data['actual_engine'] == 'cosyvoice3':
            require_engine(data.get('selected_engine'))
            for request in requests:
                require_engine(request['selected_tts'])
            if any(row.get('cache', {}).get('engine') != 'cosyvoice3' for row in data['speech']):
                raise ValueError('Measured speech must come from CosyVoice throughout the track')
        elif data['actual_engine'] != 'neil':
            require_engine(data['actual_engine'])
        if [row['segment_id'] for row in requests] != [row['id'] for row in expected]:
            raise ValueError('Directed receipt differs from the approved narration')
        if data.get('synthesis_basis') != 'archived original Neil PCM':
            pauses = [(row['pause_before_ms'] * 48, row['pause_after_ms'] * 48) for row in requests]
    source = bound(data['narration_audio'])
    if (data.get('plan') != plan or (data.get('actual_engine') != 'cosyvoice3' and data.get('voice') != 'Neil' and not directed)
            or len(data['speech']) != len(expected)
            or pcm_frames(source) != plan['frame_count'] * SAMPLES_PER_FRAME):
        raise ValueError('Measured speech timeline differs from the approved joint plan')
    cursor = 0
    with wave.open(str(source), 'rb') as master:
        for spec, clip, (before, after) in zip(expected, data['speech'], pauses, strict=True):
            start = spec['start_frame'] * SAMPLES_PER_FRAME + before
            wav = bound(clip['audio'])
            length = pcm_frames(wav)
            stop = start + length
            subtitles = clip.get('subtitles', [{'text': clip['subtitle'], 'offset_samples': 0}])
            if continuous:
                offsets = [part['offset_samples'] for part in subtitles]
                if (before or after or not offsets or offsets[0] != 0
                        or any(type(offset) is not int for offset in offsets)
                        or offsets != sorted(set(offsets)) or offsets[-1] >= length
                        or ''.join(part['text'] for part in subtitles) != spec['text']):
                    raise ValueError('Continuous captions differ from the approved narration or recording')
            elif subtitles != spec.get('subtitles', [{'text': spec.get('subtitle', spec['text']),
                                                     'offset_samples': 0}]):
                raise ValueError('Measured subtitles differ from the plan')
            if (clip['id'] != spec['id'] or clip['text'] != spec['text']
                    or clip['subtitle'] != spec.get('subtitle', spec['text'])
                    or spec.get('subtitle_audio_sha256', clip['audio']['sha256']) != clip['audio']['sha256']
                    or clip['start_sample'] != start or clip['end_sample'] != stop
                    or start < cursor or min(before, after) < 0
                    or stop + after > spec['deadline_frame'] * SAMPLES_PER_FRAME):
                raise ValueError('Measured speech interval differs from the plan')
            with wave.open(str(wav), 'rb') as original:
                if any(master.readframes(start - cursor)) or master.readframes(length) != original.readframes(length):
                    raise ValueError('Continuous master differs from the measured speech clips')
            cursor = stop
        if any(master.readframes(master.getnframes() - cursor)):
            raise ValueError('Unexpected samples after the last utterance')
    return data


def archived_narration(path, plan=None):
    """Open a sealed legacy master for archive replay, with a migration message if absent."""
    path = Path(path)
    if not path.is_file():
        raise ValueError('Archived Neil PCM is missing. Re-measure the script with the production CosyVoice profile.')
    document = read_input_json(path)
    return receipt(document['plan'] if plan is None else plan, binding(path))


def cues(data):
    result = []
    for row in data['speech']:
        parts = row.get('subtitles', [{'text': row['subtitle'], 'offset_samples': 0}])
        stops = [row['start_sample'] + part['offset_samples'] for part in parts[1:]]
        for part, stop in zip(parts, [*stops, row['end_sample']], strict=True):
            result.append({'start': (row['start_sample'] + part['offset_samples']) / SAMPLE_RATE,
                           'end': stop / SAMPLE_RATE, 'text': part['text']})
    return result


def overlapping_texts(plan, shot_id):
    shot = next(s for s in plan['shots'] if s['id'] == shot_id)
    return [row['text'] for row in plan['narration']
            if row['start_frame'] < shot['end_frame'] and row['deadline_frame'] > shot['start_frame']]


def shot_narration(document, shot):
    if not enabled(document):
        return shot.get('narration', [])
    return overlapping_texts(document['timeline'], shot['shot_id'])
