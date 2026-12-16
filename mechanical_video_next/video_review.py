"""Deterministic review of a real edit, with timecoded evidence and no sensory claims."""

import argparse
from contextlib import ExitStack
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory
import wave

from PIL import Image, ImageChops, ImageStat

from scripts.common import filehash, probe
from . import joint_timeline as joint
from .media_revision import crop_filter, decode_errors, frames
from .qa_images import CACHE, decoded_frames, prepare_contact_sheet, visual_packet

FIELD = 'video_review_version'
VERSION = 1
CHECK_ERRORS = (ValueError, OSError, RuntimeError, KeyError, TypeError, EOFError,
                StopIteration, wave.Error, subprocess.SubprocessError)
FRAME_SIZE = 160 * 90 * 3
CAPABILITY = {
    'picture': 'Decoded frames and ordered reduced-resolution pixel comparisons',
    'audio': 'Decoded PCM comparison against measured narration and any verified mix',
    'continuous_viewing': 'UNKNOWN',
    'perceptual_listening': 'UNKNOWN',
    'semantic_visibility_and_story': 'UNKNOWN',
}


def finding(code, start, end, detail, *, shot=None, status='FAIL'):
    return {
        'code': code, 'status': status, 'shot_id': shot,
        'frame_range': [start, end],
        'time_range': [round(start / joint.FPS, 6), round(end / joint.FPS, 6)],
        'evidence': str(detail),
    }


def status(findings):
    states = {row['status'] for row in findings}
    return 'FAIL' if 'FAIL' in states else 'UNKNOWN' if 'UNKNOWN' in states else 'PASS'


def require_technical_pass(report):
    if report['technical_status'] != 'PASS' or status(report['findings']) != 'PASS':
        raise ValueError('Video Review ' + report['technical_status'] + ': '
                         + '; '.join(row['code'] for row in report['findings']))


def require_current(production, *, pacing_required=False):
    report = production.get('video_review', {})
    films = [row for row in production.get('media', []) if Path(row['path']).suffix.lower() == '.mp4']
    if (report.get('schema_version') != VERSION or len(films) != 1
            or report.get('media') != films[0]):
        raise ValueError('Current exact-media Video Review is missing')
    joint.bound(films[0])
    if pacing_required:
        from . import pacing
        audit = report.get('pacing', {})
        if audit.get('schema_version') != pacing.VERSION or audit.get('media') != films[0]:
            raise ValueError('Current exact-media pacing audit is missing')
        inputs = report.get('inputs', {})
        for key in ('composition', 'render_sources', 'measured_timeline'):
            if key not in inputs:
                raise ValueError('Current pacing audit source is missing: ' + key)
            joint.bound(inputs[key])
        for shot in audit.get('shots', []):
            for track in shot['native_tracks']:
                joint.bound(track['source'])
    require_technical_pass(report)


def write_report(path, report):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf-8') as output:
        temporary = Path(output.name)
        try:
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write('\n')
            output.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def story_findings(plan, blueprint, required_ids):
    picture = {cut['id']: cut for cut in plan['shots']}
    used = {key for shot in blueprint.get('shots', []) if shot['shot_id'] in picture
            for key in shot.get('knowledge_ids', [])}
    for key in sorted(set(required_ids) - used):
        yield finding('story_missing_knowledge', plan['frame_count'], plan['frame_count'], key)
    if joint.integrity(plan):
        from .production_contract import validate_story_moments
        try:
            validate_story_moments(blueprint, blueprint['narrative'])
        except CHECK_ERRORS as error:
            yield finding('story_moment_invalid', 0, plan['frame_count'], error)


