"""Edit the Selectric II workprint from retained core frames and new shot caches."""

import argparse
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
import sys
import wave

ROOT = Path(__file__).resolve().parents[2]
FPS = 24
WIDTH, HEIGHT = 960, 540
FINAL_FPS = 30
FINAL_SIZE = (1920, 1080)
MUSIC = ROOT / "assets/audio/bgm/君哥拆机器-V7.wav"
NARRATION = Path(__file__).with_name("workprint-narration.txt")
VOICE_STARTS = (1.16,5.65,14.50,19.45,29.84,40.76,49.73,60.60)


@dataclass(frozen=True)
class Cut:
    name: str
    end_frame: int  # End exclusive on the master timeline.
    first: int
    last: int
    cached: bool = False


CUTS = (
    Cut("machine",32,1,35),
    Cut("key_first",44,6,18,True),
    Cut("first_print",60,19,44,True),
    Cut("unlock",87,1,30),
    Cut("seat",116,1,34),
    Cut("key_second",128,52,64,True),
    Cut("two_impressions",181,65,108,True),
    Cut("find_a",318,1,94),
    Cut("cover_reveal",360,111,147,True),
    Cut("under_key",444,1,54),
    Cut("interposer",592,1,108),
    Cut("select",711,1,80),
    Cut("steel_tapes",900,1,154),
    Cut("align",968,1,58),
    Cut("contact",1140,1,112),
    Cut("strike_speed",1183,1,26),
    Cut("advance",1266,1,122),
    Cut("escapement",1441,1,120),
    Cut("two_balls",1572,1,118),
    Cut("end",1648,1,70),
    Cut("same_line_end",1698,451,474,True),
)
DURATION = CUTS[-1].end_frame / FPS
REVISED_TAKES = frozenset({
    "key_first", "key_second", "seat", "cover_reveal", "under_key", "strike_speed", "advance",
})
PAPER_HOLDS = frozenset({"first_print", "same_line_end"})


