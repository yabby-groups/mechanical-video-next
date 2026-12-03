"""Reproduce the three opening comparisons from local episode outputs and caches."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from PIL import Image, ImageDraw

from mechanical_video_next import joint_timeline as joint, pacing, text_layout
from mechanical_video_next.episode import FPS, compose_ffmpeg, mix
from scripts.common import ROOT, filehash, probe, run, writejson
from scripts.narration import srt_time


SAMPLES = joint.SAMPLES_PER_FRAME
OUTPUT = ROOT / 'output/opening-context'
EPISODES = {
    'paper-feed': {
        'baseline': '打印机为什么每次只抽走一张纸-优化版',
        'assembly': 'episode',
        'edit': 'edit-optimized.json',
        'shots': [
            ('front-tray', 9, 105, '打印机为什么每次只抽走一张纸？'),
            ('one-sheet', 0, 63, 0),
            ('answer-first', 44, 111, '上面的轮拉走蓝纸，下面的垫留住黄纸。'),
        ],
        'join': 'drive',
    },
    'hard-drive': {
        'baseline': '硬盘磁头怎么找到指定磁道-Neil优化版',
        'assembly': 'episode/optimized/full',
        'edit': 'edit-optimized.json',
        'shots': [
            ('open', 0, 128, '机械硬盘的磁头，怎么知道自己找对了位置？'),
            ('radius', 0, 141, '盘片一直在转，磁头要靠摆动才能换到另一圈。'),
            ('markers', 0, 226, (3, 4)),
        ],
        'join': 'stack',
    },
    'fill-valve': {
        'baseline': '马桶水箱水满了，谁把进水关掉-开场修订版',
        'assembly': 'opening-line',
        'edit': 'edit.json',
        'shots': [
            ('cycle', 12, 156, ('冲完马桶，水箱会重新进水。', '水加到哪儿才会停？')),
            ('hook', 0, 124, '水面托起进水阀的浮杯，水流就停了。'),
        ],
        'join': 'outside',
    },
}


def ffmpeg(*args):
    run(['ffmpeg', '-v', 'error', '-xerror', '-y', *args])


def read_json(path):
    return json.loads(path.read_text())


def toilet_reference(source, folder, *, end=None):
    """Add a labeled schematic of the tank's location beside the 3D cutaway."""
    graphic = Image.new('RGBA', (320, 360))
    draw = ImageDraw.Draw(graphic)
    draw.rounded_rectangle((4, 4, 316, 356), radius=36,
                           fill=(16, 30, 43, 226), outline=(122, 162, 183, 160), width=3)
    white = (234, 245, 248, 255)
    cyan = (103, 222, 243, 255)
    draw.rounded_rectangle((45, 49, 141, 141), radius=9, fill=(47, 105, 127, 255), outline=cyan, width=6)
    draw.line([(49, 102), (137, 102)], fill=cyan, width=5)
    draw.line([(41, 50), (147, 50)], fill=cyan, width=7)
    draw.line([(68, 145), (68, 202), (87, 230), (121, 253), (123, 275),
               (202, 275), (194, 240), (224, 220), (252, 183)],
              fill=white, width=7, joint='curve')
    draw.rounded_rectangle((65, 160, 268, 184), radius=11, outline=white, width=6)
    draw.line([(83, 193), (176, 193)], fill=white, width=4)
    draw.text((160, 312), '马桶水箱', font=text_layout.measured_font(50), fill=white, anchor='mm')
    label = folder / 'tank-location.png'
    graphic.save(label)
    picture = folder / 'tank-context.mp4'
    expression = 'overlay=94:267' if end is None else f"overlay=94:267:enable='lt(t,{end})'"
    ffmpeg('-i', source, '-i', label, '-filter_complex', expression,
           '-map', '0:a?', '-c:a', 'copy', '-c:v', 'libx264', '-threads', '3', '-crf', '16', picture)
    return picture