def state_findings(plan, states):
    """Review evaluated scalar states on their original source frame clock."""
    cuts = {cut['id']: cut for cut in plan['shots']}
    for check in states:
        cut = cuts[check['shot_id']]
        first, last = check.get('frame_range', [cut['start_frame'], cut['end_frame']])
        source = cut.get('source_start_frame', 0) + first - cut['start_frame']
        values = check['samples'][source:source + last - first]
        if (not cut['start_frame'] <= first < last <= cut['end_frame']
                or len(values) != last - first or not all(math.isfinite(v) for v in values)):
            yield finding('mechanical_state_coverage', first, last, check['id'],
                          shot=cut['id'], status='UNKNOWN')
            continue
        direction = check.get('direction')
        tolerance = check.get('tolerance', 0)
        differences = [b - a for a, b in zip(values, values[1:])]
        if direction is not None:
            if direction not in (-1, 1):
                raise ValueError('Direction must be +1 or -1')
            if direction * (values[-1] - values[0]) <= tolerance:
                yield finding('mechanical_direction', first, last, check['id'], shot=cut['id'])
            elif any(direction * step < -tolerance for step in differences):
                index = next(i for i, step in enumerate(differences, first + 1)
                             if direction * step < -tolerance)
                yield finding('mechanical_direction', index, index + 1, check['id'], shot=cut['id'])
        if 'min_motion_frames' in check or 'max_step' in check:
            steps = list(map(abs, differences))
            moving = sum(step > tolerance for step in steps)
            if moving < check.get('min_motion_frames', 0):
                yield finding('mechanical_action_compressed', first, last,
                              f"{check['id']} has {moving} moving frames", shot=cut['id'])
            for index, step in enumerate(steps, first + 1):
                if step > check.get('max_step', math.inf) + tolerance:
                    yield finding('mechanical_step', index, index + 1,
                                  f"{check['id']} step {step:.6g}", shot=cut['id'])
        previous_hit = -1
        for event in check.get('events', []):
            low, high = event['range']
            hit = next((i for i in range(previous_hit + 1, len(values))
                        if low - tolerance <= values[i] <= high + tolerance), None)
            if hit is None:
                yield finding('mechanical_event_missing', first, last,
                              f"{check['id']} / {event['id']}", shot=cut['id'])
                break
            previous_hit = hit
        if 'continue_from' in check:
            previous = cuts[check['continue_from']]
            if previous['end_frame'] != first:
                raise ValueError('State continuity requires adjacent output windows')
            prior = check.get('previous_samples', check['samples'])
            previous_index = (previous.get('source_start_frame', 0)
                              + previous['end_frame'] - previous['start_frame'] - 1)
            if previous_index >= len(prior) or not math.isfinite(prior[previous_index]):
                yield finding('mechanical_state_coverage', first - 1, first + 1,
                              check['id'], shot=cut['id'], status='UNKNOWN')
                continue
            delta = abs(values[0] - prior[previous_index])
            if delta > check['max_cut_step'] + tolerance:
                yield finding('mechanical_cut_jump', first - 1, first + 1,
                              f"{check['id']} jump {delta:.6g}", shot=cut['id'])


