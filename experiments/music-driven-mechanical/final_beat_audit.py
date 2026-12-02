"""Measure cut and accent timing directly from an encoded film."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy import ndimage, signal

from music import analyze, decode, digest, save

WIDTH, HEIGHT = 192, 108


def probe(media, selector, *entries):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', selector, *entries,
        '-of', 'json', str(media),
    ]))


def picture(media):
    data = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-i', str(media), '-map', '0:v:0',
        '-vf', f'scale={WIDTH}:{HEIGHT}:flags=area,format=gray', '-fps_mode', 'passthrough',
        '-f', 'rawvideo', '-',
    ])
    pixels = np.frombuffer(data, np.uint8).reshape(-1, HEIGHT, WIDTH)
    stamps = probe(media, 'v:0', '-show_frames',
                   '-show_entries', 'frame=best_effort_timestamp_time')['frames']
    pts = np.array([float(frame['best_effort_timestamp_time']) for frame in stamps])
    if len(pts) != len(pixels) or len(pts) < 2 or (np.diff(pts) <= 0).any():
        raise ValueError('Expected matching decoded frames with increasing presentation timestamps')
    return pixels, pts


def coherent_translation(before, after, jump):
    """Check whether motion registration explains most of the spatial jump."""
    left = before - ndimage.gaussian_filter(before, 4)
    right = after - ndimage.gaussian_filter(after, 4)
    correlation = signal.fftconvolve(right, left[::-1,::-1], mode='same')
    cy, cx = np.array(correlation.shape)//2
    radius = min(cx,cy)//2
    region = correlation[cy-radius:cy+radius+1,cx-radius:cx+radius+1]
    y, x = np.unravel_index(np.argmax(region),region.shape)
    dy, dx = int(y)-radius,int(x)-radius
    if abs(dx)+abs(dy) < 2:
        return False
    height,width = before.shape
    rows = slice(max(dy,0),min(height,height+dy))
    cols = slice(max(dx,0),min(width,width+dx))
    aligned = np.roll(before,(dy,dx),axis=(0,1))
    residual = abs(aligned[rows,cols]-after[rows,cols]).mean()
    return bool(residual < .11 and residual < .38*jump)


def cut_candidates(pixels, pts):
    """Separate persistent spatial discontinuities from motion and exposure."""
    softened = ndimage.gaussian_filter(pixels.astype(np.float32), sigma=(0, 1.4, 1.4))
    level = softened.mean(axis=(1,2), keepdims=True)
    contrast = softened.std(axis=(1,2), keepdims=True)
    structure = (softened-level) / np.maximum(contrast, 5)
    jumps = np.abs(np.diff(structure, axis=0)).mean(axis=(1,2))
    brightness = abs(np.diff(level[:,0,0]))
    results = []
    candidates = np.flatnonzero((jumps > .16) | (brightness > 7))
    for index in candidates:
        left = jumps[max(0,index-4):index]
        right = jumps[index+1:index+5]
        background = float(np.median(np.r_[left,right])) if len(left)+len(right) else 0
        ratio = float(jumps[index]/max(background, .035))
        next_index = min(index+2,len(structure)-1)
        previous_index = max(index-1,0)
        repeat_distance = float(abs(structure[next_index]-structure[previous_index]).mean())
        persistent = repeat_distance > float(jumps[index])*.54
        if jumps[index] > .16 and ratio > 2.25 and persistent and coherent_translation(
                structure[index], structure[index+1], jumps[index]):
            kind = 'registered_motion_candidate'
        elif jumps[index] > .30 and ratio > 2.25 and persistent:
            kind = 'hard_cut'
        elif brightness[index] > 7 and (jumps[index] <= .30 or not persistent):
            kind = 'light_or_flash_candidate'
        elif ratio > 2.25:
            kind = 'isolated_change_review'
        else:
            kind = 'continuous_motion_candidate'
        results.append(dict(frame=int(index+1), time=float(pts[index+1]), kind=kind,
                            structure_jump=float(jumps[index]), context_ratio=ratio,
                            cross_boundary_distance=repeat_distance,
                            luminance_jump=float(brightness[index]),
                            visual_strength='high' if jumps[index] >= .7 else
                            'medium' if jumps[index] >= .35 else 'low'))
    return results


def pulse_grid(analysis):
    """Infer a pulse lattice from bass arrivals, independently of the edit."""
    candidates = analysis['tempo_candidates']
    impacts = analysis['low_frequency_impacts']
    if not candidates or len(impacts) < 4 or candidates[0]['correlation'] < .08:
        return None
    strength = np.array([impact['strength'] for impact in impacts])
    time = np.array([impact['time'] for impact in impacts])
    threshold = np.quantile(strength, .53)
    strength = np.maximum(strength-.72*threshold, 0)
    # Track the strongest periodicity with a continuous period refinement.
    fits = []
    for candidate in candidates:
        if candidate['correlation'] < .08:
            continue
        nominal = 60/candidate['bpm']
        periods = np.linspace(nominal*.987, nominal*1.013, 181)
        phases = np.exp(2j*np.pi*time[None,:]/periods[:,None]) @ strength
        index = int(np.argmax(np.abs(phases)))
        period = float(periods[index])
        anchor = float(np.angle(phases[index])*period/(2*np.pi)) % period
        confidence = float(abs(phases[index])/max(strength.sum(), 1e-9))
        fits.append((confidence*candidate['correlation'], period, anchor, confidence))
    _, period, anchor, confidence = max(fits)
    if confidence < .23:
        return None
    numbers = np.round((time-anchor)/period).astype(int)
    near = abs(time-(anchor+numbers*period)) < .05
    bar_scores = [float(strength[near & (numbers % 4 == offset)].sum()) for offset in range(4)]
    strongest = int(np.argmax(bar_scores))
    contrast = sorted(bar_scores)[-1] - sorted(bar_scores)[-2]
    return dict(bpm=60/period, period=period, anchor=anchor, confidence=confidence,
                downbeat_mod4=strongest if contrast > .12*max(bar_scores) else None,
                meter_status='four_beat_accent_hypothesis', bar_scores=bar_scores)


def accents(analysis, grid):
    """Group multiband attacks with related bass peaks and rank their function."""
    broadband = analysis['onsets']
    bass = analysis['low_frequency_impacts']
    bass_threshold = max(.55, float(np.quantile([b['strength'] for b in bass], .60))) if bass else .55
    groups = []
    used = set()
    for kick in bass:
        near = [(index, attack) for index, attack in enumerate(broadband)
                if index not in used and abs(attack['time']-kick['time']) <= .055]
        if near:
            index, attack = max(near, key=lambda pair: pair[1]['strength'] -
                                4*abs(pair[1]['time']-kick['time']))
            used.add(index)
        else:
            attack = None
        groups.append((attack, kick))
    groups.extend((attack, None) for index, attack in enumerate(broadband) if index not in used)
    events = []
    for attack, kick in groups:
        time = (attack or kick)['time']
        low = kick['strength'] if kick else attack['low_frequency_strength']
        bright = attack['strength'] if attack else 0
        position = 'unknown'
        measure = None
        if grid:
            beat = (time-grid['anchor'])/grid['period']
            snapped = round(beat)
            if abs(beat-snapped) <= .15:
                position = 'pulse'
                if grid['downbeat_mod4'] == snapped % 4:
                    position = 'inferred_downbeat'
                measure = abs(beat-snapped)*grid['period']
            elif abs(beat-round(beat-.5)-.5) <= .14:
                position = 'half_beat'
        on_grid = position in ('pulse','inferred_downbeat')
        if on_grid and ((low >= bass_threshold and bright >= .48) or bright >= .78):
            label = 'strong_pulse'
        elif on_grid and (low >= .47 or bright >= .50):
            label = 'ordinary_beat'
        elif on_grid:
            label = 'weak_beat'
        elif position == 'half_beat':
            label = 'half_beat'
        elif not grid and (low >= bass_threshold or bright >= .78):
            label = 'accent_meter_unknown'
        else:
            label = 'ornamental_transient'
        events.append(dict(time=float(time), kind=label, metrical_position=position,
                           bass=float(low), broadband=float(bright),
                           bass_peak_time=float(kick['time']) if kick else None,
                           broadband_peak_time=float(attack['time']) if attack else None,
                           distance_to_pulse_seconds=measure))
    return sorted(events, key=lambda event: event['time'])


def phrases(analysis, music_events, grid):
    energy = analysis['energy']
    times = np.array([row['time'] for row in energy])
    level = np.array([row['rms_db'] for row in energy])
    if len(level) < 7:
        return []
    events = []
    for index in range(3,len(level)-3):
        before = float(np.median(level[index-3:index]))
        after = float(np.median(level[index:index+3]))
        if abs(after-before) < 4 or before < -55 or after < -55:
            continue
        neighborhood = [event for event in music_events if event['kind'] == 'strong_pulse'
                        and abs(event['time']-times[index]) <= .5]
        anchor = min(neighborhood, key=lambda event: abs(event['time']-times[index]), default=None)
        time = anchor['time'] if anchor else float(times[index])
        if events and time-events[-1]['time'] < (grid['period']*2 if grid else 1):
            continue
        events.append(dict(time=time, kind='climax_entry_candidate' if
                           after-before >= 4 and after >= np.quantile(level,.72)
                           else 'musical_transition_candidate', change_db=after-before,
                           attack_supported=anchor is not None))
    return events


def matches(cuts, events, plans, pts):
    frame_duration = float(np.median(np.diff(pts)))
    results = []
    used = set()
    for cut in cuts:
        time = cut['time']
        nearby = [(index, plan) for index, plan in enumerate(plans)
                  if index not in used and abs(float(plan['frame'])-cut['frame'])*frame_duration <= .25]
        index, plan = min(nearby, key=lambda row: abs(row[1]['frame']-cut['frame']),
                          default=(None,None))
        if index is not None:
            used.add(index)
        window = [event for event in events if abs(event['time']-time) <= .52]
        nearest = min(window, key=lambda event: abs(event['time']-time), default=None)
        ranked = [event for event in window if event['kind'] in (
                  'strong_pulse','ordinary_beat','accent_meter_unknown')]
        closest_beat = min(ranked, key=lambda event: abs(event['time']-time), default=None)
        if nearest and nearest['kind'] in ('strong_pulse','ordinary_beat','accent_meter_unknown'):
            target = nearest
        else:
            target = closest_beat or nearest
        error = time-target['time'] if target else None
        nearest_frame = int(np.argmin(abs(pts-target['time']))) if target else None
        intensity = 'unknown'
        if target:
            intensity = ('supported' if target['kind'] == 'strong_pulse' or target['kind'] == 'accent_meter_unknown' or
                         (target['kind'] == 'ordinary_beat' and cut['visual_strength'] != 'high')
                         else 'review')
        plan_delta = cut['frame']-plan['frame'] if plan else None
        causes = []
        if target is None:
            causes.append('no_detected_attack_in_window')
        elif abs(error) > frame_duration*.6:
            causes.append('picture_precedes_attack' if error < 0 else 'picture_follows_attack')
        if intensity == 'review':
            causes.append('attack_level_requires_review')
        if plan is None:
            causes.append('unmatched_picture_cut')
        elif plan_delta:
            causes.append('decoded_cut_differs_from_plan')
        results.append(dict(**cut, plan=plan, plan_frame_delta=plan_delta,
                            plan_picture_offset_seconds=plan_delta*frame_duration if plan else None,
                            local_attacks=window, nearest_transient=nearest,
                            target_audio_event=target, audio_video_offset_seconds=error,
                            nearest_picture_frame_to_target=nearest_frame,
                            visual_music_strength_match=intensity, review_reasons=causes,
                            suggested_edit='Inspect neighboring accent and action completion' if causes
                            else 'Preserve unless playback suggests a change'))
    missed = [plan for index,plan in enumerate(plans) if index not in used]
    return results, missed


def verify_landmarks(mechanical_events, landmarks, events, pts, media_sha):
    if landmarks is None:
        return
    if landmarks['media_sha256'] != media_sha:
        raise ValueError('Landmark witnesses must match the decoded MP4')
    for row in mechanical_events:
        name = row['event']['object']
        if name not in landmarks['observations']:
            continue
        observation = landmarks['observations'][name]
        first, last = observation['frame_interval']
        if not 0 <= first <= last < len(pts):
            raise ValueError(f'Invalid decoded frame interval for {name}')
        start, end = float(pts[first]), float(pts[last])
        audio = min((event for event in events if event['kind'] in
                     ('strong_pulse','ordinary_beat','accent_meter_unknown')),
                    key=lambda event: abs(event['time']-row['event']['music_time']), default=None)
        error = [start-audio['time'], end-audio['time']] if audio else None
        row.update(status='VISIBLE_INTERVAL', actual_frame=first if first==last else None,
                   actual_frame_interval=[first,last], actual_time_interval=[start,end],
                   observed_offset_interval_seconds=error, audio_event=audio,
                   witness=observation)


def compare(baseline, updated):
    """Compare actual cuts under the same verified plan labels."""
    previous = {row['plan']['object']:row for row in baseline['actual_cuts'] if row['plan']}
    results = []
    for row in updated['actual_cuts']:
        if not row['plan'] or row['plan']['object'] not in previous:
            continue
        name = row['plan']['object']
        old = previous[name]
        target = row['target_audio_event']
        results.append(dict(name=name, old_frame=old['frame'], new_frame=row['frame'],
                            old_time=old['time'], new_time=row['time'],
                            old_nearest_music=old['target_audio_event'],
                            new_nearest_music=target,
                            old_signed_error_to_new_target=(old['time']-target['time']
                                                           if target else None),
                            new_signed_error=row['audio_video_offset_seconds'],
                            old_strength_match=old['visual_music_strength_match'],
                            new_strength_match=row['visual_music_strength_match']))
    return results


def audit(media, track, timeline_path, landmarks=None):
    timeline = json.loads(timeline_path.read_text())
    audio_stream = probe(media,'a:0','-show_streams')['streams'][0]
    video_audio = decode(media)
    audio_pts = float(audio_stream.get('start_time', 0))
    analysis = analyze(video_audio)
    grid = pulse_grid(analysis)
    musical_events = accents(analysis, grid)
    sections = phrases(analysis, musical_events, grid)
    for event in musical_events + sections:
        for key in ('time','bass_peak_time','broadband_peak_time'):
            if event.get(key) is not None:
                event[key] += audio_pts
    reference = decode(track)
    count = min(len(reference),len(video_audio))
    a, b = reference[:count].ravel(), video_audio[:count].ravel()
    correlation = float(np.corrcoef(a,b)[0,1]) if count and a.std() and b.std() else None
    reference_events = accents(analyze(reference),grid)
    agreements = []
    for event in musical_events:
        if event['kind'] not in ('strong_pulse','ordinary_beat'):
            continue
        nearest = min(reference_events,key=lambda ref: abs(ref['time']-(event['time']-audio_pts)),
                      default=None)
        if nearest:
            agreements.append(abs(event['time']-audio_pts-nearest['time']))
    pixels, pts = picture(media)
    changes = cut_candidates(pixels,pts)
    plans = [row for row in timeline['events'] if row['type'] == 'Cut Event']
    cuts, undetected = matches([row for row in changes if row['kind']=='hard_cut'],
                               musical_events,plans,pts)
    planned_rounding = [abs(row['frame']/timeline['fps']-row['music_time']) for row in plans]
    mechanical = [
        dict(event=row, status='UNKNOWN', actual_frame=None, audio_video_offset_seconds=None,
             evidence_required='Use an independently inspected visible landmark or calibrated image-region trace')
        for row in timeline['events'] if row['type'] in ('Impact Event','Mechanical Event',
                                                         'Assembly Event','Reveal Event')
    ]
    media_sha = digest(media)
    verify_landmarks(mechanical, landmarks, musical_events, pts, media_sha)
    return dict(media=str(media), sha256=media_sha, reference_audio_sha256=digest(track),
                timeline_sha256=digest(timeline_path), frames=len(pts), picture_start=float(pts[0]),
                audio_start=audio_pts, analyzed_audio=analysis, pulse_grid=grid, accents=musical_events,
                phrase_candidates=sections, pcm_comparison=dict(correlation_at_zero_sample_lag=
                correlation, compared_samples=count),
                plan_rounding_max_seconds=max(planned_rounding,default=None),
                wav_vs_encoded_detector=dict(count=len(agreements), median_seconds=float(np.median(agreements))
                if agreements else None, max_seconds=max(agreements,default=None)),
                actual_cuts=cuts, undetected_planned_cuts=undetected,
                other_visual_changes=[row for row in changes if row['kind']!='hard_cut'
                                      and row['kind']!='continuous_motion_candidate'],
                mechanical_events=mechanical, perceptual_sync='UNKNOWN')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('media', type=Path)
    parser.add_argument('audio', type=Path)
    parser.add_argument('timeline', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--landmarks',type=Path)
    parser.add_argument('--baseline-audit',type=Path)
    args = parser.parse_args()
    landmarks = json.loads(args.landmarks.read_text()) if args.landmarks else None
    result = audit(args.media,args.audio,args.timeline,landmarks)
    if args.baseline_audit:
        baseline = json.loads(args.baseline_audit.read_text())
        result['baseline_sha256'] = baseline['sha256']
        result['before_after'] = compare(baseline,result)
    save(args.output, result)


if __name__ == '__main__':
    main()
