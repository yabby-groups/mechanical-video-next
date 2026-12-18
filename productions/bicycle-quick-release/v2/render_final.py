"""Render the approved XT V2 edit at 1080p with the existing picture and mix tools."""

from pathlib import Path
import json
from subprocess import run
from time import monotonic

from mechanical_video_next import episode as production
from mechanical_video_next import joint_timeline
from mechanical_video_next.blender_runtime import blender_executable
from mechanical_video_next.director_audio import aac_hash, mux_picture
from mechanical_video_next.workflow import lock
from scripts.common import ROOT, digest, filehash


HERE = Path(__file__).resolve().parent
WORK = ROOT / "work/bicycle-quick-release/v2"
OUTPUT = ROOT / "output/v2"
WORKPRINT = OUTPUT / "自行车前轮快拆-v2-Shimano-XT-完整有声动稿-preview-18.mp4"
WORKPRINT_SHA = "02e19532a2728ee72ece0646133961ccad76782dd3f2b4618bc420d8bbb9465f"
SUBTITLE_CLOCK_SHA = "e0282bfb0c54fe9d558385e22c96134bb2a46491a2526b63e4879b06076d4eb9"


def render_picture(cut, count, work, blender, *, cached_only=False):
    shot = cut["scene_shot"]
    scene = HERE / cut.get("scene", "scene.py")
    files = [scene, *(HERE / path for path in cut["scene_inputs"])]
    key = digest({"files": {str(p.resolve().relative_to(ROOT)): filehash(p) for p in files},
                  "shot": shot, "frames": count, "size": [1920, 1080],
                  "blender": [str(blender), blender.stat().st_mtime_ns]})
    directory = work / key
    directory.mkdir(exist_ok=True)
    picture = directory / f"shot-{shot}.mp4"
    if not picture.exists():
        if cached_only:
            raise FileNotFoundError(picture)
        timing = directory / "timing.json"
        timing.write_text(json.dumps([0]*shot+[count]))
        started = monotonic()
        print(f"Render {cut['id']} ({count} frames)", flush=True)
        with (directory / "blender.log").open("w") as log:
            run([str(blender), "-b", "-t", "6", "--python-exit-code", "1",
                 "-P", str(scene), "--", "--timing", str(timing),
                 "--directory", str(directory), "--shot", str(shot)],
                stdout=log, stderr=log, check=True)
        production.encode_shot(directory / f"shot-{shot}", count, picture)
        print(f"Done {cut['id']} in {monotonic()-started:.1f}s", flush=True)
    return picture


def main():
    edit = json.loads((HERE / "edit.json").read_text())
    document, cuts = production.load_joint_edit(HERE, edit)
    plan = document["plan"]
    counts = [row["end_frame"]-row["start_frame"] for row in plan["shots"]]
    work = WORK / "xt-final"
    work.mkdir(parents=True, exist_ok=True)
    output = OUTPUT / edit["output"]
    if filehash(WORKPRINT) != WORKPRINT_SHA:
        raise ValueError("The approved picture edit and mix have changed")
    props_file = WORK / "episode/preview/edit-props.json"
    if filehash(props_file) != SUBTITLE_CLOCK_SHA:
        raise ValueError("The approved subtitle clock has changed")
    with lock(work / ".episode.lock", wait=True):
        with lock(ROOT / "work/production.lock", wait=True):
            blender = blender_executable()
            pictures = [render_picture(cut, cut.get("source_frames", count), work, blender)
                        for cut, count in zip(cuts, counts, strict=True)]

        # Preserve the approved subtitle windows and use the complete original AAC mix.
        props = json.loads(props_file.read_text())
        clock = [(row["id"], round(row["seconds"]*30), row.get("mediaStartFrame", 0))
                 for row in props["shots"]]
        expected = [(cut["id"], count, cut["source_start_frame"])
                    for cut, count in zip(cuts, counts, strict=True)]
        if clock != expected or props["frameCount"] != plan["frame_count"]:
            raise ValueError("The workprint subtitle clock differs from the final edit")
        for row, path in zip(props["shots"], pictures, strict=True):
            row["media"] = str(path)
        video = work / "picture.mp4"
        candidate = work / output.name
        print("Compose 1080p picture with the approved subtitle clock", flush=True)
        production.compose_ffmpeg(props, video, work / "ffmpeg.log", preview=False,
                                  picture_only=True)
        mux_picture(video, WORKPRINT, candidate, encoded=True)
        stream = joint_timeline.validate_rendered_film(candidate, plan)
        if (stream["width"], stream["height"]) != (1920, 1080):
            raise ValueError("The finished film must be 1920×1080")
        if aac_hash(candidate) != aac_hash(WORKPRINT):
            raise ValueError("The finished mix differs from the approved AAC packets")
        if output.exists() and filehash(output) != filehash(candidate):
            raise FileExistsError(output)
        candidate.replace(output)
        print(output)


if __name__ == "__main__":
    main()