def episode_state_findings(shots, counts, motions, episode, *, coverage=None, indices=None):
    """Map episode picture intervals onto evaluated Blender channels."""
    from . import episode_evidence
    cuts, checks, findings = [], [], []
    cursor = 0
    for index, (shot, count, motion) in enumerate(zip(shots, counts, motions, strict=True)):
        first, last = cursor, cursor + count
        cursor = last
        shot_id = f'shot-{index}'
        reference = shot.get('picture', {})
        offset = (reference.get('start_frame', 0)
                  if reference and (episode / reference['path']).is_file()
                  else shot.get('source_start_frame', 0))
        cuts.append({'id': shot_id, 'logical_id': shot.get('id', shot_id), 'start_frame': first, 'end_frame': last,
                     'source_start_frame': offset})
        if indices is not None and index not in indices:
            continue
        row = coverage[index] if coverage is not None else None
        if row and row['kind'] in episode_evidence.NON_MECHANICAL:
            continue
        if row and row['kind'] == 'graphic':
            for relation, rule in row['relations'].items():
                if not episode_evidence.graphic_relation(shot['graphic'], rule, count):
                    findings.append(dict(finding('graphic_mechanical_relation', first, last, relation,
                                                 shot=shot_id), scope='mechanical'))
            continue
        if row and row['kind'] == 'core':
            requirements = row['relations']
            if not episode_evidence.motion_covers(motion, requirements, offset, count, episode):
                findings.append(dict(finding(
                    'mechanical_relation_unmeasured', first, last, ', '.join(requirements),
                    shot=shot_id, status='UNKNOWN'), scope='mechanical'))
                continue
            for relation, rule in requirements.items():
                source_rule = {'events': rule.get('source_events', ())}
                if (not episode_evidence.events_hold(motion, rule, relation, offset, count)
                        or not episode_evidence.events_hold(motion, source_rule, relation, 0, motion['frames'])):
                    findings.append(dict(finding('mechanical_relation_event', first, last, relation,
                                                 shot=shot_id), scope='mechanical'))
        if motion is None:
            code = 'graphic_mechanical_claims' if 'graphic' in shot else 'mechanical_state_unavailable'
            findings.append(finding(code, first, last, 'Independent evidence coverage required',
                                    shot=shot_id, status='UNKNOWN') | {'scope': 'mechanical'})
            continue
        if motion['frames'] < offset + count:
            findings.append(finding('mechanical_source_interval', first, last,
                                    'Edit exceeds evaluated source', shot=shot_id))
            continue
        for check in shot.get('mechanics', {}).get('source_checks', ()):
            channel = check['channel']
            start, stop = check.get('window', [0, motion['frames']])
            samples = motion['samples'].get(channel)
            if samples is None or not 0 <= start < stop <= motion['frames'] or check.get('continue_from'):
                findings.append(dict(finding('mechanical_source_check_invalid', first, last, channel,
                                             shot=shot_id), scope='mechanical'))
                continue
            source = {'id': shot_id, 'start_frame': 0, 'end_frame': motion['frames']}
            check = dict(check, id=channel, shot_id=shot_id, frame_range=[start, stop],
                         samples=samples[::motion['substeps']])
            for result in state_findings({'shots': [source]}, [check]):
                findings.append(dict(finding(result['code'], first, last, result['evidence'],
                                             shot=shot_id, status=result['status']),
                                     source_frame_range=[start, stop], scope='mechanical'))
        for check in shot.get('mechanics', {}).get('checks', ()):
            channel = check['channel']
            start, stop = check.get('window', [0, count])
            samples = motion['samples'].get(channel)
            if samples is None or not 0 <= start < stop <= count:
                findings.append(finding('mechanical_check_invalid', first, last, channel, shot=shot_id))
                continue
            row = dict(check, id=channel, shot_id=shot_id,
                       frame_range=[first + start, first + stop], samples=samples[::motion['substeps']])
            if 'continue_from' in row:
                if indices is not None and index - 1 not in indices:
                    continue  # Checked against the full timeline during composition.
                previous = motions[index - 1] if index else None
                if row['continue_from'] != f'shot-{index - 1}' or start or previous is None or channel not in previous['samples']:
                    findings.append(finding('mechanical_continuity_source', first, last, channel, shot=shot_id))
                    continue
                row['previous_samples'] = previous['samples'][channel][::previous['substeps']]
            checks.append(row)
    findings.extend(dict(row, scope='mechanical')
                    for row in state_findings({'shots': cuts}, checks))
    return findings, cuts


def valid_sound_witness(witness):
    return (isinstance(witness, dict) and isinstance(witness.get('channel'), str)
            and witness['channel'].startswith('review.')
            and all(isinstance(bounds := witness.get(key), list) and len(bounds) == 2
                    and all(type(value) in (float, int) and math.isfinite(value) for value in bounds)
                    and bounds[0] <= bounds[1] for key in ('previous_range', 'range'))
            and (witness['previous_range'][1] < witness['range'][0]
                 or witness['range'][1] < witness['previous_range'][0]))


