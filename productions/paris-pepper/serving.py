"""Match the selector to the coarse and fine samples in the kitchen scenes."""

import argparse
import json
import os
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as pepper


COARSE_ANGLE = -5 * .255
CHANGEOVER = {13: (1.77, 2.27), 16: (2.55, 3.0), 23: (2.55, 3.0)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, choices=(0, 1, 13, 14, 16, 23), required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    shot = args.shot
    count = json.loads(args.timing.read_text())[shot]
    scene, pose = pepper.build(shot)
    scene.render.resolution_percentage = 38 if args.preview else 100
    selector = scene.objects["Bottom selector"]
    transition = CHANGEOVER.get(shot)
    start, end = pepper.MOTION[shot]
    folder = args.directory / f"shot-{shot}"
    folder.mkdir(parents=True, exist_ok=True)

    previous_time = previous_path = None
    for frame in range(0, count, 5 if args.preview else 1):
        time = max(start, min(frame / pepper.FPS, end))
        path = folder / f"{frame:05}.jpg"
        if not path.is_file():
            if time == previous_time:
                os.link(previous_path, path)
            else:
                scene.frame_set(frame)
                pose(time)
                selector.rotation_euler.z = COARSE_ANGLE * pepper.eased(time, *transition) if transition else COARSE_ANGLE
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        previous_time, previous_path = time, path


if __name__ == "__main__":
    main()
