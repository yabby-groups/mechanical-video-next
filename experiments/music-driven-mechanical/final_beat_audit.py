"""Measure cut and accent timing directly from an encoded film."""
import argparse
import json
from pathlib import Path

import numpy as np

from music import digest, save
from mechanical_video_next.media_rhythm import (
    accents, analyze, cut_candidates, decode, phrases, picture, probe, pulse_grid,
)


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
