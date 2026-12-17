"""Three views of the same story: use, cutaway, and the held bundle."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scene import build as cutaway, lift_at, position
from cinematic import render_settings
from exterior import build as bundle


def ramp(frame, start, end):
    t = min(1, max(0, (frame - start) / (end - start)))
    return t * t * (3 - 2 * t)


def retime(frame, beats):
    for (lo, first), (hi, last) in zip(beats, beats[1:]):
        if frame <= hi:
            return first + (last - first) * max(0, (frame - lo) / (hi - lo))
    return beats[-1][1]


def section_pose(cues):
    scene, apply_pose = cutaway()
    scene.objects["Anchored end of the strap (cropped)"].hide_render = True
    camera = scene.camera
    original = camera.location.copy()
    key, finish = cues["push_in"]
    near, stop = cues["contact_camera"]

    def pose(frame):
        source = retime(frame, cues["section"])
        change = ramp(frame, key, finish)
        close = ramp(frame, near, stop)
        apply_pose(source)
        camera.data.ortho_scale = 8.65 - 1.15 * change - 1.0 * close
        camera.location = original + Vector((.10 * change, 0, -.50 * change))
        target = Vector((.15 + .20 * change + .30 * close, 0, .47 - .04 * change))
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        return (position(source), lift_at(position(source)), change, close)

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    cues = json.loads((HERE / "motion-cues.json").read_text())
    if args.shot == 1:
        scene, pose = section_pose(cues)
    else:
        scene, pose = bundle(cues, closing=args.shot == 2)

    width, height, samples = (768, 432, 12) if args.preview else (1920, 1080, 20)
    render_settings(scene, "BLENDER_EEVEE", width, height, samples)

    if "check_mechanics" in globals():
        def measure(graph):
            strap = scene.objects["Strap and teeth"].evaluated_get(graph)
            return {"strap_x": strap.matrix_world.translation.x}

        if check_mechanics(scene, lambda seconds: pose(seconds * 30), count,
                           measure, model=lambda graph: None):
            return

    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    rendered = {}
    frames = [args.sample_frame] if args.sample_frame is not None else range(0, count, 3 if args.preview else 1)
    for frame in frames:
        target = folder / f"{frame:05d}.jpg"
        state = pose(frame)
        if not target.exists():
            if state in rendered:
                target.hardlink_to(rendered[state])
            else:
                scene.render.filepath = str(target)
                bpy.ops.render.render(write_still=True)
        rendered[state] = target


if __name__ == "__main__":
    main()