def joint_action_findings(document, shots, motions, episode, *, indices=None):

    plan = document['plan']
    sources = {row['id']: row['source'] for row in plan['actions']}
    prior = {}
    for index, (slot, shot, motion) in enumerate(zip(plan['shots'][:len(shots)], shots, motions, strict=True)):
        first, last = slot['start_frame'], slot['end_frame']
        if 'graphic' in shot:
            continue
        if indices is not None and index not in indices:
            for action in slot.get('action_views', {}):
                prior.pop(action, None)
            continue
        for action in slot.get('action_views', {}):
            source = joint.bound(sources[action], root=episode).resolve()
            inputs = (motion or {}).get('binding', {}).get('mechanics', {}).get('inputs', {})
            if inputs.get(str(source)) != sources[action]['sha256']:
                yield dict(finding('mechanical_action_source', first, last, action,
                                   shot=slot['id'], status='UNKNOWN'), scope='mechanical')
                continue
            if action in prior:
                previous_slot, previous = prior[action]
                seam = first - 1
                if not same_action_state(previous_slot, previous, slot, motion, seam):
                    yield dict(finding('mechanical_camera_continuity', first, last, action,
                                       shot=slot['id']), scope='mechanical')
            prior[action] = slot, motion
        for cue in document.get('sounds', ()):
            frame = cue['start_frame']
            if not first <= frame < last:
                continue
            witness = cue['witness']
            step = (motion or {}).get('substeps', 1)
            values = (motion or {}).get('samples', {}).get(witness['channel'], ())
            sample = (frame - first + slot.get('source_start_frame', 0)) * step
            before, after = witness['previous_range'], witness['range']
            if not (step <= sample < len(values)
                    and before[0] <= values[sample - step] <= before[1]
                    and after[0] <= values[sample] <= after[1]):
                yield dict(finding('mechanical_foley_event', frame, frame + 1, cue['event'],
                                   shot=slot['id']), scope='mechanical')


def same_action_state(previous_slot, previous, slot, motion, seam):
    def index(view, value, frame):
        return (frame - view['start_frame'] + view.get('source_start_frame', 0)) * value['substeps']

    if previous == motion and previous_slot.get('source_clock_origin', 0) == slot.get('source_clock_origin', 0):
        return True
    common = previous['samples'].keys() & motion['samples'].keys()
    channels = [key for key in common if key.startswith('review.')]
    # Both render sources may contain handles outside the selected picture ranges.
    for frame in range(seam, slot['start_frame'] + 1):
        left, right = index(previous_slot, previous, frame), index(slot, motion, frame)
        if all(0 <= left < len(previous['samples'][key]) and 0 <= right < len(motion['samples'][key])
               and math.isclose(previous['samples'][key][left], motion['samples'][key][right],
                                abs_tol=1e-5) for key in channels) and channels:
            return True
    return False


def compose_region(crop, region):
    if crop is None or region is None:
        return crop or region
    x, y, width, height = crop
    left, top, w, h = region
    return [x + left * width, y + top * height, w * width, h * height]


def pixel_findings(path, source, first, last, offset, shot, *, region=None, source_region=None):
    """Compare each output frame to its selected source, with spatial tolerance for overlays."""
    count = last - first
    source_region = source_region if source_region is not None else region
    with ExitStack() as cleanup:
        decoders = [
            cleanup.enter_context(frames(file, start / joint.FPS, count / joint.FPS, crop))
            for file, start, crop in ((path, first, region), (source, offset, source_region))
        ]
        output, expected = (process for process, _ in decoders)
        mismatches = []
        black = []
        for index in range(first, last):
            actual_bytes = output.stdout.read(FRAME_SIZE)
            expected_bytes = expected.stdout.read(FRAME_SIZE)
            if len(actual_bytes) != FRAME_SIZE or len(expected_bytes) != FRAME_SIZE:
                return [finding('picture_source_short', index, last, 'Incomplete decoded source or edit. '
                                + decode_errors(*decoders),
                                shot=shot)]
            actual, reference = (Image.frombytes('RGB', (160, 90), data)
                                 for data in (actual_bytes, expected_bytes))
            diff = ImageChops.difference(actual, reference).convert('L')
            # Gross mismatches in the body of the picture. Local overlays and
            # codec noise are handled by independent visual review.
            center = diff.crop((16, 16, 144, 74))
            average = ImageStat.Stat(center).mean[0]
            if average >= 9 and sum(center.histogram()[24:]) >= 0.10 * 128 * 58:
                mismatches.append(index)
                if ImageStat.Stat(actual.convert('L')).mean[0] < 12:
                    black.append(index)
        if any([output.wait(), expected.wait()]):
            return [finding('picture_decode_error', first, last, 'FFmpeg failed decoding the comparison. '
                            + decode_errors(*decoders),
                            shot=shot)]
    return [
        finding(code, start, end, detail, shot=shot)
        for code, indices, detail in (
            ('picture_source_mismatch', mismatches, f'Actual pixels differ from source clock, offset {offset}'),
            ('unexpected_black_picture', black, 'Decoded picture is dark while the expected source is visible'),
        )
        for start, end in contiguous_ranges(indices)
    ]


