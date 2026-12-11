"""Render the two fixed poses on either side of the closing cut."""

import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import bpy
    from opening import ENDING_RETURN_FRAME, build_wide_view
    from scene import build

    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build_wide_view(build, args.shot, count)
    scene.render.resolution_percentage = 42 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 6
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    step = 4 if args.preview else 1

    for frames in (range(0, ENDING_RETURN_FRAME, step),
                   range(ENDING_RETURN_FRAME, count, step)):
        if not frames:
            continue
        first = folder / f"{frames.start:05d}.jpg"
        if not first.exists():
            pose(frames.start / 30)
            scene.render.filepath = str(first)
            bpy.ops.render.render(write_still=True)
        for frame in frames[1:]:
            result = folder / f"{frame:05d}.jpg"
            if not result.exists():
                result.hardlink_to(first)


if __name__ == "__main__":
    main()
