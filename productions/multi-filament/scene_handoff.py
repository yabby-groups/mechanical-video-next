"""Finish the view from the MMU selector to the printer's feed-wheel contact."""
from pathlib import Path
import runpy

import bpy
from mathutils import Vector

source = Path(__file__).with_name("scene.py")
runtime = runpy.run_path(source, init_globals={
    key: globals()[key] for key in ("check_mechanics",) if key in globals()
})


def build(shot):
    if shot != 4:
        raise ValueError("This scene extends the print-head handoff shot")
    scene, pose = runtime["build"](shot)
    material = bpy.data.materials["Filament 3"]
    tube = scene.objects["Printhead inlet teaching section"]
    left = scene.objects["Extruder tooth wheel"]
    right = scene.objects["Extruder idler"]
    metal = bpy.data.materials["Brass nozzle"]
    for wheel in (left, right):
        for position in ((.074, .105, .0), (-.074, .105, .0), (0, .105, .074)):
            # These marks are on the near wheel face in object-local coordinates.
            runtime["cylinder"]("Wheel rotation witness", .013, .009, 0, metal, wheel, sides=12,
                                edge=0).location = (position[0], position[2], position[1]+.023)
    tip = runtime["group"]("Printhead filament tip", parent=tube)
    strand = runtime["cylinder"]("Filament between feed wheels", .036, 1, 0,
                                 material, tube, sides=24, edge=0)

    def place(t):
        pose(t)
        progress = runtime["ease"](t, 9.35, 11.52)
        inlet, length = .42, .84
        tip.location.z = inlet - length * progress
        strand.location.z = (inlet + tip.location.z) / 2
        strand.scale.z = max(.001, length * progress)
        strand.hide_render = progress == 0
        rotation = length * max(0, progress - .48) / .163
        left.rotation_euler.y = rotation
        right.rotation_euler.y = -rotation
        follow = runtime["ease"](t, 7.95, 11.4)
        direction = Vector((1.75, -4.4, 1.60)).normalized()
        camera = scene.camera
        centre = camera.location - direction * 18
        target = centre.lerp(Vector((.77, -3.62, -1.30)), follow)
        scale = camera.data.ortho_scale*(1-follow) + 3.35*follow
        runtime["camera"](camera, target, direction, scale)

    return scene, place


if __name__ == "__main__":
    main = runtime["main"]
    main.__globals__["build"] = build
    main()