def motion_samples(fps=FPS):
    """Map each edit frame to its original scene time, including subframes."""
    start = 0
    for cut in CUTS:
        end = (cut.end_frame * fps + FPS // 2) // FPS
        span = end - start - 1
        for offset in range(span + 1):
            index, fraction = divmod((cut.last - cut.first) * offset, span)
            hold = cut.name in PAPER_HOLDS
            source = cut.first if hold else cut.first + index + fraction / span
            if fps == FINAL_FPS and cut.name == "strike_speed" and offset == round(span * 17 / 42):
                # Preserve the single contact pose at the impact on the new sampling grid.
                source = cut.first + (cut.last - cut.first) * 17 / 42
            needs_render = cut.name in REVISED_TAKES or (fraction != 0 and not hold)
            yield cut, start + offset, source, needs_render
        start = end


def final_samples(folder):
    previous_cut = None
    for cut, output, source, _ in motion_samples(FINAL_FPS):
        if cut != previous_cut:
            first_output = output
            previous_cut = cut
        frame = first_output if cut.name in PAPER_HOLDS else output
        yield cut, output, source, folder / cut.name / f"{frame:04d}.jpg"


def ffmpeg(*args):
    subprocess.run(["ffmpeg","-v","error","-xerror","-y",*map(str,args)],check=True)


def synthesize_voice(folder):
    from mechanical_video_next.voice_engines import ENGINE, Synthesizer, load_profile

    folder.mkdir(parents=True,exist_ok=True)
    lines = NARRATION.read_text().strip().split("\n\n")
    assert len(lines) == len(VOICE_STARTS)
    pending = [(number,text) for number,text in enumerate(lines,1)
               if not (folder/f"{number}.wav").is_file()]
    if pending:
        with Synthesizer() as engine:
            profile = load_profile()
            for number,text in pending:
                text = text.replace("IBM Selectric II","I B M Selectric 二型")
                rendered, _ = engine.synthesize({"text":text,"speaking_rate":1.12},profile,ENGINE)
                shutil.copyfile(rendered,folder/f"{number}.wav")


def build_voice(folder, target):
    from mechanical_video_next.joint_timeline import SAMPLE_RATE

    synthesize_voice(folder)
    args, filters, taps = [], [], []
    for index,position in enumerate(VOICE_STARTS):
        path = folder/f"{index+1}.wav"
        args.extend(("-i",path))
        source = "[%d:a]" % index
        adjustment = "atempo=0.93," if index == 0 else ""
        tap = f"[voice{index}]"
        filters.append(f"{source}{adjustment}adelay={round(position*1000)}:all=1{tap}")
        taps.append(tap)
    filters.append("".join(taps)+f"amix=inputs={len(taps)}:normalize=0,apad,atrim=duration={DURATION}")
    ffmpeg(*args,"-filter_complex",";".join(filters),"-ar",SAMPLE_RATE,target)


def write_foley(path):
    import numpy as np
    from mechanical_video_next.joint_timeline import SAMPLE_RATE

    samples = round(DURATION*SAMPLE_RATE)
    stem = np.zeros(samples)
    rng = np.random.default_rng(19261)

    def tick(time,level,pitch,decay,alloy):
        i = round(time*SAMPLE_RATE)
        t = np.arange(round(.15*SAMPLE_RATE))/SAMPLE_RATE
        edge = np.minimum(t/.0013,1)
        noise = np.diff(rng.normal(0,.28,t.size+1))*np.exp(-t*decay*2.0)
        ring = (np.sin(2*np.pi*pitch*t)+alloy*np.sin(2*np.pi*2.13*pitch*t))*np.exp(-t*decay)
        stem[i:i+len(t)] += level*edge*(noise+ring)

    def impact(at, level):
        tick(at,level,319,69,.48)
        tick(at,level*.39,1220,161,.36)

    for time in (1.62,5.12,17.65):
        tick(time,.125,890,143,.46)
    for time in (1.83,5.33,44.32,48.19):
        impact(time,.31)
    for time in (1.91,5.41,45.73,48.25,51.13,57.74,58.86):
        tick(time,.12,644,146,.31)
    for time,pitch in ((2.94,1290),(3.22,870),(4.38,740),(4.72,1260),
                       (20.56,550),(24.98,860),(26.62,964),(32.19,1320),(34.78,880),
                       (41.41,1010)):
        tick(time,.077,pitch,171,.48)

    # A short powered-cycle sound under the filter shaft turn.
    i = round(24.80*SAMPLE_RATE)
    t = np.arange(round(1.18*SAMPLE_RATE))/SAMPLE_RATE
    envelope = np.sin(np.pi*t/1.18)**1.4
    stem[i:i+len(t)] += .023*envelope*(np.sin(2*np.pi*(105*t+24*t*t))
                                       + .25*np.sin(2*np.pi*282*t))
    with wave.open(str(path),"wb") as track:
        track.setparams((1,2,SAMPLE_RATE,0,"NONE","not compressed"))
        track.writeframes((np.clip(stem,-.84,.84)*32767).astype("<i2").tobytes())


@lru_cache(maxsize=12)
def font(size):
    from PIL import ImageFont
    from mechanical_video_next.text_layout import font_path

    return ImageFont.truetype(str(font_path()),size)


def caption(image, time, *, motion_fix=False, scale=1):
    from PIL import ImageDraw

    draw = ImageDraw.Draw(image)
    pale, shadow = "#f7f4ee","#0f171c"
    if 6.03 < time < 7.43:
        for x,text in ((325,"正体"),(629,"斜体")):
            draw.text((x*scale,454*scale),text,font=font(26*scale),fill="#172126",anchor="mm")
    labels = (
        (18.6,20.95,"键下选字片 · 局部示意"),
        (32.75,35.18,"绿  旋转     蓝  倾斜"),
        (40.49,42.40,"第一下 · 慢放"),
        (47.5,1183/FPS,"常速示意 · 回放") if motion_fix else (47.53,49.10,"常速示意"),
        (53.03,55.45,"进字棘爪 · 局部示意"),
    )
    for first,end,label in labels:
        if first <= time < end:
            draw.text((34*scale,35*scale),label,font=font(25*scale),fill=pale,
                      stroke_width=2*scale,stroke_fill=shadow)


def picture_frames(cached_dir, shot_dir, motion_dir):
    if motion_dir is not None:
        for cut, output, source, needs_render in motion_samples():
            if needs_render:
                yield output, motion_dir / cut.name / f"{output:04}.jpg"
            else:
                folder = cached_dir if cut.cached else shot_dir / cut.name
                yield output, folder / f"{int(source):04}.jpg"
        return
    start = 0
    for cut in CUTS:
        folder = cached_dir if cut.cached else shot_dir / cut.name
        for output in range(start, cut.end_frame):
            progress = (output-start)/(cut.end_frame-start-1)
            source = round(cut.first+(cut.last-cut.first)*progress)
            yield output, folder / f"{source:04}.jpg"
        start = cut.end_frame


def encode_picture(cached_dir, shot_dir, path, motion_dir=None, *, final=False):
    from PIL import Image

    size, fps = (FINAL_SIZE, FINAL_FPS) if final else ((WIDTH, HEIGHT), FPS)
    frames = ([(output, frame) for _, output, _, frame in final_samples(motion_dir)]
              if final else list(picture_frames(cached_dir, shot_dir, motion_dir)))
    for _, frame in frames:
        if not frame.is_file():
            raise FileNotFoundError(frame)
    command = ["ffmpeg","-v","error","-xerror","-y","-f","rawvideo","-pixel_format","rgb24",
               "-video_size",f"{size[0]}x{size[1]}","-framerate",str(fps),"-i","pipe:0",
               "-c:v","libx264","-preset","fast","-crf","17" if final else "19",
               "-pix_fmt","yuv420p",str(path)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as worker:
        previous = None
        for output, frame in frames:
            if frame != previous:
                with Image.open(frame) as jpg:
                    if final and jpg.size != size:
                        raise ValueError(f"Expected native {size} frame, got {jpg.size}: {frame}")
                    picture = jpg.convert("RGB")
                    if picture.size != size:
                        picture = picture.resize(size,Image.Resampling.LANCZOS)
                previous = frame
            image = picture.copy()
            caption(image,output/fps,motion_fix=motion_dir is not None,scale=size[0]//WIDTH)
            worker.stdin.write(image.tobytes())
        worker.stdin.close()
        if worker.wait():
            raise subprocess.CalledProcessError(worker.returncode,command)


def build_cover(cached, shots, out):
    from PIL import Image, ImageDraw, ImageOps

    with Image.open(shots/"find_a/0079.jpg") as image:
        right = ImageOps.fit(image.convert("RGB"),(720,540),centering=(.65,.48))
    cover = Image.new("RGB",(WIDTH,HEIGHT),"#101c23")
    alpha = Image.new("L",right.size)
    alpha.paste(Image.linear_gradient("L").rotate(90,expand=True).resize((225,540)),(0,0))
    alpha.paste(255,(225,0,720,540))
    cover.paste(right,(240,0),alpha)
    with Image.open(cached/"0096.jpg") as image:
        ink = image.convert("RGB").crop((143,85,853,471)).resize((355,193),Image.Resampling.LANCZOS)
    mask = Image.new("L",ink.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,354,192),radius=12,fill=255)
    cover.paste(ink,(65,284),mask)
    text = ImageDraw.Draw(cover)
    text.text((67,69),"IBM SELECTRIC II",font=font(26),fill="#9dd5d1")
    text.text((62,112),"同一个键",font=font(62),fill="#fdf8ed",stroke_width=1)
    text.text((62,187),"两种字形",font=font(62),fill="#fdf8ed",stroke_width=1)
    cover.save(out,quality=95)


def main():
    from mechanical_video_next.episode import mix
    from mechanical_video_next.joint_timeline import SAMPLE_RATE, SAMPLES_PER_FRAME, binding

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cached",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--motion-frames", type=Path,
                        help="Use the retimed edit and retain the existing mix.m4a")
    parser.add_argument("--final", action="store_true", help="Encode native 1080p motion frames")
    args = parser.parse_args()
    if args.final and args.motion_frames is None:
        parser.error("--final requires --motion-frames")
    args.work.mkdir(parents=True,exist_ok=True)
    args.output.mkdir(parents=True,exist_ok=True)
    shot_dir = args.work/"frames"
    video, voice, fx, audio = (args.work/name for name in
                               ("picture.mp4","narration.wav","mechanical-foley.wav","mix.m4a"))
    if args.motion_frames is not None:
        if not audio.is_file():
            raise FileNotFoundError(audio)
        video = args.motion_frames.parent / "picture.mp4"
        encode_picture(args.cached, shot_dir, video, args.motion_frames, final=args.final)
        name = "selectric-ii-final-1080p.mp4" if args.final else "selectric-ii-workprint-motion-fix.mp4"
        ffmpeg("-i",video,"-i",audio,"-map","0:v:0","-map","1:a:0","-c","copy",
               "-movflags","+faststart",args.output/name)
        return
    build_voice(args.work/"voice",voice)
    write_foley(fx)
    mix(voice,MUSIC,DURATION,(),audio,sounds=[
        {"sample":binding(fx),"start_frame":0,"end_frame":round(DURATION*SAMPLE_RATE/SAMPLES_PER_FRAME)}
    ])
    encode_picture(args.cached,shot_dir,video)
    ffmpeg("-i",video,"-i",audio,"-map","0:v:0","-map","1:a:0","-c","copy",
           "-movflags","+faststart",args.output/"selectric-ii-workprint.mp4")
    build_cover(args.cached,shot_dir,args.output/"selectric-ii-cover.jpg")


if __name__ == "__main__":
    main()
