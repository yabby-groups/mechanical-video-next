"""Rebuild the V2 picture directly from its render frames and timed graphics."""

from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from shutil import copyfile
from subprocess import PIPE, Popen, check_output, run
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from PIL import Image, ImageDraw

from mechanical_video_next import episode as production, joint_timeline as joint, text_layout
from mechanical_video_next.blender_runtime import blender_executable
from mechanical_video_next.director_audio import aac_hash, mux_picture
from mechanical_video_next.workflow import lock
from scripts.common import ROOT, digest, filehash

from .render_final import HERE, OUTPUT, SUBTITLE_CLOCK_SHA, WORK
from .render_thread_revision import BASE, MOTION, PREVIEW

sys.path.insert(0, str(HERE))
from graphics import decorate
from final_graphics import FACE_CROP, MAIN_CROP, decorate as decorate_final, inspection

PRIOR_REVISION = "900bb4ccd0f4ae5723168d857dcbd1fabc11e7b3"
PRIOR_SHA = "b620e4c21403119d51c71397c8ebde16e35f44eba0bb9c82e44c4ed2e59bd932"
SIZE = (1920, 1080)
FPS = 30
STAGE = WORK / "picture-quality"
CROP_RENDERER = HERE / "quality_crops.py"
BORDER = [min(MAIN_CROP[0], FACE_CROP[0]) - 2, min(MAIN_CROP[1], FACE_CROP[1]) - 2,
          max(MAIN_CROP[2], FACE_CROP[2]) + 2, max(MAIN_CROP[3], FACE_CROP[3]) + 2]


def source_frames(cut, count, blender):
    scene = cut.get("scene", "scene.py")
    paths = [(HERE / name).resolve().relative_to(ROOT) for name in (scene, *cut["scene_inputs"])]
    revision = PRIOR_REVISION if cut["id"] in MOTION else BASE
    key = digest({
        "files": {str(path): sha256(check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)).hexdigest()
                  for path in paths},
        "shot": cut["scene_shot"], "frames": cut.get("source_frames", count), "size": list(SIZE),
        "blender": [str(blender), blender.stat().st_mtime_ns],
    })
    manifest = WORK / "xt-final" / key / "graphics.json"
    rows = json.loads(manifest.read_text())
    start = cut["source_start_frame"]
    return [rows[f"{frame:05d}.jpg"] for frame in range(start, start + count)]


def render_windows(tracks, blender):
    # Include the live scene files because the crop renderer imports that rig.
    names = ["quality_crops.py", "final_scene.py", "scene.py", "motion.py", "xt_m8000.py",
             "../../../blender/cinematic.py"]
    key = digest([BORDER, [filehash(HERE / name) for name in names],
                  str(blender), blender.stat().st_mtime_ns])
    pictures, missing = {}, {}
    for cut, frames in tracks:
        shot = cut["id"]
        for source, _, row in frames:
            if "extension" not in row or source in pictures:
                continue
            original = Path(source)
            target = STAGE / "inspection" / key / original.parent.parent.name / original.with_suffix(".png").name
            pictures[source] = target
            if not target.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                missing.setdefault(shot, []).append([int(original.stem), str(target)])
    if missing:
        job = STAGE / "inspection-job.json"
        job.write_text(json.dumps({"border": BORDER, "shots": missing}))
        print(f"Render {sum(map(len, missing.values()))} inspection views at 4K", flush=True)
        with (STAGE / "inspection-blender.log").open("w") as log:
            run([str(blender), "-b", "-t", "6", "--python-exit-code", "1",
                 "-P", str(CROP_RENDERER), "--", str(job)], stdout=log, stderr=log, check=True)
    return pictures


def load_tracks(blender):
    edit = json.loads((HERE / "edit.json").read_text())
    doc, cuts = production.load_joint_edit(HERE, edit)
    plan = doc["plan"]
    tracks = [(cut, source_frames(cut, slot["end_frame"] - slot["start_frame"], blender))
              for cut, slot in zip(cuts, plan["shots"], strict=True)]
    return edit, plan, tracks


