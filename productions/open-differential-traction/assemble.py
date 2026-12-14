"""Assemble this episode's traction experiment from verified Blender picture and CosyVoice PCM."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import wave

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CACHE = ROOT / "work/tt02-differential/episode"
OUTPUT = ROOT / "output/open-differential-traction"
TITLE = "一只轮子拼命转，车怎么还不走"
SHOTS = {
    0: "433fb1fd0c07403a71d42190f6b70584b12fb764378f164a7fc523db9d6e6d1c",
    6: "64be2a59c9a1140e6089ac1a72186cdaef501ccd773df58e8f3b0b05fb5f3cf5",
    7: "b696378c513af61459564b608bbe2067613e177ad85df21197906db03222cca7",
}
# Shot index, source in/out times, output duration, centered crop width.
CUTS = (
    (7, 4, 11, 9, 1920),
    (6, 0, 10.5, 13, 1920),
    (6, 1.5, 9.2, 14, 950),
    (0, 0.4, 10.4, 10, 1920),
    (7, 0, 13, 15, 1920),
    (7, 9, 15, 14, 1920),
)
BGM = ROOT / "assets/audio/bgm/君哥拆机器-V7.wav"
LABELS = (
    (0, 8.8, "单根驱动桥 · 车桥没有前移"),
    (0, 8.8, r"{\pos(375,165)}滑面 · 轮胎空转"),
    (0, 8.8, r"{\pos(1525,165)}干地 · 轮胎静止"),
    (9, 15.6, "台架实验 · 左轮固定"),
    (15.6, 20.4, "右轮第一圈 · 壳半圈"),
    (20.4, 21.8, "左轮零圈    壳一圈    右轮两圈"),
    (22, 35.8, "同一次实验 · 放大啮合处"),
    (36, 45.8, "转弯 · 两个轮胎走过不同距离"),
    (46, 53.5, "两侧轮端扭矩 · 定性示意"),
    (53.5, 60.8, "抓地越少，两边能用的扭矩越小"),
    (61, 74.5, "轮胎空转快，轮端扭矩仍可能很小"),
)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def sha(path):
    return hashlib.file_digest(path.open("rb"), "sha256").hexdigest()


def stamp(seconds):
    ticks = round(seconds * 100)
    return f"{ticks//360000}:{ticks//6000%60:02}:{ticks//100%60:02}.{ticks%100:02}"


def captions(text):
    clauses = re.findall(r"[^，。？！]{1,15}[，。？！]?", text)
    merged = []
    for clause in clauses:
        if merged and len(merged[-1] + clause) <= 18:
            merged[-1] += clause
        else:
            merged.append(clause)
    return merged


def main(recordings, work):
    work.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    lines = (HERE / "narration.txt").read_text().splitlines()
    assert len(lines) == len(recordings) == len(CUTS)
    events, timeline, picture, cursor = [], [], [], 0
    narration = work / "speech.wav"
    with wave.open(str(narration), "wb") as out:
        out.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        for number, (cut, read, text) in enumerate(zip(CUTS, recordings, lines, strict=True)):
            shot, start, stop, duration, crop = cut
            source = CACHE / SHOTS[shot] / f"shot-{shot}.mp4"
            part = work / f"part-{number}.mp4"
            crop_filter = f"crop={crop}:{crop*9//16//2*2},scale=1920:1080," if crop != 1920 else ""
            ffmpeg("-ss", start, "-i", source, "-an", "-vf",
                   f"trim=duration={stop-start},setpts=(PTS-STARTPTS)*{duration/(stop-start)},"
                   f"{crop_filter}fps=30,tpad=stop_mode=clone:stop_duration=0.15,format=yuv420p", "-t", duration,
                   "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", part)
            picture.append(f"file '{part.name}'")
            with wave.open(str(read), "rb") as take:
                assert (take.getnchannels(), take.getsampwidth(), take.getframerate()) == (1, 2, 48000)
                samples = take.getnframes()
                assert samples + 12000 <= duration * 48000, (number, samples, duration)
                out.writeframes(b"\0" * 24000)
                out.writeframes(take.readframes(samples))
                out.writeframes(b"\0" * (2 * (duration * 48000 - samples - 12000)))
            chunks = captions(text)
            position = cursor + .25
            for chunk in chunks:
                end = position + (samples / 48000) * len(chunk) / len(text)
                events.append((position, end, "Speech", chunk))
                position = end
            timeline.append(dict(start=cursor, end=cursor+duration, picture=str(source.relative_to(ROOT)),
                                 picture_sha256=sha(source), source_range=[start, stop], crop_width=crop,
                                 voice_start=cursor+.25, voice_samples=samples, voice_sha256=sha(read), text=text))
            cursor += duration
    track = work / "shots.txt"
    track.write_text("\n".join(picture)+"\n")
    subs = work / "captions.ass"
    subs.write_text("""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Speech,Hiragino Sans GB,52,&H00FFFFFF,&H00FFFFFF,&H500B1018,&H500B1018,0,0,0,0,100,100,0,0,1,3,0,2,72,72,52,1
Style: Label,Hiragino Sans GB,39,&H00DCF9FF,&H00FFFFFF,&H500B1018,&H500B1018,0,0,0,0,100,100,0,0,1,3,0,8,72,72,52,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
""" + "\n".join(f"Dialogue: 0,{stamp(start)},{stamp(end)},{style},,0,0,0,,{text}"
                    for start, end, style, text in events + [(a,b,"Label",c) for a,b,c in LABELS])+"\n")
    output = OUTPUT / f"{TITLE}-candidate.mp4"
    ffmpeg("-f", "concat", "-safe", 0, "-i", track, "-i", narration, "-stream_loop", -1, "-i", BGM,
           "-t", cursor, "-vf", f"ass={subs}", "-filter_complex",
           f"[2:a]volume=0.15,afade=t=out:st={cursor-2}:d=2[music];"
           "[1:a][music]amix=inputs=2:duration=first:normalize=0,alimiter=limit=.94[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output)
    (HERE / "timeline.json").write_text(json.dumps(
        dict(fps=30, audio_sample_rate=48000, BGM=str(BGM.relative_to(ROOT)), bgm_gain=.15,
             voice_engine="cosyvoice3", candidate_sha256=sha(output), cues=events, labels=LABELS,
             cuts=timeline), ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main([Path(path) for path in sys.argv[2:]], Path(sys.argv[1]).resolve())