def contiguous_ranges(indices):
    intervals = []
    for index in indices:
        if intervals and intervals[-1][1] == index:
            intervals[-1][1] += 1
        else:
            intervals.append([index, index + 1])
    return intervals


def scan_media(media):
    """Locate reviewable picture holds and audio gaps even without a Blueprint."""
    path = joint.bound(media)
    streams = probe(path)['streams']
    picture = next(stream for stream in streams if stream['codec_type'] == 'video')
    audio = next((stream for stream in streams if stream['codec_type'] == 'audio'), None)
    duration = float(picture['duration'])
    command = ['ffmpeg', '-hide_banner', '-nostdin', '-v', 'info', '-xerror', '-i', str(path),
               '-map', '0:v:0', '-vf', 'scale=320:-2,freezedetect=n=-45dB:d=1,blackdetect=d=0.15',
               '-fps_mode', 'passthrough']
    if audio:
        command += ['-map', '0:a:0', '-af', 'silencedetect=n=-45dB:d=0.5']
    decoded = subprocess.run(command + ['-f', 'null', '-'], capture_output=True, text=True, check=True)
    events = re.findall(r'\b(freeze|black|silence)_(start|end):\s*(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)',
                        decoded.stderr)
    intervals = {'freeze': [], 'black': [], 'silence': []}
    opened = {}
    ends = {'freeze': duration, 'black': duration, 'silence': float(audio.get('duration', duration)) if audio else 0}
    for kind, edge, raw_time in events:
        time = max(0, min(ends[kind], float(raw_time)))
        if edge == 'start':
            opened[kind] = time
        elif kind in opened:
            intervals[kind].append([opened.pop(kind), time])
    for kind, start in opened.items():
        if kind == 'black' or ends[kind] - start >= {'freeze': 1, 'silence': .5}[kind]:
            intervals[kind].append([start, ends[kind]])
    joint.bound(media)
    return {'media': media, 'picture_seconds': duration, 'audio_present': audio is not None,
            'candidate_intervals_seconds': intervals,
            'method': 'Full FFmpeg decode with freeze, black and silence filters',
            'scope': 'Review cues. Compare holds with authored events and listen to audio in context.'}


def needs_source_clip(cut, shot):
    science = shot.get('science', {})
    return bool(cut.get('action_views') or science.get('disassembly'))


