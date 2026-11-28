"""Bookend the film with matched plates of fine and coarse pepper."""

import argparse
import json
import os
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as pepper


def place_setting(palette, x, number, color):
    pepper.plate(palette, x, 0, 1.37)
    card_x = x * 1.43
    pepper.geo.block("Setting card", (card_x, -1.37, .033), (.65, .42, .047),
                     palette[color], edge=.024)
    digits = bpy.data.curves.new(f"Setting {number}", 'FONT')
    digits.body = number
    digits.align_x = 'CENTER'
    digits.align_y = 'CENTER'
    digits.size = .40
    digits.materials.append(palette["plate"])
    label = bpy.data.objects.new(digits.name, digits)
    bpy.context.collection.objects.link(label)
    label.location = (card_x, -1.37, .061)


def build(shot):
    scene, camera = pepper.geo.setup(0)
    palette = pepper.finishes()
    scene.eevee.taa_render_samples = 6
    scene.eevee.shadow_ray_count = 2
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .42
    pepper.kitchen(palette)
    left, right = -1.73, 1.73
    place_setting(palette, left, "1", "rim")
    place_setting(palette, right, "6", "black")
    pepper.particles(palette, left, 0, .112, .58, 155, (.013, .027), "crumb", 633)
    pepper.particles(palette, right, 0, .115, .58, 38, (.050, .101), "crumb", 452)
    mill, _, head, _, _, _, selector, _ = pepper.mill(palette)
    if shot == 0:
        fine = pepper.falling(palette, left, 0, .112, 1.08, .56, 92, False, -.36, .19)
        coarse = pepper.falling(palette, right, 0, .115, 1.08, .55, 43, True, 1.12, 1.68)
        pepper.aim(camera, (0, 0, .53), (0, -7, 5.6), 7.0)

        def pose(time):
            travel = pepper.eased(time, .48, 1.08)
            mill.location = (left + (right - left) * travel, 0, 1.04)
            selector.rotation_euler.z = -1.275 * travel
            head.rotation_euler.z = (pepper.rotation(time, -.42, .25, .42)
                                     + pepper.rotation(time, 1.08, 1.72, .50))
            fine(time)
            coarse(time)
    else:
        mill.location = (0, 1.72, 0)
        selector.rotation_euler.z = -1.275

        def pose(time):
            phase = pepper.eased(time, 0, 2.9)
            pepper.aim(camera, (0, .80, .93), (.18 - .31 * phase, -2.25, 8),
                       10.12 - .26 * phase)
    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, choices=(0, 1), required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot)
    if "check_mechanics" in globals():
        def measure(_graph):
            return {"mill_x": scene.objects["Mill at table"].location.x}

        if check_mechanics(scene, pose, count, measure, model=lambda _graph: None, substeps=2):
            return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    last_motion = 2.13 if args.shot == 0 else 2.9
    previous_time = previous_path = None
    for frame in range(0, count, 5 if args.preview else 1):
        time = min(frame / pepper.FPS, last_motion)
        path = folder / f"{frame:05}.jpg"
        if not path.is_file():
            if time == previous_time:
                os.link(previous_path, path)
            else:
                scene.frame_set(frame)
                pose(time)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        previous_time, previous_path = time, path


if __name__ == "__main__":
    main()
