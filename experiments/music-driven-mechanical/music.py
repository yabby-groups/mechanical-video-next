"""Analyze a source, conform a phrase edit, and measure the resulting soundtrack."""
import argparse
from hashlib import file_digest
import json
from math import ceil
from pathlib import Path
import subprocess

import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile

RATE = 48000
HOP = 240
FFT = 1920


def digest(path):
    with open(path, 'rb') as handle:
        return file_digest(handle, 'sha256').hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def decode(path):
    pcm = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0',
        '-ar', str(RATE), '-ac', '2', '-f', 'f32le', '-',
    ])
    return np.frombuffer(pcm, '<f4').reshape(-1, 2)


def analyze(samples):
    mono = samples.mean(axis=1)
    windows = np.lib.stride_tricks.sliding_window_view(
        np.pad(mono, FFT // 2), FFT,
    )[::HOP]
    magnitude = np.abs(np.fft.rfft(windows * np.hanning(FFT)))
    frequencies = np.fft.rfftfreq(FFT, 1 / RATE)
    bands = [(25, 150), (150, 800), (800, 4000), (4000, 14000)]
    flux = []
    for low, high in bands:
        band = magnitude[:, (frequencies >= low) & (frequencies < high)]
        change = np.maximum(np.diff(np.log1p(3 * band), axis=0, prepend=0), 0).mean(axis=1)
        flux.append(ndimage.gaussian_filter1d(change, 1.15))
    scaled = [value / max(np.quantile(value, .98), 1e-8) for value in flux]
    novelty = .5 * scaled[0] + .5 * np.mean(scaled[1:], axis=0)
    rms = np.sqrt(np.mean(windows ** 2, axis=1))
    # Peak centroids use the centered STFT and can precede waveform maxima.
    peaks, _ = signal.find_peaks(novelty, distance=16, prominence=.13)
    kicks, _ = signal.find_peaks(scaled[0], distance=27, prominence=.25)
    speed = RATE / HOP
    reference = novelty - novelty.mean()
    corr = signal.correlate(reference, reference, method='fft')[len(reference)-1:]
    tempo_peaks, _ = signal.find_peaks(corr)
    tempos = sorted((lag for lag in tempo_peaks if 60 <= 60*speed/lag <= 180),
                    key=lambda lag: corr[lag], reverse=True)[:8]
    energy = []
    for start in range(0, len(rms), int(speed * .5)):
        end = start + int(speed * .5)
        energy.append(dict(time=start/speed, rms_db=round(float(
            20*np.log10(max(np.mean(rms[start:end]), 1e-8))), 2),
            onset_count=int(np.sum((peaks >= start) & (peaks < end)))))
    return dict(duration_seconds=len(samples)/RATE, tempo_candidates=[
        dict(bpm=round(60*speed/lag, 3), correlation=round(float(corr[lag]/corr[0]), 3))
        for lag in tempos], onsets=[
        dict(time=round(i/speed, 3), strength=round(float(novelty[i]), 4),
             low_frequency_strength=round(float(scaled[0][i]), 4))
        for i in peaks], low_frequency_impacts=[
        dict(time=round(i/speed, 3), strength=round(float(scaled[0][i]), 4))
        for i in kicks], energy=energy)


def placement_plan(start, end, loops, target_seconds):
    """Insert complete passages, then follow the source to the chosen ending."""
    target_length = target_seconds - (end-start)
    candidates = sorted(loops, key=lambda part: part['end'])
    if not candidates and target_length > 0:
        raise ValueError('Extending an edit requires at least one loop interval')
    for index, part in enumerate(candidates):
        previous_end = start if index == 0 else candidates[index-1]['end']
        if not previous_end <= part['start'] < part['end'] <= end:
            raise ValueError('Loop interval outside source or overlapping another loop')
    boundaries = [(start, 'Original track', 0)]
    for index, loop in enumerate(candidates):
        size = loop['end']-loop['start']
        count = loop.get('repeats')
        if count is None:
            remaining_designs = len(candidates)-index
            estimate = target_length / (size*remaining_designs)
            count = max(0, ceil(estimate-1e-10) if remaining_designs == 1 else round(estimate))
        for _ in range(count):
            source_start, name, crossfade = boundaries[-1]
            boundaries[-1] = dict(name=name, start=source_start, end=loop['end'], crossfade=crossfade)
            boundaries.append((loop['start'], loop['name'], loop.get('crossfade', .018)))
        target_length -= count*size
    if target_length > 1e-6:
        raise ValueError('The configured repeats do not reach the requested duration')
    source_start, name, crossfade = boundaries[-1]
    boundaries[-1] = dict(name=name, start=source_start, end=end, crossfade=crossfade)
    return boundaries


def source_clock(analysis, grid):
    period = 60/grid['bpm']
    end = analysis['duration_seconds']
    beats = []
    for index in range(int((end-grid['anchor'])/period)+1):
        reference = grid['anchor']+index*period
        close = [point for point in analysis['onsets'] if abs(point['time']-reference) < .058]
        peak = max(close, key=lambda point: point['strength'], default=None)
        beats.append(dict(index=index, grid_time=round(reference, 6),
                          measured_onset=peak['time'] if peak else None,
                          downbeat=(index-grid.get('downbeat_offset', 0)) % grid['meter'] == 0))
    tempo_sections = []
    for start in np.arange(0, end, 8):
        points = [(b['index'], b['measured_onset']) for b in beats
                  if b['measured_onset'] is not None and start <= b['grid_time'] < start+8]
        if len(points) > 5:
            x, y = np.array(points).T
            slope, intercept = np.polyfit(x, y, 1)
            residual = float(np.sqrt(np.mean((slope*x+intercept-y)**2)))
            tempo_sections.append(dict(start=float(start), end=min(float(start+8), end),
                                       estimated_bpm=round(60/float(slope), 3),
                                       rms_onset_error_seconds=round(residual, 5), matched_onsets=len(points)))
    return dict(grid=grid, beats=beats, local_tempo_estimates=tempo_sections,
                meter_status='INFERRED_FROM_TRANSIENTS')

def conform(source, parts, final_frames, fps, fade_out):
    """Source intervals in seconds, joined at their shared beat anchor.

    A short, centered equal-power fade uses material on both sides of the anchor
    and avoids moving the beat when segments overlap. Actual placement is in PCM.
    """
    result = np.empty((0, 2), np.float32)
    receipts = []
    for part in parts:
        begin, end = (round(part[k]*RATE) for k in ('start', 'end'))
        if not 0 <= begin < end <= len(source):
            raise ValueError(f'Invalid source interval {part}')
        boundary = len(result)
        overlap = round(part.get('crossfade', .018) * RATE / 2)
        seam_error = None
        if boundary and overlap:
            previous_end = receipts[-1]['source_end_sample']
            if min(boundary, end-begin, previous_end) < overlap:
                raise ValueError('Crossfade is longer than an adjacent part')
            # Reflect available handles at a complete-track loop boundary.
            # The fade remains centered on the original PCM anchor.
            padded = np.pad(source, ((overlap,overlap),(0,0)), mode='reflect')
            phase = np.linspace(0, np.pi/2, 2*overlap)[:, None]
            old = padded[previous_end:previous_end+2*overlap]
            new = padded[begin:begin+2*overlap]
            mix = old*np.cos(phase) + new*np.sin(phase)
            result = np.concatenate((result[:-overlap], mix, source[begin+overlap:end]))
            seam_error = float(np.sqrt(np.mean((old-new)**2)))
        else:
            result = np.concatenate((result, source[begin:end]))
        receipts.append(dict(name=part['name'], start_sample=boundary, end_sample=len(result),
                             source_start_sample=begin, source_end_sample=end,
                             crossfade_seconds=2*overlap/RATE if boundary else 0,
                             unblended_window_rms_difference=seam_error))
    frames = round(final_frames*RATE/fps)
    if frames > len(result) or len(result)-frames > RATE//fps:
        raise ValueError('The PCM edit and frame count must agree within one frame')
    result = result[:frames]
    receipts[-1]['end_sample'] = len(result)
    fade = min(len(result), round(fade_out*RATE))
    if fade:
        result[-fade:] *= np.cos(np.linspace(0, np.pi/2, fade))[:, None]
    peak = np.max(np.abs(result))
    gain = min(1.0, .84 / max(peak, 1e-8))
    return (result * gain).astype(np.float32), receipts, float(gain)


def build_beat_map(source, final, receipts, edit, out, wav):
    """Measure each predicted beat against the final PCM onset envelope."""
    grid = edit['source_grid']
    step = 60 / grid['bpm']
    beats = []
    for index, part in enumerate(receipts):
        start = part['source_start_sample']/RATE
        stop = part['source_end_sample']/RATE
        offset = part['start_sample']/RATE - start
        for number in range(round((start-grid['anchor'])/step)-1,
                            round((stop-grid['anchor'])/step)+2):
            predicted = grid['anchor'] + number*step
            if not start <= predicted < stop or predicted+offset >= final['duration_seconds']:
                continue
            local = [peak for peak in final['onsets'] if abs(peak['time']-predicted-offset) <= .058]
            peak = max(local, key=lambda row: row['strength'], default=None)
            measured = peak['time'] if peak else None
            time = measured if peak else predicted + offset
            beats.append(dict(id=len(beats), time=round(time, 6), frame=round(time*edit['fps']),
                              predicted_time=round(predicted+offset, 6), measured_onset=measured,
                              strength=peak['strength'] if peak else None,
                              source_beat=number, segment=index,
                              downbeat=(number-grid.get('downbeat_offset', 0)) % grid['meter'] == 0,
                              downbeat_inferred=True))
    save(out/'beat-map.json', dict(wav_sha256=digest(wav), fps=edit['fps'], beats=beats,
         **final))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--edit', type=Path)
    parser.add_argument('--target-seconds', type=float)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    samples = decode(args.source)
    source = analyze(samples)
    edit = json.loads(args.edit.read_text()) if args.edit else None
    source_grid = source_clock(source, edit['source_grid']) if edit else {}
    save(out/'music-analysis.json', dict(source=str(args.source), sha256=digest(args.source),
         analysis_sample_rate=RATE, analysis_hop_seconds=HOP/RATE, **source, **source_grid))
    if edit:
        if args.target_seconds is not None:
            design = edit['expansion']
            edit['parts'] = placement_plan(design['start'], design['end'], design['loops'],
                                           args.target_seconds)
            duration = sum(part['end']-part['start'] for part in edit['parts'])
            edit['frames'] = int(duration*edit['fps'])
        result, receipts, gain = conform(samples, edit['parts'], edit['frames'],
                                         edit['fps'], edit.get('fade_out', .08))
        wav = out/'extended-music.wav'
        wavfile.write(wav, RATE, np.round(result*8388607).astype(np.int32)*256)
        final = analyze(decode(wav))
        save(out/'music-segments.json', dict(edit=edit, sample_rate=RATE, gain=gain, parts=receipts,
                                            final_sha256=digest(wav)))
        build_beat_map(source, final, receipts, edit, out, wav)


if __name__ == '__main__':
    main()
