"""Locally revised opening, valve-plate transition and neutral demonstration."""

import argparse
import json
from math import atan2, cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as original

SHOE_FRAMES = 460
FLAT_FRAME = 35


def opening(count):
    scene, lead = original.build(0, count)
    lead_parts = [part for part in scene.objects if part.type == "MESH"
                  and part.name != "Matte studio floor" and part.parent is None]
    lead_parts.append(scene.objects["Bucket at tip"])
    first_root = original.empty("Fast lift group")
    for part in lead_parts:
        original.attach(part, first_root)

    before = set(scene.objects)
    slow = original.excavator(original.materials())
    slow_parts = [part for part in scene.objects if part not in before]
    second_root = original.empty("Slow lift group")
    for part in slow_parts:
        if part.parent is None:
            original.attach(part, second_root)

    camera = scene.camera
    across = camera.rotation_euler.to_matrix() @ Vector((1, 0, 0))
    lead_rise_duration = count / 30 * .62

    def pose(time):
        elapsed = time - .80
        comparing = elapsed >= 0
        # The first rise of the original shot goes from .52 to .92 radians.
        lead(lead_rise_duration * min(1, max(0, elapsed / 1.12)))
        slow(.52 + .40 * original.ease(elapsed / 4.45))
        first_root.location = across * (-3.25 if comparing else 0)
        second_root.location = across * 3.25
        for part in slow_parts:
            part.hide_render = not comparing
        camera.data.ortho_scale = 14.05 if comparing else 8.3

    return scene, pose


def port_transition(previous_frames):
    # Start one frame after the previous shot, at the same orbit and camera setup.
    scene, side_view = original.build(2, previous_frames)
    camera = scene.camera
    side_target = Vector((0, 0, .02))
    above_target = Vector((0, 0, original.VALVE_Z))
    side_offset = camera.location - side_target
    horizontal = Vector((side_offset.x, side_offset.y, 0)).normalized()
    elevation = atan2(side_offset.z, side_offset.xy.length)
    ring = scene.objects["A cylinder port 0"]

    def pose(time):
        transition = original.ease(time / 1.85)
        ramp = min(time / 1.85, 1.0)
        # Integral of smoothstep. It keeps the shaft phase and rate continuous.
        speed_change = 1.85 * (ramp**3 - .5 * ramp**4) + max(0, time - 1.85)
        side_view(previous_frames / 30 + time - .13 * speed_change)
        height = elevation + (pi / 2 - .002 - elevation) * transition
        target = side_target.lerp(above_target, transition)
        camera.location = target + side_offset.length * (
            horizontal * cos(height) + Vector((0, 0, sin(height))))
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = 7.14 - 2.07 * transition
        ring.scale.x = ring.scale.y = 1 + .42 * transition

    return scene, pose


def neutral(count):
    # The original curve reaches zero at 63 percent of its supplied duration.
    return original.build(5, min(count, int(FLAT_FRAME / .63)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample", type=float)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    timing = json.loads(args.timing.read_text())
    count = timing[args.shot]
    if args.shot == 0:
        scene, pose = opening(count)
    elif args.shot == 3:
        scene, pose = port_transition(SHOE_FRAMES)
    elif args.shot == 5:
        scene, pose = neutral(count)
    else:
        raise ValueError(f"Unexpected revision shot {args.shot}")
    if checker := globals().get("check_mechanics"):
        evaluate = lambda graph: original.measure(args.shot, scene, graph)
        if checker(scene, pose, count, evaluate, model=evaluate, substeps=2):
            return
    scene.render.resolution_percentage = 50 if args.preview or args.sample is not None else 100
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True, exist_ok=True)
    frames = range(0, count, 4 if args.preview else 1)
    if args.sample is not None:
        frames = (round(args.sample * 30),)
    for frame in frames:
        path = directory / f"{frame:05d}.jpg"
        if path.is_file():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
