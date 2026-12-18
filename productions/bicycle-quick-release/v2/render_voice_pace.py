"""Repace the existing XT narration and recompose subtitles from cached 1080p shots."""

import argparse
import json
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from time import monotonic
import wave

from mechanical_video_next import episode as production, joint_timeline as joint
from mechanical_video_next.blender_runtime import blender_executable
from mechanical_video_next.director_audio import aac_hash, mux_picture
from scripts.common import ROOT, filehash
from scripts.narration import srt_time

from .render_final import HERE, OUTPUT, SUBTITLE_CLOCK_SHA, WORK, render_picture


PREVIEW = WORK / "episode/preview"
STAGE = WORK / "voice-pace"
SAMPLE_RATE = joint.SAMPLE_RATE
SAMPLE_BYTES = 2


def write_pcm(path, pcm):
    with wave.open(str(path), "wb") as out:
        out.setparams((1, SAMPLE_BYTES, SAMPLE_RATE, 0, "NONE", "not compressed"))
        out.writeframes(pcm)


def repace(choices, measured, stage):
    source = PREVIEW / "narration.wav"
    if filehash(source) != choices["source_pcm_sha256"]:
        raise ValueError("The source CosyVoice narration differs from the approved version")
    total = measured["frame_count"] * joint.SAMPLES_PER_FRAME
    master = bytearray(total * SAMPLE_BYTES)
    last_sample = 0
    for take, speech in zip(choices["takes"], measured["speech"], strict=True):
        if take["id"] != speech["id"]:
            raise ValueError(f"Unexpected passage {speech['id']}")
        recording = source
        start_sample, stop_sample = speech["start_sample"], speech["end_sample"]
        if retake := take.get("retake"):
            recording = ROOT / ".voice-data/cache/cosyvoice3/sentences" / retake["cache_key"] / "speech.wav"
            if filehash(recording) != retake["sha256"]:
                raise ValueError(f"The selected CosyVoice take differs for {speech['id']}")
            with wave.open(str(recording), "rb") as audio:
                start_sample, stop_sample = 0, audio.getnframes()
        first_sample = round(take["clips"][0][2] * SAMPLE_RATE)
        report = []
        for start, end, position, tempo in take["clips"]:
            left = start_sample + round(start * SAMPLE_RATE)
            right = stop_sample if end is None else start_sample + round(end * SAMPLE_RATE)
            if not start_sample <= left < right <= stop_sample:
                raise ValueError(f"Clip outside source passage {speech['id']}")
            filters = (f"atrim=start_sample={left}:end_sample={right},asetpts=PTS-STARTPTS,"
                       f"afade=d=0.006,afade=t=out:st={(right-left)/SAMPLE_RATE-0.006:.6f}:d=0.006")
            if tempo != 1:
                filters += f",atempo={tempo}"
            pcm = check_output([
                "ffmpeg", "-v", "error", "-xerror", "-i", recording, "-af", filters,
                "-f", "s16le", "-c:a", "pcm_s16le", "-",
            ])
            cursor = round(position * SAMPLE_RATE)
            end_sample = cursor + len(pcm) // SAMPLE_BYTES
            if not last_sample <= cursor < end_sample <= total:
                raise ValueError(f"Clip overlaps or exceeds the film in {speech['id']}")
            master[cursor*SAMPLE_BYTES:end_sample*SAMPLE_BYTES] = pcm
            last_sample = end_sample
            report.append((position, round(end_sample / SAMPLE_RATE, 3)))
        print(speech["id"], report, flush=True)
        write_pcm(stage / f"{speech['id']}.wav", master[first_sample*SAMPLE_BYTES:last_sample*SAMPLE_BYTES])
    narration = stage / "narration.wav"
    write_pcm(narration, master)
    return narration


def compose(choices, narration, stage):
    props_path = PREVIEW / "edit-props.json"
    if filehash(props_path) != SUBTITLE_CLOCK_SHA:
        raise ValueError("The source picture edit and subtitle text differ from the approved version")
    props = json.loads(props_path.read_text())
    edit = json.loads((HERE / "edit.json").read_text())
    document, cuts = production.load_joint_edit(HERE, edit)
    plan = document["plan"]
    if props["frameCount"] != plan["frame_count"]:
        raise ValueError("The cached picture edit and authored timeline differ")
    blender = blender_executable()
    for row, slot, cut in zip(props["shots"], plan["shots"], cuts, strict=True):
        count = slot["end_frame"] - slot["start_frame"]
        if (row["id"], round(row["seconds"]*30), row["mediaStartFrame"]) != (
                cut["id"], count, cut["source_start_frame"]):
            raise ValueError(f"Picture trim differs for {row['id']}")
        row["media"] = str(render_picture(cut, cut.get("source_frames", count), WORK / "xt-final",
                                          blender, cached_only=True))
    previous_end = 0
    for cue, (start, end) in zip(props["cues"], choices["subtitle_times"], strict=True):
        if not previous_end <= start < end <= 1000 * props["duration"]:
            raise ValueError(f"Invalid revised subtitle time for {cue['text']}")
        cue.update(start=start / 1000, end=end / 1000)
        previous_end = end

    track = stage / "mix.m4a"
    clicks = [(slot["start_frame"] / joint.FPS) + offset
              for slot, shot in zip(plan["shots"], edit["shots"], strict=True)
              for offset in shot.get("clicks", ())]
    production.mix_joint_cached(narration, ROOT / edit["bgm"], props["duration"], clicks,
                                track, document["sounds"])
    picture = stage / "picture.mp4"
    output = OUTPUT / Path(edit["output"]).with_stem(f"{Path(edit['output']).stem}-语速修订")
    print("Compose cached 1080p picture with revised subtitle timing", flush=True)
    production.compose_ffmpeg(props, picture, stage / "ffmpeg.log", preview=False, picture_only=True)
    srt = "\n".join(f'{i}\n{srt_time(cue["start"])} --> {srt_time(cue["end"])}\n{cue["text"]}\n'
                    for i, cue in enumerate(props["cues"], 1))
    with TemporaryDirectory(prefix=".qr-voice-", dir=OUTPUT) as temp:
        candidate = Path(temp) / output.name
        mux_picture(picture, track, candidate, encoded=True)
        video = joint.validate_rendered_film(candidate, plan)
        if (video["width"], video["height"]) != (1920, 1080) or aac_hash(candidate) != aac_hash(track):
            raise ValueError("The finished picture or muxed narration differs from the prepared tracks")
        candidate_srt = candidate.with_suffix(".srt")
        candidate_srt.write_text(srt, encoding="utf-8")
        candidate.replace(output)
        candidate_srt.replace(output.with_suffix(".srt"))
    print(f"{output} · SHA-256 {filehash(output)}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice-only", action="store_true", help="Write paced speech before subtitles and mix")
    args = parser.parse_args()
    started = monotonic()
    STAGE.mkdir(parents=True, exist_ok=True)
    choices = json.loads((HERE / "voice_pace.json").read_text())
    measured = json.loads((PREVIEW / "narration-timeline.json").read_text())
    narration = repace(choices, measured, STAGE)
    if not args.voice_only:
        compose(choices, narration, STAGE)
    print(f"Completed in {monotonic()-started:.1f}s", flush=True)


if __name__ == "__main__":
    main()
