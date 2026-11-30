"""Front tray and its extension, at the documented exterior location."""
import argparse
import json
from math import cos, pi, sin
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    parts = runpy.run_path(str(Path(__file__).with_name("scene.py")))
    setup, colors, camera, ease = (parts[key] for key in ("setup", "colors", "camera", "ease"))
    block, printer, main_module = (parts[key] for key in ("block", "printer", "main_module"))
    scene, cam = setup(1)
    finish = colors()
    printer(finish, full=True)
    main_module(finish)
    block("Studio surface", (0,0,-1.53), (180,180,.30), finish["ground"])
    for obj in scene.objects:
        if ("sheet" in obj.name or obj.name.startswith(("Tray lip","Paper-width guide"))
                or obj.name in {"Tray 1 floor","Tray extension"}):
            obj.hide_render = True
    door = block("Fold-down front panel", (0,0,0), (2.32, 5.18, .19),
                 finish["housing"], edge=.09)
    extension = block("Sliding extension", (0,0,0), (2.68, 3.84, .13),
                      finish["tray"], edge=.07)
    edges = [block(f"Tray guide {i}", (0,0,0), (.83,.14,.16),
                   finish["recess"], edge=.045) for i in range(2)]
    hinge = Vector((-.90, 0, -.58))

    def place(obj, distance, side, height, angle):
        obj.rotation_euler.y = angle
        obj.location = hinge + Vector((-distance*cos(angle) + height*sin(angle), side,
                                       distance*sin(angle) + height*cos(angle)))

    count = json.loads(args.timing.read_text())[args.shot]
    folder = args.directory/f"shot-{args.shot}"
    folder.mkdir(exist_ok=True)
    scene.render.resolution_percentage = 42 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 8
    for frame in range(0,count,3 if args.preview else 1):
        path = folder/f"{frame:05}.jpg"
        if path.is_file():
            continue
        time = frame/30
        open_amount = ease(time,.46,2.28)
        slide = ease(time,2.28,4.05)
        angle = (1-open_amount)*pi/2
        place(door, 1.15, 0, 0, angle)
        place(extension, 1.25 + 2.13*slide, 0, -.12, angle)
        extension.hide_render = open_amount < .80
        for edge, side in zip(edges,(-2.16,2.16),strict=True):
            place(edge,.67,side,.17,angle)
        camera(cam, (.20-.65*slide,0,1.38), (-1,-1.02,.68), 13.6)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
