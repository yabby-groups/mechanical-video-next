#!/usr/bin/env -S uv run python
"""Shared PCM processing and assembly for the CosyVoice production voice."""
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave
from urllib.parse import urlsplit

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.common import ROOT, digest, execute, filehash, probe, run, writejson

STORE = ROOT/'assets/audio/narration'
DEFAULTS = ROOT/'config/narration-default.json'


def load_profile(path):
    # Read archived profiles for verification of already rendered media.
    p=json.loads(Path(path).read_text())
    if p['model']!='qwen3-tts-flash' or p['voice'] not in {'Kai','Neil'}:
        raise ValueError('Verified profiles support qwen3-tts-flash with Kai or Neil')
    rate=p['target_speed']
    if not math.isfinite(rate) or abs(rate-1)>min(0.05,p['max_post_speed_delta'])+1e-9:
        raise ValueError('Post-synthesis speed adjustment must remain within 0.95–1.05')
    return p


def profile_hash(profile):
    return digest(profile)


def archived_profile():
    """Verify the pinned approval receipt for an existing historical export."""
    settings=json.loads(DEFAULTS.read_text())
    p=load_profile(ROOT/settings['default_profile'])
    if settings.get('status')!='approved' or settings.get('approved_profile_sha256')!=profile_hash(p):
        raise RuntimeError('Narration audition has not been confirmed for this exact profile')
    receipt=ROOT/settings['approved_audition']
    m=json.loads(receipt.read_text())
    if filehash(receipt)!=settings['approved_audition_sha256'] or filehash(receipt.parent/'audition.wav')!=m['audio_sha256']:
        raise RuntimeError('Approved audition integrity mismatch')
    return p


def valid(folder, names):
    manifest=folder/'complete.json'
    if not manifest.exists(): return False
    try:
        m=json.loads(manifest.read_text())
        return set(names)<=set(m) and all((folder/n).is_file() and filehash(folder/n)==h for n,h in m.items())
    except (KeyError,ValueError,OSError): return False


def seal(folder, names):
    writejson(folder/'complete.json',{n:filehash(folder/n) for n in names})


def request_payload(text, profile):
    if not text.strip() or len(text)>600: raise ValueError('Speech text must contain 1–600 characters')
    return {'model':profile['model'],'voice':profile['voice'],'input':text,'response_format':'wav'}


def normalize_endpoint(base):
    parsed = urlsplit(base)
    if (not base.startswith('https://') or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or '?' in base or '#' in base or '\\' in base
            or any(character.isspace() or ord(character) < 32 for character in base)):
        raise ValueError('Use an HTTPS speech endpoint without credentials, query or fragment')
    return base.rstrip('/') + '/audio/speech'


def validate_endpoint(profile, endpoint):
    suffix = '/audio/speech'
    if not isinstance(endpoint, str) or not endpoint.endswith(suffix) or (
            normalize_endpoint(endpoint.removesuffix(suffix)) != endpoint):
        raise ValueError('Invalid effective speech endpoint')
    if profile.get('allow_base_url_override', True) is not True and endpoint != normalize_endpoint(profile['base_url']):
        raise ValueError('Approved narration profile forbids an endpoint override')
    return endpoint


