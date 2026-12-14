"""Render the V2 cut and its full-length sequential A/B comparison."""
import importlib.util
import json
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('v1_edit', HERE.parent / 'assemble.py')
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)

# Frame intervals for the road demonstrations are mapped to the recorded narration.
# The first three sections retain the measured bench experiment from V1.
CUTS = [
    [('open', 0, 2.8, 2.8), ('bench-0', 2.8, 9, 6.2)],
    [('bench-1', 0, 13, 13)],
    [('bench-2', 0, 14, 14)],
    [('corner', 0, 12, 14)],
    [('open', 0, 7, 7), ('torque', 5, 11.8, 7)],
    [('lock', 0, 8, 9), ('scrub', 0, 5, 6)],
    [('brake', 0, 12, 15)],
    [('exit', 0, 9, 12)],
]
LABELS = [
    (0, 2.8, '冰面 ｜ 干地'),
    (2.8, 8.8, '单根驱动桥 · 左轮空转'),
    (9, 15.6, '台架实验 · 左轮固定'),
    (15.6, 20.4, '右轮第一圈 · 壳半圈'),
    (20.4, 21.8, '左轮零圈    壳一圈    右轮两圈'),
    (22, 35.8, '同一次实验 · 放大啮合处'),
    (37, 49.7, '两只后轮的轮迹    蓝色内弯 / 橙色外弯'),
    (50, 57, '开放式差速器 · 冰面轮空转'),
    (57, 63.8, '两边扭矩近似相等 · 定性示意'),
    (64, 72.8, '差速锁 · 两侧同速'),
    (73, 78.8, '保持锁止过弯 · 轮胎滑移'),
    (79, 93.8, '模拟电子限滑 · 红色卡钳制动空转轮'),
    (96, 103.5, '恢复差速 · 两侧按各自的路径滚动'),
]


def make_ass(path, events, label_style):
    header = (path.parent / 'v1-captions.ass').read_text().split('Dialogue:', 1)[0]
    path.write_text(header + '\n'.join(
        f'Dialogue: 0,{v1.stamp(a)},{v1.stamp(b)},{style},,0,0,0,,{line}'
        for a, b, style, line in events + label_style
    ) + '\n')


def main(work, voice, old):
    (work / 'v1-captions.ass').write_bytes((old / 'captions.ass').read_bytes())
    speech = json.loads((voice / 'timeline.json').read_text())['speech']
    text = (HERE / 'narration.txt').read_text().splitlines()
    render_root = work / 'road'
    v2 = v1.OUTPUT / f'{v1.TITLE}-V2.mp4'
    old_candidate = v1.OUTPUT / f'{v1.TITLE}-candidate.mp4'
    archive = v1.OUTPUT / f'{v1.TITLE}-V1.mp4'
    if not archive.exists():
        archive.write_bytes(old_candidate.read_bytes())
    if v1.sha(archive) != json.loads((HERE.parent / 'timeline.json').read_text())['candidate_sha256']:
        raise ValueError('V1 differs from its recorded candidate')
    concat = []
    timeline = []
    events = []
    cursor = 0
    speech_path = work / 'speech.wav'
    with wave.open(str(speech_path), 'wb') as mix:
        mix.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        for number, (shots, line, spoken) in enumerate(zip(CUTS, text, speech, strict=True)):
            section_start = cursor
            duration = round(sum(shot[3] for shot in shots) * 48000)
            source_voice = Path(spoken['audio']['path'])
            with wave.open(str(source_voice), 'rb') as take:
                assert (take.getnchannels(), take.getsampwidth(), take.getframerate()) == (1, 2, 48000)
                count = take.getnframes()
                if count + 12000 > duration:
                    raise ValueError((number, count / 48000, duration / 48000))
                mix.writeframes(bytes(24000) + take.readframes(count) + bytes((duration-count-12000)*2))
            position = cursor + .25
            for chunk in v1.captions(line):
                end = position + count / 48000 * len(chunk) / len(line)
                events.append((position, end, 'Speech', chunk))
                position = end
            for index, (name, start, stop, length) in enumerate(shots):
                crop = ''
                if name.startswith('bench'):
                    source = old / f'part-{name[-1]}.mp4'
                    args = ['-ss', start, '-i', source]
                elif name == 'torque':
                    source = v1.CACHE / v1.SHOTS[7] / 'shot-7.mp4'
                    args = ['-ss', start, '-i', source]
                    crop = 'crop=1560:878,'
                else:
                    args = ['-framerate', 15, '-start_number', 1 + round(start * 15),
                            '-i', render_root / name / 'frame-%04d.png']
                part = work / f'cut-{number}-{index}.mp4'
                if not part.exists():
                    # The road renders are cached separately from the cut.
                    v1.ffmpeg(*args, '-an', '-vf',
                              f'trim=duration={stop-start},setpts=(PTS-STARTPTS)*{length/(stop-start)},'
                              f'{crop}scale=1920:1080:flags=lanczos,fps=30,'
                              'tpad=stop_mode=clone:stop_duration=0.2,format=yuv420p',
                              '-t', length, '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', 16, part)
                concat.append(f"file '{part.name}'")
                timeline.append(dict(start=cursor, end=round(cursor+length, 4), picture=name,
                                     source_range=[start, stop], cut_sha256=v1.sha(part)))
                cursor = round(cursor + length, 4)
            timeline[-len(shots)].update(voice_start=section_start+.25,
                                         voice_samples=count, voice_sha256=v1.sha(source_voice), text=line)
    captions = work / 'v2.ass'
    make_ass(captions, events, [(a, b, 'Label', label) for a, b, label in LABELS])
    track = work / 'v2-cuts.txt'
    track.write_text('\n'.join(concat) + '\n')
    v1.ffmpeg('-f', 'concat', '-safe', 0, '-i', track, '-i', speech_path,
              '-stream_loop', -1, '-i', v1.BGM, '-t', cursor,
              '-vf', f'ass={captions}',
              '-filter_complex', f'[2:a]volume=.15,afade=t=out:st={cursor-2}:d=2[m];'
              '[1:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=.94[a]',
              '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', 18,
              '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', v2)
    ab = v1.OUTPUT / f'{v1.TITLE}-AB有声对照.mp4'
    v1.ffmpeg('-i', archive, '-i', v2, '-filter_complex',
              "[0:v]drawtext=text='A / V1':x=45:y=42:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.7[a];"
              "[1:v]drawtext=text='B / V2':x=45:y=42:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.7[b];"
              '[a][0:a][b][1:a]concat=n=2:v=1:a=1[v][s]',
              '-map', '[v]', '-map', '[s]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', 19,
              '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', ab)
    (HERE / 'timeline.json').write_text(json.dumps(dict(
        fps=30, duration=cursor, comparison_switch=75, cuts=timeline, captions=events,
        labels=LABELS, voice='CosyVoice 3.0', music=str(v1.BGM.relative_to(v1.ROOT)),
        v1_sha256=v1.sha(archive), v2_sha256=v1.sha(v2), ab_sha256=v1.sha(ab),
    ), indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