def inspect(media, plan, *, measured=None, playback=None, mix=False, blueprint=None,
            required_ids=(), sources=None, states=(), rendered_cues=None):
    path = joint.bound(media)
    end = plan['frame_count']
    findings = []
    metrics = {}
    actual = 0
    try:
        from .production_contract import validate_formal_duration
        picture = next(row for row in probe(path)['streams'] if row['codec_type'] == 'video')
        actual = int(picture.get('nb_frames', 0))
        validate_formal_duration(blueprint or {}, actual / joint.FPS)
        joint.validate_rendered_film(path, plan)
        metrics['decoded_frames'] = actual
    except CHECK_ERRORS as error:
        located = re.search(r'at frame (\d+)', str(error))
        start = int(located[1]) if located else min(actual, end) if actual != end else 0
        stop = start + 1 if located else max(actual, end)
        findings.append(finding('picture_timeline', start, stop, error))
    if measured is None:
        findings.append(finding('audio_reference_missing', 0, end, 'Measured narration receipt unavailable',
                                status='UNKNOWN'))
    else:
        try:
            metrics['audio'] = joint.validate_rendered_audio(path, plan, measured, playback, mix=mix)
            from .audio_acceptance import verify_speech_silence
            verify_speech_silence(joint.bound(measured['narration_audio']), [
                {'id': line['id'], 'samples': [line['start_sample'], line['end_sample']]}
                for line in measured['speech']
            ])
        except CHECK_ERRORS as error:
            match = re.search(r'(\d+(?:\.\d+)?)s\b', str(error))
            first = min(end - 1, int(float(match[1]) * joint.FPS)) if match else 0
            code = 'audio_reference_mismatch'
            findings.append(finding(code, first, min(end, first + 3) if match else end, error))
        if rendered_cues is None:
            findings.append(finding('caption_schedule_unavailable', 0, end,
                                    'Exact composition cue schedule unavailable', status='UNKNOWN'))
        else:
            expected_cues = joint.cues(measured)
            if len(rendered_cues) != len(expected_cues):
                findings.append(finding('caption_count', 0, end, 'Missing or extra caption cues'))
            end_tolerance = .001 if joint.integrity(plan) else 1 / joint.FPS
            for actual_cue, expected_cue in zip(rendered_cues, expected_cues):
                if (actual_cue['text'] != expected_cue['text']
                        or abs(actual_cue['start'] - expected_cue['start']) > .001
                        or abs(actual_cue['end'] - expected_cue['end']) > end_tolerance):
                    first = math.floor(expected_cue['start'] * joint.FPS)
                    last = math.ceil(expected_cue['end'] * joint.FPS)
                    findings.append(finding('caption_schedule_mismatch', first, last, expected_cue['text']))
    try:
        joint.validate(plan, blueprint.get('shots') if blueprint else None)
    except CHECK_ERRORS as error:
        findings.append(finding('edit_mechanical_timeline', 0, end, error))
    if blueprint:
        findings.extend(story_findings(plan, blueprint, required_ids))
    else:
        findings.append(finding('story_source_missing', 0, end, 'Source story coverage unavailable',
                                status='UNKNOWN'))
    try:
        findings.extend(state_findings(plan, states))
    except CHECK_ERRORS as error:
        findings.append(finding('mechanical_state_invalid', 0, end, error, status='UNKNOWN'))
    sources = sources or {}
    for cut in plan['shots']:
        shot = cut['id']
        first, last = cut['start_frame'], cut['end_frame']
        ref = sources.get(shot)
        if ref is None:
            if cut.get('action_views'):
                findings.append(finding('mechanical_picture_source_missing', first, last, shot,
                                        shot=shot, status='UNKNOWN'))
            continue
        try:
            offset = cut.get('source_start_frame', 0)
            if ref.get('source_start_frame', offset) != offset:
                findings.append(finding('picture_source_offset', first, last, shot, shot=shot))
                continue
            findings.extend(pixel_findings(path, joint.bound(ref), first, last, offset, shot,
                                           region=ref.get('region'), source_region=ref.get('source_region')))
        except CHECK_ERRORS as error:
            findings.append(finding('picture_source_unavailable', first, last, error,
                                    shot=shot, status='UNKNOWN'))
    joint.bound(media)
    return {'schema_version': VERSION, 'media': media, 'technical_status': status(findings),
            'independent_acceptance': 'UNKNOWN', 'capabilities': CAPABILITY,
            'checks': metrics, 'findings': findings}


def require_mechanical_positioning(task, review, production):
    """Require the existing independent QA to evaluate the mechanical brief."""
    from .creative_selection import validate_creative_gate

    films = [row['path'] for row in production['media'] if Path(row['path']).suffix.lower() == '.mp4']
    if len(films) != 1:
        raise ValueError('Mechanical positioning review needs the exact complete moving edit')
    duration = float(probe(films[0])['format']['duration'])
    status = validate_creative_gate(task, review, duration=duration)
    if status != 'PASS':
        raise ValueError('Independent mechanical positioning review is ' + status)


