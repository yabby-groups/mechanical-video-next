"""Render the inspection windows from the existing rig at higher pixel density."""

import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from final_scene import CYCLE, EXTERIOR_CUT, make_shot, original, pose


def main():
    job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
    left, top, right, bottom = job["border"]
    for shot, frames in job["shots"].items():
        if shot not in CYCLE:
            raise ValueError(f"Unexpected inspection shot: {shot}")
        rig = make_shot(shot, False)
        scene = rig[0]
        original.render_settings(scene, "BLENDER_EEVEE", 3840, 2160, 48)
        render = scene.render
        render.image_settings.file_format = "PNG"
        render.image_settings.color_mode = "RGB"
        render.use_border = True
        render.border_min_x, render.border_max_x = left / 640, right / 640
        render.border_min_y, render.border_max_y = 1 - bottom / 360, 1 - top / 360
        # Keep the full camera raster so the original marker coordinates still apply.
        render.use_crop_to_border = False
        for frame, path in frames:
            if shot == "release" and frame / 30 >= EXTERIOR_CUT:
                raise ValueError("The exterior uses its 1080p camera frames")
            pose(shot, frame / 30, rig, False)
            target = Path(path)
            staging = target.with_suffix(".tmp.png")
            render.filepath = str(staging)
            bpy.ops.render.render(write_still=True)
            staging.replace(target)


if __name__ == "__main__":
    main()