def recut(name, config, folder, *, variant="B"):
    baseline = ROOT / 'output' / name / (config['baseline'] + '.mp4')
    qa = read_json(baseline.with_suffix('.mechanics.json'))
    baseline_media = pacing.opening_analysis(baseline, expected_sha=qa['media']['sha256'])
    assembly = ROOT / 'work' / name / config['assembly']
    measured = read_json(assembly / 'narration-timeline.json')
    original_voice = joint.bound(measured['narration_audio'])
    original_cues = qa['timeline']['speech']
    if read_json(assembly / 'edit-props.json')['cues'] != original_cues:
        raise ValueError(f'{name}: cached cues differ from the baseline receipt')
    intervals = {shot['logical_id']: shot for shot in qa['intervals']}
    hashes = {intervals[shot]['picture_sha256'] for shot, *_ in config['shots']}
    sources = {}
    for path in sorted((ROOT / 'work' / name / 'episode').glob('*/shot-*.mp4')):
        sha256 = filehash(path)
        if sha256 in hashes:
            sources[sha256] = path
    archive = OUTPUT / (f'{name}-evidence.json' if variant == 'B' else f'{name}-{variant}-evidence.json')
    if not archive.is_file():
        raise ValueError('Archived Neil source is missing. Re-measure the chosen script with CosyVoice.')
    archived = {entry['shot']:entry for entry in read_json(archive)['sources']}
    shots, cues, annotations, evidence = [], [], [], []
    cursor = 0
    master = OUTPUT / f'{name}-{variant}-voice.wav'
    with wave.open(str(master), 'wb') as output:
        output.setparams((1, 2, joint.SAMPLE_RATE, 0, 'NONE', 'not compressed'))
        for shot, start, frames, line in config['shots']:
            interval = intervals[shot]
            source = sources[interval['picture_sha256']]
            picture = toilet_reference(source, folder) if name == 'fill-valve' and shot == 'cycle' else source
            if isinstance(line, str) or isinstance(line, tuple) and isinstance(line[0], str):
                script = [line] if isinstance(line, str) else list(line)
                prior = archived[shot]
                lines = prior['narration']
                if [cue['text'] for cue in lines] != script:
                    raise ValueError('The opening text changed. Re-measure it with CosyVoice.')
                voice = joint.bound(prior['audio'])
                voice_start = 0
            else:
                voice = original_voice
                voice_start = interval['start_frame']
                indices = (line,) if isinstance(line, int) else line
                lines = [{**original_cues[i],
                          'start': original_cues[i]['start'] - voice_start / FPS,
                          'end': original_cues[i]['end'] - voice_start / FPS}
                         for i in indices]
            if any(not 0 <= cue['start'] < cue['end'] <= frames / FPS for cue in lines):
                raise ValueError(f'{shot}: narration exceeds the selected picture')
            with wave.open(str(voice), 'rb') as wav:
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, joint.SAMPLE_RATE):
                    raise ValueError(f'{shot}: expected mono 48 kHz PCM')
                wav.setpos(voice_start * SAMPLES)
                audio = wav.readframes(frames * SAMPLES)
                if len(audio) < round(lines[-1]['end'] * joint.SAMPLE_RATE) * 2:
                    raise ValueError(f'{shot}: speech samples end before the cue')
                output.writeframes(audio.ljust(frames * SAMPLES * 2, b'\0'))
            cues.extend([{**cue, 'start': cue['start'] + cursor / FPS, 'end': cue['end'] + cursor / FPS}
                         for cue in lines])
            if name == 'fill-valve' and shot == 'hook':
                annotations.append(dict(text='接近设定水位', layer='part',
                                        start=cursor / FPS, end=(cursor + 66) / FPS))
            shots.append(dict(id=shot, seconds=frames / FPS, media=str(picture), mediaStartFrame=start))
            evidence.append(dict(shot=shot, output_frames=[cursor, cursor + frames],
                                 source_frames=[start, start + frames], picture=joint.binding(source),
                                 audio=joint.binding(voice), narration=lines))
            cursor += frames

    silent_mix = folder / 'opening-picture-voice.mp4'
    compose_ffmpeg(dict(frameCount=cursor, shots=shots, cues=cues, annotations=annotations,
                        narrationTrack=str(master)),
                   silent_mix, folder / 'composition.log', preview=False)
    bgm = ROOT / read_json(ROOT / 'productions' / name / config['edit'])['bgm']
    soundtrack = folder / 'opening-mix.m4a'
    mix(silent_mix, bgm, cursor / FPS, [], soundtrack)
    join = intervals[config['join']]['start_frame']
    bridge = 150
    a_end = (join + bridge) / FPS
    b_end = (cursor + bridge) / FPS
    clip_a = OUTPUT / f'{name}-A.mp4'
    clip_b = OUTPUT / f'{name}-{variant}.mp4'
    video_options = ['-c:v', 'libx264', '-threads', '4', '-crf', '19',
                     '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart']
    if variant == 'B' or not clip_a.is_file():
        ffmpeg('-i', baseline, '-t', a_end, '-map', '0:v:0', '-map', '0:a:0', *video_options, clip_a)
    join_filter = (
        f'[1:a]atrim=end_sample={cursor * SAMPLES},asetpts=PTS-STARTPTS[u];'
        f'[2:v]trim=end_frame={bridge},setpts=PTS-STARTPTS[q];'
        f'[2:a]atrim=end_sample={bridge * SAMPLES},asetpts=PTS-STARTPTS[w];'
        '[0:v][u][q][w]concat=n=2:v=1:a=1[v][a]'
    )
    ffmpeg('-i', silent_mix, '-i', soundtrack, '-ss', join / FPS, '-i', baseline,
           '-filter_complex', join_filter, '-map', '[v]', '-map', '[a]', *video_options, clip_b)
    comparison = OUTPUT / f'{name}-A{variant}.mp4'
    label_filter = (f"drawtext=fontfile='{text_layout.font_path()}':text='%s':fontcolor=white:"
                    "fontsize=46:box=1:boxcolor=black@0.75:boxborderw=12:x=w-105:y=52")
    ffmpeg('-i', clip_a, '-i', clip_b, '-filter_complex',
           '[0:v]' + label_filter % 'A' + '[av];[1:v]' + label_filter % variant
           + '[bv];[av][0:a][bv][1:a]concat=n=2:v=1:a=1[v][a]',
           '-map', '[v]', '-map', '[a]', *video_options, comparison)
    expected = (('A', clip_a, a_end), (variant, clip_b, b_end), ('A'+variant, comparison, a_end + b_end))
    for _, path, duration in expected:
        ffmpeg('-i', path, '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-')
        video = probe(path)['streams'][0]
        if int(video['nb_frames']) != round(duration * FPS):
            raise ValueError(f'{path.name}: unexpected picture duration')
    for cue in original_cues:
        if join / FPS <= cue['start'] < a_end and cue['end'] <= a_end:
            cues.append(dict(text=cue['text'], start=cue['start'] + b_end - a_end,
                             end=cue['end'] + b_end - a_end))
    clip_b.with_suffix('.srt').write_text('\n'.join(
        f"{i}\n{srt_time(cue['start'])} --> {srt_time(cue['end'])}\n{cue['text']}\n"
        for i, cue in enumerate(cues, 1)))
    writejson(OUTPUT / (f'{name}-evidence.json' if variant == 'B' else f'{name}-{variant}-evidence.json'),
              dict(baseline=baseline_media['media'], opening=joint.binding(master),
                   sources=evidence, bgm=joint.binding(bgm), join_a_frame=join, join_b_frame=cursor,
                   bridge_frames=bridge, clips={key: joint.binding(path) for key, path, _ in expected},
                   perceptual_listening='UNKNOWN', audience_understanding='UNKNOWN', platform_outcome='UNKNOWN'))
    print(f'{name} A {a_end:.3f}s {variant} {b_end:.3f}s', flush=True)