def for_composition(media, blueprint, research, config, public):
    """Read the actual Remotion inputs and compare them with the frozen edit."""
    from .director import validate_action_programs
    from .source_policy import enabled as restricted_sources

    plan = blueprint['timeline']
    end = plan['frame_count']
    measured = None
    playback = None
    cues = None
    sources = {}
    states = []
    findings = []
    science = research['science']
    verified = {row['id'] for row in science['facts'] if row['status'] == 'VERIFIED'}
    required = science.get('required_knowledge_ids', sorted(verified))
    if (not isinstance(required, list) or not required
            or any(not isinstance(key, str) or key not in verified for key in required)):
        findings.append(finding('story_research_scope', 0, end, 'Essential story facts must be verified research IDs'))
        required = sorted(verified)
    inputs = {'source_clips': sources}
    try:
        validate_action_programs(config)
    except CHECK_ERRORS as error:
        findings.append(finding('mechanical_program_clock', 0, end, error))
    try:
        inputs['measured_timeline'] = blueprint['measured_timeline']
        measured = joint.receipt(plan, inputs['measured_timeline'])
        if config.get('audio_mix'):
            from .audio_acceptance import verify_mix
            playback, _ = verify_mix(config['audio_mix'], joint.bound(measured['narration_audio']),
                                     end * joint.SAMPLES_PER_FRAME, check_masking=False)
    except CHECK_ERRORS as error:
        findings.append(finding('audio_input_invalid', 0, end, error))
    try:
        path = joint.bound(media).with_suffix('.props.json')
        inputs['composition'] = joint.binding(path)
        props = json.loads(path.read_text())
        receipt_path = path.with_name(path.name.replace('.props.json', '.review-sources.json'))
        inputs['render_sources'] = joint.binding(receipt_path)
        receipt = json.loads(receipt_path.read_text())
        if (receipt['media']['sha256'] != media['sha256']
                or receipt['props'] != inputs['composition']):
            raise ValueError('Render source receipt differs from the exact MP4 or Remotion props')
        cues = props['cues']
        rows = props['shots']
        actions = {action['id']: action for action in plan['actions']}
        shot_specs = {row['id']: config['shots'][row['shot']] for row in config.get('storyboard', [])}
        film = next(stream for stream in probe(media['path'])['streams'] if stream['codec_type'] == 'video')
        if [row['id'] for row in rows] != [cut['id'] for cut in plan['shots']]:
            findings.append(finding('picture_composition_order', 0, end, 'Remotion cut order differs'))
        for row, cut in zip(rows, plan['shots']):
            first, last = cut['start_frame'], cut['end_frame']
            if round(row['seconds'] * joint.FPS) != last - first:
                findings.append(finding('picture_composition_cut', first, last, cut['id'], shot=cut['id']))
            if not needs_source_clip(cut, shot_specs.get(cut['id'], {})):
                continue
            rendered = receipt['shots'].get(cut['id'])
            if rendered is None:
                if cut.get('action_views') or restricted_sources(config):
                    raise ValueError('Missing mechanical source receipt: ' + cut['id'])
                continue
            source = (public / row['media']).resolve()
            if not source.is_relative_to(public.resolve()):
                raise ValueError('Composition source must stay within the local media cache')
            ref = joint.binding(source)
            if ref['sha256'] != rendered['video']['sha256']:
                findings.append(finding('mechanical_render_source', first, last, cut['id'], shot=cut['id']))
            ref['source_start_frame'] = row.get('mediaStartFrame', 0)
            video = next(stream for stream in probe(source)['streams'] if stream['codec_type'] == 'video')
            ratio = (video['width'] * film['height']) / (video['height'] * film['width'])
            if ratio < .999 or ratio > 1.001:
                width, height = min(1, ratio), min(1, 1 / ratio)
                ref['region'] = [(1 - width) / 2, (1 - height) / 2, width, height]
                ref['source_region'] = [0, 0, 1, 1]
            sources[cut['id']] = ref
            for action_id in cut.get('action_views', []):
                action = actions[action_id]
                for check in action.get('state_checks', {}).get(cut['id'], []):
                    try:
                        state = dict(check, shot_id=cut['id'], action_id=action_id,
                                     source=rendered.get('blender_checks'),
                                     samples=constraint_samples(rendered, check['constraint_index']),
                                     frame_range=[max(first, action['start_frame']),
                                                  min(last, action['end_frame'])])
                        if 'continue_from' in check:
                            previous = receipt['shots'][check['continue_from']]
                            state['previous_samples'] = constraint_samples(
                                previous, check.get('previous_constraint_index', check['constraint_index']))
                        states.append(state)
                    except CHECK_ERRORS + (IndexError,) as error:
                        findings.append(finding('mechanical_state_unavailable', first, last,
                                                error, shot=cut['id'], status='UNKNOWN'))
    except CHECK_ERRORS as error:
        findings.append(finding('composition_evidence_unavailable', 0, end, error, status='UNKNOWN'))
    report = inspect(media, plan, measured=measured, playback=playback, mix=bool(config.get('audio_mix')),
                     blueprint=blueprint, required_ids=required, sources=sources, states=states,
                     rendered_cues=cues)
    report['inputs'] = inputs
    report['findings'].extend(findings)
    report['technical_status'] = status(report['findings'])
    from . import pacing
    if pacing.enabled(blueprint):
        discoveries = {row['id']: row for row in blueprint.get('discoveries', ())}
        report['pacing'] = pacing.analyze(media, plan, blueprint['pacing'], measured=measured,
                                          inputs=inputs, states=states, discoveries=discoveries)
    return report


