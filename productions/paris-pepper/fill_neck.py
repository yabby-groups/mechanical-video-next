"""View the loading path between the spindle and the wooden neck."""

import argparse
import json
import math
import os
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as pepper
from scene import FPS, aim, eased, finishes, geo, mill, particle, plinth, seed_meshes


def build(shot):
    if shot == 3:
        scene, open_cap = pepper.build(shot)
        grains = [obj for obj in scene.objects if obj.name.startswith("Grain")]

        def pose(t):
            open_cap(t)
            shift = eased(t, 1.45, 3.24)
            aim(scene.camera, (.12 * shift, 0, 5.30 - .40 * shift),
                (1.2 + .6 * shift, -8, 4.25 + 1.4 * shift), 3.95 + .14 * shift)
            for grain in grains:
                grain.hide_render = True

        return scene, pose

    scene, camera = geo.setup(shot)
    palette = finishes()
    scene.eevee.taa_render_samples = 6
    scene.eevee.shadow_ray_count = 2
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .42
    plinth(palette, -.34)
    _, _, cap, _, _, _, _, nut = mill(palette, upper=True)
    for part in [*cap.children, *nut.children]:
        part.hide_render = True

    rng = random.Random(245)
    meshes = seed_meshes(palette, "husk")
    grains = []
    # Centers clear both the .105 spindle radius and the .33 minimum bore radius.
    # Stagger the grains so the vertical free-fall paths remain distinct on screen.
    for index, launch in enumerate((.20, .41, .63, .80, 1.03, 1.24, 1.46, 1.70,
                                    7.15, 7.38, 7.59, 7.80, 8.06, 8.27, 8.53, 8.75)):
        angle = rng.uniform(.15, math.pi - .15)
        radius = rng.uniform(.204, .245)
        size = rng.uniform(.061, .071)
        x, y = radius * math.cos(angle), radius * math.sin(angle)
        obj = particle("Falling whole pepper", meshes[index % len(meshes)], (x, y, 5.75), size, rng)
        grains.append((obj, launch, rng.uniform(2.1, 2.35), rng.uniform(-8, 8)))

    def pose(t):
        inspect = eased(t, 2.45, 6.68)
        aim(camera, (0, 0, 4.52 - .28 * inspect),
            (2.1 - 2.5 * inspect, -5.6 - 1.2 * inspect, 6.3 + 2.6 * inspect),
            3.32 - .25 * inspect)
        for obj, launch, floor, spin in grains:
            elapsed = t - launch
            height = 5.75 - 11.5 * elapsed ** 2
            obj.hide_render = elapsed < 0 or height <= floor
            obj.location.z = max(floor, height)
            obj.rotation_euler.x = spin * max(0, elapsed)
    return scene, pose


def main():
    import bpy

    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot)
    if "check_mechanics" in globals():
        def authored(graph):
            return {"camera_height": scene.camera.evaluated_get(graph).matrix_world.translation.z}

        if check_mechanics(scene, pose, count, authored, model=lambda graph: None, substeps=2):
            return

    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)

    motion_end = 3.24 if args.shot == 3 else 9.4
    hold_frame = None
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f"{frame:05}.jpg"
        t = frame / FPS
        if not path.is_file():
            if hold_frame is not None:
                os.link(hold_frame, path)
            else:
                scene.frame_set(frame)
                pose(t)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        if t >= motion_end and hold_frame is None:
            hold_frame = path


if __name__ == "__main__":
    main()