def timed_labels(tracks):
    props_file = PREVIEW / "edit-props.json"
    if filehash(props_file) != SUBTITLE_CLOCK_SHA:
        raise ValueError("The original subtitle clock has changed")
    props = json.loads(props_file.read_text())
    for (cut, frames), row in zip(tracks, props["shots"], strict=True):
        clock = row["id"], round(row["seconds"] * FPS), row["mediaStartFrame"]
        if clock != (cut["id"], len(frames), cut["source_start_frame"]) or row.get("crop"):
            raise ValueError(f"Cached picture differs from the edit for {cut['id']}")

    pace = json.loads((HERE / "voice_pace.json").read_text())
    items = [dict(cue, layer="subtitle", start=left / 1000, end=right / 1000)
             for cue, (left, right) in zip(props["cues"], pace["subtitle_times"], strict=True)]
    items += props["annotations"]
    style = text_layout.scaled_style(*SIZE)
    for item in items:
        left, top, right, bottom = style[item["layer"]]["safe_box"]
        offset = item.get("center_y", (top + bottom) / (2 * SIZE[1])) * SIZE[1] - (top + bottom) / 2
        item["box"] = left, top + offset, right, bottom + offset
    errors = text_layout.validate_layout(items, width=SIZE[0], height=SIZE[1], movable_subtitles=True)
    if errors:
        raise ValueError(f"Invalid text layout: {errors}")

    stroke = round(style["stroke_width"])
    by_frame = [[] for _ in range(props["frameCount"])]
    for item in items:
        layer, text = item["layer"], item["text"]
        font = text_layout.measured_font(style[layer]["font_size"], style)
        x0, y0, x1, y1 = font.getbbox(text, stroke_width=stroke)
        label = Image.new("RGBA", (x1 - x0, y1 - y0))
        ImageDraw.Draw(label).text((-x0, -y0), text, font=font, fill=style["fill"],
                                   stroke_width=stroke, stroke_fill=style["stroke"])
        left, top, right, bottom = map(round, item["box"])
        x = (left + right - label.width) // 2 if layer == "subtitle" else left
        y = (top + bottom - label.height) // 2
        start, end = (ceil(item[key] * FPS - 1e-10) for key in ("start", "end"))
        for frame_labels in by_frame[start:end]:
            frame_labels.append((label, (x, y)))
    return by_frame


def picture_frames(tracks, windows, labels):
    index = 0
    last_path, raw = None, None
    for cut, frames in tracks:
        shot = cut["id"]
        draw = decorate_final if cut.get("scene") == "final_scene.py" else decorate
        for source, t, row in frames:
            path = windows.get(source, source)
            if path != last_path:
                with Image.open(path) as image:
                    raw = image.convert("RGB")
                last_path = path
            image = inspection(raw, shot, t, row, size=SIZE) if source in windows else draw(raw, shot, t, row)
            if image.size != SIZE:
                raise ValueError(f"Unexpected raster in {shot} at frame {index}")
            for label, xy in labels[index]:
                image.paste(label, xy, label)
            yield image
            index += 1


def encode(frames, output, *, crf=14):
    # Convert the display RGB once, after both authored graphics and subtitles.
    width, height = SIZE
    command = ["ffmpeg", "-v", "error", "-xerror", "-y", "-f", "rawvideo",
               "-pixel_format", "rgb24", "-video_size", f"{width}x{height}",
               "-framerate", str(FPS), "-i", "pipe:0", "-an", "-filter_threads", "2",
               "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,"
               "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
               "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-threads", "6",
               "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(output)]
    with Popen(command, stdin=PIPE) as process:
        try:
            for image in frames:
                process.stdin.write(image.tobytes())
        finally:
            process.stdin.close()
        if process.wait():
            raise RuntimeError(f"H.264 encode failed for {output}")


def main():
    start = monotonic()
    STAGE.mkdir(parents=True, exist_ok=True)
    blender = blender_executable()
    edit, plan, tracks = load_tracks(blender)
    stem = Path(edit["output"]).stem
    prior = OUTPUT / f"{stem}-旋向修订.mp4"
    output = OUTPUT / f"{stem}-画质修订.mp4"
    if filehash(prior) != PRIOR_SHA:
        raise ValueError("The source film for the approved audio has changed")
    labels = timed_labels(tracks)
    with lock(STAGE / ".episode.lock", wait=True):
        with lock(ROOT / "work/production.lock", wait=True, waiting="Waiting for inspection pictures"):
            windows = render_windows(tracks, blender)
        composite_start = monotonic()
        with TemporaryDirectory(prefix=".qr-quality-", dir=OUTPUT) as temp:
            picture = Path(temp) / "picture.mp4"
            candidate = Path(temp) / output.name
            print("Composite 1080p RGB frames and encode once", flush=True)
            encode(picture_frames(tracks, windows, labels), picture)
            mux_picture(picture, prior, candidate, encoded=True)
            stream = joint.validate_rendered_film(candidate, plan)
            video_format = (stream["width"], stream["height"], stream["pix_fmt"], stream["color_range"],
                            stream["color_space"], stream["color_primaries"], stream["color_transfer"])
            if video_format != (*SIZE, "yuv420p", "tv", "bt709", "bt709", "bt709"):
                raise ValueError(f"Unexpected final picture format: {video_format}")
            if aac_hash(candidate) != aac_hash(prior):
                raise ValueError("The AAC mix differs from the approved audio packets")
            if output.exists() and filehash(output) != filehash(candidate):
                raise FileExistsError(output)
            candidate.replace(output)
            copyfile(prior.with_suffix(".srt"), output.with_suffix(".srt"))
    print(f"{output} · SHA-256 {filehash(output)}", flush=True)
    print(f"Composite and verify {monotonic() - composite_start:.1f}s · total {monotonic() - start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
