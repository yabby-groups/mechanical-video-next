"""Measure rhythm and visual changes in actual encoded media."""
import json
from math import ceil
import subprocess

import numpy as np
from scipy import ndimage, signal

from scripts.common import filehash, probe as media_probe


RATE = 48000
HOP = 240
FFT = 1920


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


def editorial_review(media, music):
    """Compare decoded visual cut candidates to the unducked episode bed.

    V7 starts at source zero and loops by file duration. The mixed AAC is
    bound through the MP4 and auditioned separately to assess audibility.
    """
    from . import joint_timeline as joint

    picture_path = joint.bound(media)
    music_sha = filehash(music)
    pixels, pts = picture(picture_path)
    audio = decode(music)
    timeline = analyze(audio)
    grid = pulse_grid(timeline)
    events = accents(timeline, grid)
    strong = [event for event in events if event['kind'] == 'strong_pulse']
    duration = float(next(s for s in media_probe(picture_path)['streams']
                          if s['codec_type'] == 'video')['duration'])
    period = len(audio) / RATE
    hits = [event['time'] + loop * period for loop in range(ceil(duration / period))
            for event in strong if .45 <= event['time'] + loop * period < duration - .8]
    def match(item):
        nearest = min(hits, key=lambda time: abs(time - item['time']), default=None)
        return dict(item, nearest_music_accent_seconds=nearest,
                    picture_minus_accent_seconds=None if nearest is None else item['time'] - nearest)

    cuts = [match(item) for item in cut_candidates(pixels, pts) if item['kind'] == 'hard_cut']
    verified_cuts = []
    mechanical_events = []
    receipt = picture_path.with_suffix('.mechanics.json')
    if receipt.is_file():
        review = json.loads(receipt.read_text())
        if (review.get('media', {}).get('sha256') == media['sha256']
                and review.get('technical_status') == 'PASS'
                and review.get('decoded_frame_count') == len(pts)):
            for cut in review.get('cut_points', ()):
                if cut['decoded_source_status'] != 'PASS':
                    continue
                frame = cut['frames'][1]
                verified_cuts.append(match(dict(frame=frame, time=float(pts[frame]), shots=cut['shots'])))
            for cue in review.get('timeline', {}).get('sounds', ()):
                frame = cue['start_frame']
                mechanical_events.append(match(dict(frame=frame, time=float(pts[frame]), event=cue['event'],
                                                    witness=cue['witness'])))
    joint.bound(media)
    if filehash(music) != music_sha:
        raise ValueError('Music source changed during rhythm analysis')
    return {'media': media, 'music': {'path': str(music.resolve()), 'sha256': music_sha},
            'source_music_seconds': period, 'pulse_grid': grid, 'music_energy': timeline['energy'],
            'music_accent_candidates': events, 'actual_cut_candidates': cuts,
            'source_verified_cuts': verified_cuts, 'mechanically_bound_foley': mechanical_events,
            'perceptual_sync': 'UNKNOWN',
            'scope': 'Decoded picture change and source bed, excluding intro/outro fades. '
                     'A near accent does not establish audible sync or mechanical contact.'}
