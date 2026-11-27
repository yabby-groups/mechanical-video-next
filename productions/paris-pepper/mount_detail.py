"""Show the exposed guide from the screw-head side of the bottle base."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as pepper


build_exploded_view = pepper.build


def build(shot):
    scene, separate = build_exploded_view(shot)
    camera = scene.camera
    camera_location = camera.location.copy()
    camera_rotation = camera.rotation_euler.copy()
    camera_scale = camera.data.ortho_scale
    covered_parts = ("Bottom selector", "Stationary burr", "Rotating burr", "Spindle")
    foreground = [child for name in covered_parts for child in scene.objects[name].children_recursive]
    foreground.append(scene.objects["Molded carrier boundary"])
    for part in scene.objects["Fixed ivory guide"].children:
        if part.name.startswith(("Opposed screw", "Screw recess")):
            part.location.z -= .033
    light = bpy.data.lights.new("Screw-face fill", "AREA")
    light.energy, light.size = 235, 3.5
    lamp = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(lamp)
    lamp.location = (-.9, -1.7, -2.7)
    pepper.geo.look(lamp, (0, 0, 2.2))

    def pose(time):
        separate(time)
        detail = time >= 3.75
        lamp.hide_render = not detail
        for obj in foreground:
            obj.hide_render = detail
        if detail:
            drift = pepper.eased(time, 3.75, 6.25)
            pepper.aim(camera, (0, 0, 2.23), (.11 - .19 * drift, -.41, -5.1), 3.8 - .25 * drift)
        else:
            camera.location = camera_location
            camera.rotation_euler = camera_rotation
            camera.data.ortho_scale = camera_scale

    return scene, pose


if __name__ == "__main__":
    pepper.build = build
    pepper.MOTION[7] = (0, 6.25)
    if "check_mechanics" in globals():
        pepper.check_mechanics = check_mechanics
    pepper.main()