def loudnorm_filter(p, measured=None):
    q=p['loudness']
    text=f'loudnorm=I={q["integrated_lufs"]}:TP={q["true_peak_dbtp"]}:LRA={q["lra"]}'
    if measured:
        text+=':'+':'.join(f'{key}={measured[value]}' for key,value in [
            ('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),
            ('measured_thresh','input_thresh'),('offset','target_offset')])+':linear=true'
    return text+':print_format=json'


def measure_loudness(path, profile):
    command=['ffmpeg','-hide_banner','-nostats','-i',str(path),'-af',loudnorm_filter(profile),'-f','null','-']
    p=execute(command,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,check=True)
    match=re.search(r'\{\s*"input_i".*?\}',p.stderr,re.S)
    if not match: raise RuntimeError('FFmpeg did not return loudnorm measurements')
    values=json.loads(match.group())
    if not all(math.isfinite(float(values[k])) for k in ['input_i','input_tp','input_lra','input_thresh','target_offset']):
        raise RuntimeError('Invalid loudness measurement / silent audio')
    return values


def normalize(source, output, profile):
    measured=measure_loudness(source,profile)
    run(['ffmpeg','-v','error','-y','-i',source,'-af',loudnorm_filter(profile,measured),
         '-ar',profile['sample_rate'],'-ac',profile['channels'],'-c:a',profile['format'],output],output.with_suffix('.normalize.log'))
    after=measure_loudness(output,profile)
    target=profile['loudness']
    correction=target['integrated_lufs']-float(after['input_i'])
    applied=0.0
    # Very short speech may miss loudnorm's integrated target during its analysis window.
    # One bounded correction only, with a guarded sample limiter and another true-peak measurement.
    if 1.0<abs(correction):
        correction=max(-2.0,min(2.0,correction))
        limit=10**((target['true_peak_dbtp']-0.3)/20)
        corrected=output.with_suffix('.corrected.wav')
        run(['ffmpeg','-v','error','-y','-i',output,'-af',f'volume={correction}dB,alimiter=limit={limit}:level=false:latency=true',
             '-ar',profile['sample_rate'],'-ac',profile['channels'],'-c:a',profile['format'],corrected],output.with_suffix('.correction.log'))
        corrected.replace(output)
        applied=correction
        after=measure_loudness(output,profile)
    result={'before':measured,'after':after,'bounded_gain_correction_db':applied}
    result['strategy']='two-pass-loudnorm'
    if abs(float(after['input_i'])-target['integrated_lufs'])>1.0 or float(after['input_tp'])>target['true_peak_dbtp']+0.2:
        # A second, distinct strategy for sub-window speech / high crest factor.
        # Gently condition transients, then use measured static gain; no repeated normalization loop.
        conditioned=output.with_suffix('.conditioned.wav')
        run(['ffmpeg','-v','error','-y','-i',source,'-af','acompressor=threshold=0.125:ratio=2:attack=5:release=100:makeup=1',
             '-ar',profile['sample_rate'],'-ac',profile['channels'],'-c:a',profile['format'],conditioned],output.with_suffix('.conditioning.log'))
        conditioned_levels=measure_loudness(conditioned,profile)
        gain=target['integrated_lufs']-float(conditioned_levels['input_i'])
        if abs(gain)>20: raise RuntimeError('Abnormally quiet/loud source; refuse excessive normalization gain')
        limit=10**((target['true_peak_dbtp']-0.3)/20)
        run(['ffmpeg','-v','error','-y','-i',conditioned,'-af',f'volume={gain}dB,alimiter=limit={limit}:level=false:latency=true',
             '-ar',profile['sample_rate'],'-ac',profile['channels'],'-c:a',profile['format'],output],output.with_suffix('.static-normalize.log'))
        after=measure_loudness(output,profile)
        conditioned.unlink()
        result.update(strategy='peak-conditioning-measured-static-gain',after=after,
                      conditioned_measurement=conditioned_levels,static_gain_db=gain,strategy_attempts=[1,1])
    if abs(float(after['input_i'])-target['integrated_lufs'])>1.0 or float(after['input_tp'])>target['true_peak_dbtp']+0.2:
        # A high-crest short utterance can lose >1 LU in the peak limiter even
        # after gentle compression. Change dynamics, not the speech speed or
        # concat timeline. Reuse the original PCM; never resubmit paid TTS.
        conditioned=output.with_suffix('.crest-conditioned.wav')
        run(['ffmpeg','-v','error','-y','-i',source,'-af',
             'acompressor=threshold=0.063:ratio=3:attack=1:release=80:makeup=1',
             '-ar',profile['sample_rate'],'-ac',profile['channels'],'-c:a',profile['format'],conditioned],
            output.with_suffix('.crest-conditioning.log'))
        conditioned_levels=measure_loudness(conditioned,profile)
        gain=target['integrated_lufs']-float(conditioned_levels['input_i'])
        if abs(gain)>20:
            raise RuntimeError('Abnormally quiet/loud source; refuse excessive normalization gain')
        limit=10**((target['true_peak_dbtp']-0.3)/20)
        run(['ffmpeg','-v','error','-y','-i',conditioned,'-af',
             f'volume={gain}dB,alimiter=limit={limit}:level=false:latency=true',
             '-ar',profile['sample_rate'],'-ac',profile['channels'],'-c:a',profile['format'],output],
            output.with_suffix('.crest-normalize.log'))
        after=measure_loudness(output,profile)
        conditioned.unlink()
        result.setdefault('failed_strategies',[]).append({k:result[k] for k in ('strategy','after')})
        result.update(strategy='crest-factor-conditioning-measured-static-gain',after=after,
                      conditioned_measurement=conditioned_levels,static_gain_db=gain,strategy_attempts=[1,1,1])
    writejson(output.with_suffix('.loudness.json'),result)
    if abs(float(after['input_i'])-target['integrated_lufs'])>1.0 or float(after['input_tp'])>target['true_peak_dbtp']+0.2:
        raise RuntimeError('Normalized audio failed loudness / true-peak tolerance')
    if abs(float(probe(source)['format']['duration'])-float(probe(output)['format']['duration']))>1/profile['sample_rate']+1e-6:
        raise RuntimeError('Loudness processing unexpectedly changed audio duration')
    return result


def silence_trim(source, output, profile):
    # Boundary observations only; no ASR or phoneme/semantic alignment claims.
    cmd=['ffmpeg','-hide_banner','-nostats','-i',str(source),'-af','silencedetect=noise=-48dB:d=0.04','-f','null','-']
    proc=execute(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,check=True)
    duration=float(probe(source)['format']['duration'])
    events=re.findall(r'silence_(start|end):\s*([0-9.]+)',proc.stderr)
    leading=0.0; trailing=duration; open_start=None
    for kind,v in events:
        t=float(v)
        if kind=='start': open_start=t
        elif open_start is not None:
            if open_start<0.02: leading=max(0,t-0.06)
            if t>=duration-0.03: trailing=min(duration,open_start+0.10)
            open_start=None
    if open_start is not None: trailing=min(duration,open_start+0.10)
    if trailing-leading<0.15: raise RuntimeError('No measurable speech interval')
    speed=profile['target_speed']
    filters=[f'atrim=start={leading}:end={trailing}','asetpts=PTS-STARTPTS']
    if abs(speed-1)>1e-9: filters.append(f'atempo={speed}')
    run(['ffmpeg','-v','error','-y','-i',source,'-af',','.join(filters),'-ar',profile['sample_rate'],
         '-ac',profile['channels'],'-c:a',profile['format'],output],output.with_suffix('.trim.log'))
    return {'trim_start':leading,'trim_end':trailing,'source_duration':duration,'post_speed_factor':speed,
            'alignment':'FFmpeg silence boundaries with consonant guard; not forced phoneme alignment'}


def synthesis_config(profile, endpoint):
    return {'endpoint': endpoint, 'profile_sha256': profile_hash(profile)}


def synthesize_shot(shot, profile, *, service):
    """Place processed sentences at exact PCM sample offsets for older shot-based edits."""
    from mechanical_video_next import joint_timeline as joint
    from mechanical_video_next.voice_direction import DELIVERY
    from mechanical_video_next.voice_engines import ENGINE
    from mechanical_video_next.workflow import lock

    clips = []
    for index, text in enumerate(shot['narration']):
        emotion = 'curious' if text.endswith(('？', '?')) else profile['default_emotion']
        segment = dict(segment_id=f'shot-{index}', text=text, emphasis_words=[],
                       speaking_rate=profile['base_speaking_rate'], emotion_intensity=.3,
                       delivery_style=DELIVERY[emotion], emotion=emotion)
        clips.append((text, *service.synthesize(segment, profile, ENGINE)))
    if not clips:
        raise ValueError('A narrated shot needs at least one sentence')
    cursor = 7200
    cues, placements = [], []
    for text, clip, receipt in clips:
        length = joint.pcm_frames(clip)
        cues.append(dict(start=cursor / joint.SAMPLE_RATE, end=(cursor + length) / joint.SAMPLE_RATE, text=text))
        placements.append((cursor, length, clip, receipt))
        cursor += length + 8640
    needed = placements[-1][0] + placements[-1][1] + 9600
    duration = round(shot['seconds'] * joint.SAMPLE_RATE) if 'seconds' in shot else needed
    if duration < needed:
        raise ValueError(f'CosyVoice needs {needed / joint.SAMPLE_RATE:.3f}s, shot allows {shot["seconds"]}s')
    key = digest(dict(engine=ENGINE, clips=[row[3]['key'] for row in placements], samples=duration))
    folder = service.cache / ENGINE / 'shots' / key
    files = ('narration.wav', 'audio.m4a', 'cues.json', 'processing.json')
    with lock(service.cache / 'locks' / (key + '.lock'), wait=True):
        hit = valid(folder, files)
        if not hit:
            folder.mkdir(parents=True, exist_ok=True)
            cursor = 0
            with wave.open(str(folder / 'narration.wav'), 'wb') as master:
                master.setparams((1, 2, joint.SAMPLE_RATE, 0, 'NONE', 'not compressed'))
                for start, length, clip, _ in placements:
                    master.writeframesraw(bytes(2 * (start - cursor)))
                    with wave.open(str(clip), 'rb') as sentence:
                        master.writeframesraw(sentence.readframes(length))
                    cursor = start + length
                master.writeframesraw(bytes(2 * (duration - cursor)))
            run(['ffmpeg', '-v', 'error', '-y', '-i', folder / 'narration.wav', '-c:a', 'aac',
                 '-b:a', '192k', folder / 'audio.m4a'], folder / 'aac.log')
            writejson(folder / 'cues.json', cues)
            writejson(folder / 'processing.json', dict(engine=ENGINE, sources=[
                dict(audio=joint.binding(clip), cache=receipt) for _, _, clip, receipt in placements]))
            seal(folder, files)
    return folder / 'audio.m4a', cues, key, hit


def srt_time(seconds):
    n=round(seconds*1000)
    return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