def valve_c(folder):
    source = OUTPUT / 'fill-valve-A.mp4'
    target = OUTPUT / 'fill-valve-C.mp4'
    toilet_reference(source, folder, end=3.033).replace(target)
    versions = {label: OUTPUT / f'fill-valve-{label}.mp4' for label in ('A', 'B', 'C')}
    comparison = OUTPUT / 'fill-valve-ABC.mp4'
    label_filter = (f"drawtext=fontfile='{text_layout.font_path()}':fontcolor=white:"
                    "fontsize=46:box=1:boxcolor=black@0.75:boxborderw=12:x=w-105:y=52")
    labels = [f'[{i}:v]{label_filter}:text={label}[v{i}]' for i, label in enumerate(versions)]
    tracks = ''.join(f'[v{i}][{i}:a]' for i in range(len(versions)))
    ffmpeg(*(arg for path in versions.values() for arg in ('-i', path)), '-filter_complex',
           ';'.join([*labels, tracks + 'concat=n=3:v=1:a=1[v][a]']),
           '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-threads', '4', '-crf', '19',
           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', comparison)
    for path in (target, comparison):
        ffmpeg('-i', path, '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-')
    writejson(OUTPUT / 'fill-valve-C-evidence.json',
              {'clips': {label: joint.binding(path) for label, path in versions.items()},
               'comparison': joint.binding(comparison), 'location_overlay_seconds': [0, 3.033]})


if __name__ == '__main__':
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or EPISODES:
        topic, variant = name.removesuffix('-C'), 'C' if name.endswith('-C') else 'B'
        scratch = ROOT / 'work/opening-context' / name
        scratch.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=scratch) as temporary:
            folder = Path(temporary)
            if name == 'fill-valve-C':
                valve_c(folder)
            elif name == 'paper-feed-C':
                config = EPISODES[topic]
                first, *other = config['shots']
                recut(topic, dict(config, shots=[(first[0], 30, 84, first[3]), *other]),
                      folder, variant=variant)
            else:
                recut(topic, EPISODES[topic], folder)
