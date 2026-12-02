"""Show the MMU3's selected feed contact within the existing idler shot."""

from pathlib import Path
import runpy

import bpy
from mathutils import Vector

runtime = runpy.run_path(Path(__file__).with_name("scene.py"), init_globals={
    key: globals()[key] for key in ("check_mechanics",) if key in globals()
})


def build(shot):
    if shot != 2:
        raise ValueError("The idler detail belongs to the common feed shaft shot")
    scene, pose = runtime["build"](shot)
    cam = scene.camera
    original_direction = Vector((2.4, -4.0, 1.32)).normalized()
    detail_direction = Vector((3.1, -2.6, 2.25)).normalized()
    contrast = bpy.data.materials["Prusa orange"]
    for suffix in ("", ".001", ".002", ".003", ".004"):
        wheel = scene.objects["Toothed feed wheel" + suffix]
        runtime["block"]("Rotation witness", (.153, 0, -.203),
                         (.016, .074, .064), contrast, wheel, edge=.006)

    def place(seconds):
        pose(seconds)
        reveal = runtime["ease"](seconds, 6.8, 9.65)
        centre = cam.location - original_direction * 18
        aim = centre.lerp(Vector((.13, .36, .10)), reveal)
        direction = original_direction.lerp(detail_direction, reveal)
        scale = cam.data.ortho_scale * (1-reveal) + 3.63 * reveal
        runtime["camera"](cam, aim, direction, scale)

    return scene, place


if __name__ == "__main__":
    main = runtime["main"]
    main.__globals__["build"] = build
    main()
