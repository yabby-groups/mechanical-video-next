"""Verify decoded picture and music against the bindable production inputs."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from scipy import signal

from encode import frames, picture_filter
from music import RATE, analyze, decode, digest, save


def execute(*command):
    return subprocess.run(command, text=True, check=True, capture_output=True)


def probe(path):
    return json.loads(execute(
        'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path),
    ).stdout)


def verify(directory, tier):
    timeline = json.loads((directory/'visual-timeline.json').read_text())
    beat_map = json.loads((directory/'beat-map.json').read_text())
    segments = json.loads((directory/'music-segments.json').read_text())
    count = timeline['frames']
    fps = timeline['fps']
    basename = 'full-workprint' if tier == 'preview' else 'final-1080p'
    media = directory/f'{basename}.mp4'
    wav = directory/'extended-music.wav'
    metadata = probe(media)
    video, audio = metadata['streams']
    stream_ok = (video['codec_type'] == 'video' and audio['codec_type'] == 'audio'
                 and int(video['nb_frames']) == count
                 and video['avg_frame_rate'] == f'{fps}/1'
                 and abs(float(video['duration'])-count/fps) < .0001
                 and abs(float(audio['duration'])-count/fps) < .0001)
    if tier == 'final':
        stream_ok &= (video['width'], video['height']) == (1920,1080)
    if not stream_ok:
        raise ValueError('Stream properties differ from the frame and sample clock')

    audio_log = execute('ffmpeg', '-v', 'info', '-xerror', '-i', str(media),
                        '-map', '0:a:0', '-af', 'ebur128=peak=true,silencedetect=n=-55dB:d=0.12',
                        '-f', 'null', '-').stderr
    loudness = float(re.findall(r'^\s*I:\s*(-?\d+\.\d+) LUFS', audio_log, re.M)[-1])
    true_peak = float(re.findall(r'^\s*Peak:\s*(-?\d+\.\d+) dBFS', audio_log, re.M)[-1])
    silence = [float(point) for point in re.findall(r'silence_start: ([\d.]+)', audio_log)]
    source, decoded = decode(wav), decode(media)
    sample_count = len(source)
    if len(decoded) < sample_count:
        raise ValueError('AAC decoding dropped conformed source samples')
    padding = len(decoded)-sample_count
    decoded = decoded[:sample_count]
    alignment = float(np.corrcoef(source.ravel(), decoded.ravel())[0,1])
    onsets = np.array([event['time'] for event in analyze(decoded)['onsets']])
    confirmed = [beat for beat in beat_map['beats'] if beat['measured_onset'] is not None]
    peak_differences = [float(np.min(abs(onsets-beat['time']))) for beat in confirmed]
    # Perceptual re-picking is unstable for equal neighboring transients. A
    # centered correlation measures the actual shift of the selected waveform.
    offsets = []
    half = int(.055*RATE)
    search = int(.085*RATE)
    for beat in confirmed:
        center = round(beat['time']*RATE)
        template = source[center-half:center+half].mean(axis=1)
        neighborhood = decoded[center-half-search:center+half+search].mean(axis=1)
        correlation = signal.correlate(neighborhood, template, mode='valid', method='fft')
        offsets.append(abs(int(np.argmax(correlation))-search)/RATE)
    seams = []
    for part in segments['parts'][1:]:
        anchor = part['start_sample']
        width = int(.1*RATE)
        clips = [decoded[anchor-width:anchor], decoded[anchor:anchor+width]]
        db = [float(20*np.log10(np.sqrt(np.mean(clip**2)))) for clip in clips]
        step = float(np.max(np.abs(decoded[anchor]-decoded[anchor-1])))
        seams.append(dict(time=anchor/RATE, fade_seconds=part['crossfade_seconds'],
                          rms_db_before=db[0], rms_db_after=db[1], center_sample_step=step,
                          listening_status='UNKNOWN'))

    with TemporaryDirectory(prefix='music-picture-') as reference:
        per_frame = Path(reference)/'ssim.txt'
        similarity = execute(
            'ffmpeg', '-v', 'info', '-xerror', '-i', str(media), *frames(directory/tier, fps),
            '-filter_complex', f'[1:v]{picture_filter(timeline)}[source];'
                               f'[0:v][source]ssim=stats_file={per_frame}:shortest=1',
            '-an', '-f', 'null', '-',
        ).stderr
        frame_scores = [float(value) for value in
                        re.findall(r'All:([\d.]+)', per_frame.read_text())]
    ssim = float(re.findall(r'All:([\d.]+)', similarity)[-1])
    if len(frame_scores) != count:
        raise ValueError('Source comparison did not cover the entire timeline')
    events = [event for event in timeline['events'] if event['type'] != 'Beat Event']
    max_frame_error = max(abs(event['frame']/fps-event['music_time']) for event in events)
    checks = dict(complete_decode=True, picture_matches_render=ssim>.97 and min(frame_scores)>.92,
                  final_clock_matches=stream_ok, audio_within_peak_limit=true_peak<0,
                  no_unexpected_silence=not silence, pcm_matches_encoded_music=alignment>.98,
                  wav_pcm_lag_within_one_frame=max(offsets)<=1/fps,
                  plan_rounding_within_half_frame=max_frame_error<=.5/fps+1e-9)
    report = dict(status='PASS' if all(checks.values()) else 'FAIL', checks=checks,
                  status_scope='Encoding, source picture, audio payload and plan rounding',
                  actual_cut_sync_status='See final_beat_audit.py',
                  file=str(media), sha256=digest(media), audio_sha256=digest(wav),
                  timeline_sha256=digest(directory/'visual-timeline.json'),
                  frames=count, fps=fps, duration_seconds=count/fps,
                  width=video['width'], height=video['height'],
                  all_frame_source_ssim=ssim, lowest_frame_source_ssim=min(frame_scores),
                  compared_frames=len(frame_scores),
                  weakest_source_frame=int(np.argmin(frame_scores)),
                  integrated_lufs=loudness, true_peak_dbtp=true_peak,
                  silence_start_times=silence, pcm_waveform_correlation=alignment,
                  aac_terminal_padding_samples=padding,
                  maximum_event_rounding_error_seconds=max_frame_error, beat_count=len(beat_map['beats']),
                  detected_beat_count=len(confirmed), measured_aac_beat_max_offset=max(offsets),
                  measured_aac_beat_median_offset=float(np.median(offsets)),
                  decoded_detector_largest_peak_difference=max(peak_differences),
                  decoded_detector_peak_shifts_over_one_frame=int(sum(delta>1/fps for delta in peak_differences)),
                  beat_comparison_method='Local centered waveform cross-correlation against each measured WAV onset',
                  seams=seams,
                  perception_status='UNKNOWN', visual_events=events)
    save(directory/('workprint-technical.json' if tier=='preview' else 'sync-review.json'), report)
    print(report['status'], f'SSIM={ssim:.6f} LUFS={loudness:.1f} dBTP={true_peak:.1f}')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('tier', choices=('preview','final'))
    args = parser.parse_args()
    if verify(args.directory, args.tier)['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
