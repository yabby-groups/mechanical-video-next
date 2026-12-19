"""Assemble this episode's short motion preview from Blender frames and channel audio."""

import argparse
from pathlib import Path
import shutil
import subprocess
import wave

import numpy as np

from mechanical_video_next.episode import mix
from mechanical_video_next.joint_timeline import SAMPLE_RATE, binding
from mechanical_video_next.text_layout import font_path
from mechanical_video_next.voice_engines import ENGINE, Synthesizer, load_profile


ROOT = Path(__file__).resolve().parents[2]
FPS = 30
FRAMES = 474
DURATION = FRAMES / FPS
MUSIC = ROOT / "assets/audio/bgm/君哥拆机器-V7.wav"
VOICE = (
    ("opening", "同一个键，打出两种字形。", 1.09, 2.18),
    ("select", "球一边转，找对哪一列，一边歪，找对哪一排。", 1.12, 5.03),
    ("advance", "球退回来，托着它的座子往右走一格。", 1.08, 10.45),
)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-y", *map(str, args)], check=True)


def render_voice(work):
    with Synthesizer() as engine:
        profile = load_profile()
        for name, text, rate, _ in VOICE:
            target = work / f"{name}.wav"
            if not target.is_file():
                path, _ = engine.synthesize({"text": text, "speaking_rate": rate}, profile, ENGINE)
                shutil.copyfile(path, target)


def foley_stem(path):
    """Separate felt-backed impact, key tick, and letter-spacing ticks."""
    stem = np.zeros(round(DURATION * SAMPLE_RATE))
    random = np.random.default_rng(3393)
    t = np.arange(round(.135 * SAMPLE_RATE)) / SAMPLE_RATE

    def tick(frame, amplitude, pitch, decay, metal):
        start = round((frame - 1) * SAMPLE_RATE / FPS)
        noise = np.diff(random.normal(0, .26, t.size + 1))
        attack = np.minimum(t / .0015, 1)
        contact = noise * np.exp(-t * decay * 2)
        ring = (np.sin(2 * np.pi * pitch * t)
                + metal * np.sin(2 * np.pi * 2.41 * pitch * t))
        stem[start:start+len(t)] += amplitude * attack * (contact + ring * np.exp(-t * decay))

    for key in (12, 58):
        tick(key, .13, 790, 146, .72)
    for impact in (18, 64, 162, 294, 429):
        tick(impact, .33, 310, 73, .60)
        tick(impact, .125, 1280, 180, .30)
    for step in (19, 65, 163, 373, 430):
        tick(step, .18, 640, 136, .21)
    tick(277, .08, 1190, 225, .40)  # Ribbon lift in the slow view.
    tick(329, .12, 530, 108, .26)   # Rocker returning to clearance.
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        wav.writeframes((np.clip(stem, -.8, .8) * 32767).astype("<i2").tobytes())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("frames", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    render_voice(args.work)

    voices, picture, sound = (args.work / name for name in
                              ("preview-voice.wav", "preview-picture.mp4", "preview-mix.m4a"))
    foley = args.work / "preview-foley.wav"
    foley_stem(foley)
    delays = []
    inputs = []
    for index, (name, _, _, start) in enumerate(VOICE):
        inputs.extend(("-i", args.work / f"{name}.wav"))
        # Condense the space between the two halves of the selection sentence.
        edit = ("aselect='not(between(t,2.96,3.40))',asetpts=N/SR/TB,atempo=1.08,"
                if name == "select" else "")
        delays.append(f"[{index}:a]{edit}adelay={round(1000*start)}:all=1[v{index}]")
    voice_mix = (";".join(delays) + ";[v0][v1][v2]amix=inputs=3:normalize=0,"
                 f"apad,atrim=duration={DURATION}")
    ffmpeg(*inputs, "-filter_complex", voice_mix, "-ar", SAMPLE_RATE, voices)
    mix(voices, MUSIC, DURATION, (), sound,
        sounds=[{"sample": binding(foley), "start_frame": 0, "end_frame": FRAMES}])

    font = font_path()
    labels = []
    for text, first, last in (("原速", 148, 180), ("慢放", 181, 402), ("原速", 403, 450)):
        labels.append(f"drawtext=fontfile='{font}':text='{text}':x=32:y=28:"
                      "fontsize=h/23:fontcolor=white:shadowcolor=black@0.88:"
                      f"shadowx=1:shadowy=2:enable='between(n,{first-1},{last-1})'")
    ffmpeg("-framerate", FPS, "-start_number", 1, "-i", args.frames / "%04d.jpg",
           "-vf", ",".join(labels), "-frames:v", FRAMES, "-c:v", "libx264",
           "-crf", 18, "-pix_fmt", "yuv420p", picture)
    ffmpeg("-i", picture, "-i", sound, "-map", "0:v:0", "-map", "1:a:0",
           "-c", "copy", "-movflags", "+faststart", args.output)


if __name__ == "__main__":
    main()