def constraint_samples(rendered, index):
    native = json.loads(joint.bound(rendered['blender_checks']).read_text())
    return native['checks']['numerical_constraints']['samples'][index]['review_samples']


def episode_cut_points(intervals, timeline_shots, picture_findings):
    """Locate the adjacent decoded frames already checked against their sources."""
    slots = {slot['id']: slot for slot in timeline_shots}
    cuts = []
    for outgoing, incoming in zip(intervals, intervals[1:]):
        frame = incoming['start_frame']
        frames = [frame - 1, frame]
        left = slots.get(outgoing['logical_id'], {})
        right = slots.get(incoming['logical_id'], {})
        shared = sorted(left.get('action_views', {}).keys() & right.get('action_views', {}).keys())
        implicated = [row['code'] for row in picture_findings
                      if any(row['frame_range'][0] <= index < row['frame_range'][1] for index in frames)]
        cuts.append({
            'frames': frames, 'time_seconds': frame / joint.FPS,
            'shots': [outgoing['logical_id'], incoming['logical_id']],
            'shared_actions': shared, 'decoded_source_status': 'FAIL' if implicated else 'PASS',
            'decoded_findings': sorted(set(implicated)), 'visual_continuity': 'UNKNOWN',
        })
    return cuts


def ordered_picture_evidence(media, frame_indices, *, cache_dir=CACHE):
    """Make a timecoded sheet from exact decoded indices on a verified 30 fps edit."""
    source = joint.bound(media)
    video = next((row for row in probe(source)['streams'] if row['codec_type'] == 'video'), {})
    if (video.get('avg_frame_rate') != '30/1' or video.get('r_frame_rate') != '30/1'
            or float(video.get('start_time', 'inf')) != 0):
        raise ValueError('Ordered evidence requires a zero-start 30 fps picture track')
    with decoded_frames(source, video['index'], frame_indices, cache_dir=cache_dir) as paths:
        labels = [f'f{index:04d}   {index / joint.FPS:.3f}s' for index in frame_indices]
        sheet = prepare_contact_sheet(paths, labels=labels, cache_dir=cache_dir)
    joint.bound(media)
    packet = visual_packet(sheets=[sheet])
    return dict(packet, media=media, frame_indices=list(frame_indices), method='ordered_decoded_images',
                continuous_viewing='UNKNOWN')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('media', type=Path)
    parser.add_argument('inputs', nargs='?', type=Path, help='JSON with plan and available review inputs')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    media = joint.binding(args.media)
    if args.inputs is None:
        write_report(args.output, scan_media(media))
        print(args.output)
        return 0
    inputs = json.loads(args.inputs.read_text())
    report = inspect(media, **inputs)
    report['inputs'] = joint.binding(args.inputs)
    write_report(args.output, report)
    print(f"{report['technical_status']} {args.output}")
    return {'PASS': 0, 'FAIL': 1, 'UNKNOWN': 2}[report['technical_status']]


if __name__ == '__main__':
    raise SystemExit(main())
