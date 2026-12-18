"""Render the XT reference views and a short installation motion in Blender."""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "blender")]

from cinematic import area, render_settings, studio_world
from xt_m8000 import CLOSED, HIGH_POINT, OPEN, build, set_pose


def camera_pose(camera, target, direction, width, roll=0):
    focus = Vector(target)
    camera.location = focus + 35*Vector(direction).normalized()
    orientation = (focus-camera.location).to_track_quat("-Z", "Y")
    camera.rotation_euler = (orientation @ Quaternion((0, 0, 1), roll)).to_euler()
    camera.data.ortho_scale = width


def smooth(start, end, fraction):
    t = min(1, max(0, fraction))
    return start+(end-start)*t*t*(3-2*t)


def render_views(out, mode, engine):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mounted = mode != "product"
    section = mode == "section"
    parts = build(mounted=mounted, section=section)
    studio_world(scene, (.40, .47, .57), .52)
    area(scene, "Overhead strip", (-5, -7, 7), (0, 0, 0), 1350, (10, 4), (1., .92, .81))
    area(scene, "Rear reflection", (-2, 5, 8), (0, 0, 0), 1900, (7, 6), (.75, .86, 1.))
    area(scene, "Front fill", (3, -6, -3), (0, 0, 0), 550, (9, 3))
    area(scene, "Lever reflection", (-10, -3, 2), (-6, 0, 0), 230, (2, 7))
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.type = "ORTHO"
    render_settings(scene, engine, 800, 450, 12)
    scene.render.image_settings.file_format = "JPEG"

    def save(name, angle, view):
        set_pose(parts, angle, mounted=mounted)
        camera_pose(camera, *view)
        scene.render.filepath = str(out / f"{name}.jpg")
        bpy.ops.render.render(write_still=True)

    if mode == "product":
        save("model-front", OPEN, ((-.45, 0, -1.85), (0, -1, 0), 19))
        save("model-side", OPEN, ((-6, 0, -2), (-1, 0, 0), 12.8))
        save("model-oblique", OPEN-radians(35), ((-.30, 0, -1.30), (-.08, -1, .45), 27, -.68))
    elif mode == "section":
        save("installed-cutaway", HIGH_POINT, ((-.55, 0, 1.20), (-.065, -1, .075), 18.7))
        # Take away the near lever face for the micro view so the journal is readable.
        for name in ("Forged XT paddle", "Silver teardrop pivot end", "CLOSE side marking", "XT side marking"):
            scene.objects[name].hide_render = True
        save("cam-cutaway", HIGH_POINT, ((-6.18, 0, .15), (-.08, -1, .15), 5.8))
    elif mode == "installed":
        installed_view = ((-2.4, 0, .15), (-.43, -1, .25), 22.8)
        save("installed-open", OPEN, installed_view)
        save("installed-closed", CLOSED, installed_view)
    else:
        width, height, fps = 640, 360, 12
        render_settings(scene, engine, width, height, 8)
        out = out / "frames"
        out.mkdir(exist_ok=True)
        for frame in range(7*fps):
            t = frame/fps
            if t < 3.2:
                angle = smooth(OPEN, CLOSED, (t-.6)/1.8)
            elif t < 4.05:
                angle = smooth(CLOSED, HIGH_POINT, (t-3.2)/.85)
            else:
                angle = smooth(HIGH_POINT, OPEN, (t-4.05)/1.65)
            save(f"{frame:04}", angle, ((-2.4, 0, .15), (-.36-.1*t/7, -1, .24), 21.8))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("mode", choices=("product", "installed", "section", "motion"))
    parser.add_argument("--engine", default="BLENDER_EEVEE")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.out.mkdir(parents=True, exist_ok=True)
    render_views(args.out.resolve(), args.mode, args.engine)
