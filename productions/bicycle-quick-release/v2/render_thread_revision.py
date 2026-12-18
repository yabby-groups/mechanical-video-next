"""Rebuild the XT nut motion and updated overlays over the paced V2 mix."""

from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from subprocess import check_output, run
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from mechanical_video_next import episode as production, joint_timeline as joint
from mechanical_video_next.blender_runtime import blender_executable
from mechanical_video_next.director_audio import aac_hash, mux_picture
from mechanical_video_next.workflow import lock
from scripts.common import ROOT, digest, filehash

from .render_final import HERE, OUTPUT, SUBTITLE_CLOCK_SHA, WORK, render_picture
from .render_voice_pace import PREVIEW


BASE = "156ce258fee5c09f041b13235e21d49c34820234"
PACED_SHA = "d6d2cbb12f1ecf4d7578fdb09afdbab8394ae0c091dbf8b9a7b74e9f713d2631"
MOTION = {"through-axle", "exploded", "thread"}
OVERLAYS = {"first-reverse", "eccentric", "arc", "short-travel", "peak", "stop",
            "bias", "return-over", "uphill", "release"}


def cached_picture(cut, count, work, blender):
    scene = cut.get("scene", "scene.py")
    shot = cut["scene_shot"]
    files = [str((HERE / path).resolve().relative_to(ROOT)) for path in (scene, *cut["scene_inputs"])]
    previous = digest({
        "files": {path: sha256(check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)).hexdigest()
                  for path in files},
        "shot": shot, "frames": count, "size": [1920, 1080],
        "blender": [str(blender), blender.stat().st_mtime_ns],
    })
    cached = work / previous
    picture = cached / f"shot-{shot}.mp4"
    if cut["id"] not in OVERLAYS:
        return picture if picture.is_file() else render_picture(cut, count, work, blender)
    manifest = cached / "graphics.json"
    if not manifest.is_file():
        return render_picture(cut, count, work, blender)
    graphics = HERE / ("final_graphics.py" if scene == "final_scene.py" else "graphics.py")
    updated = work / digest([previous, filehash(graphics), filehash(HERE / "graphics.py")])
    picture = updated / f"shot-{shot}.mp4"
    if not picture.is_file():
        started = monotonic()
        print(f"Redraw {cut['id']} ({count} frames)", flush=True)
        frames = updated / f"shot-{shot}"
        frames.mkdir(parents=True, exist_ok=True)
        run([sys.executable, str(graphics), cut["id"], str(manifest), str(frames)], check=True)
        production.encode_shot(frames, count, picture)
        print(f"Done {cut['id']} in {monotonic()-started:.1f}s", flush=True)
    return picture


def main():
    started = monotonic()
    edit = json.loads((HERE / "edit.json").read_text())
    document, cuts = production.load_joint_edit(HERE, edit)
    plan = document["plan"]
    stem = Path(edit["output"]).stem
    paced = OUTPUT / f"{stem}-语速修订.mp4"
    output = OUTPUT / f"{stem}-旋向修订.mp4"
    props_file = PREVIEW / "edit-props.json"
    if filehash(paced) != PACED_SHA or filehash(props_file) != SUBTITLE_CLOCK_SHA:
        raise ValueError("The paced mix or source picture edit differs from the prior film")
    props = json.loads(props_file.read_text())
    choices = json.loads((HERE / "voice_pace.json").read_text())
    for cue, (left, right) in zip(props["cues"], choices["subtitle_times"], strict=True):
        cue.update(start=left / 1000, end=right / 1000)

    work = WORK / "xt-final"
    work.mkdir(parents=True, exist_ok=True)
    blend = blender_executable()
    with lock(work / ".episode.lock", wait=True):
        with lock(ROOT / "work/production.lock", wait=True):
            for row, cut, slot in zip(props["shots"], cuts, plan["shots"], strict=True):
                count = slot["end_frame"] - slot["start_frame"]
                if (row["id"], round(row["seconds"]*30), row["mediaStartFrame"]) != (
                        cut["id"], count, cut["source_start_frame"]):
                    raise ValueError(f"Picture trim differs for {row['id']}")
                source_count = cut.get("source_frames", count)
                renderer = render_picture if cut["id"] in MOTION else cached_picture
                row["media"] = str(renderer(cut, source_count, work, blend))

        with TemporaryDirectory(prefix=".qr-thread-", dir=OUTPUT) as temp:
            picture = Path(temp) / "picture.mp4"
            candidate = Path(temp) / output.name
            production.compose_ffmpeg(props, picture, work / "thread-revision-ffmpeg.log",
                                      preview=False, picture_only=True)
            mux_picture(picture, paced, candidate, encoded=True)
            stream = joint.validate_rendered_film(candidate, plan)
            if (stream["width"], stream["height"]) != (1920, 1080) or aac_hash(candidate) != aac_hash(paced):
                raise ValueError("The revised picture resolution or the paced mix differs")
            if output.exists() and filehash(output) != filehash(candidate):
                raise FileExistsError(output)
            candidate.replace(output)
            copyfile(paced.with_suffix(".srt"), output.with_suffix(".srt"))
    print(f"{output} · SHA-256 {filehash(output)} · {monotonic()-started:.1f}s", flush=True)


if __name__ == "__main__":
    main()
