"""Reframe the exit and isolate the two wheels under the gold tread."""
from pathlib import Path
import runpy

from mathutils import Vector

original = runpy.run_path(str(Path(__file__).with_name("scene.py")))
original_main = original["main"]
original_build = original["build"]


def set_material(obj, material):
    slot = obj.material_slots[0]
    slot.link = "OBJECT"
    slot.material = material


def frame_camera(scene, target, offset, width):
    camera = scene.camera
    camera.location = target + Vector(offset)
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = width


def build(shot, count):
    scene, original_pose, measure = original_build(shot, count)
    selected = scene.objects["Selected"]

    if shot == 0:
        # Expose the near edge of both risers. The far handrail and tiles establish the landing.
        for obj in scene.objects:
            if (obj.name.startswith(("Balustrade rail", "Handrail newel"))
                    and obj.data.splines[0].points[0].co.y < 0):
                obj.hide_render = True
        adjacent = original["material"]("Blue-gray tread ahead", (.085, .32, .44), .39, .33)
        for obj in scene.objects["Step 01"].children:
            if obj.name.startswith(("Cast step", "Longitudinal treads", "Cleated riser")):
                set_material(obj, adjacent)
    else:
        muted = original["material"]("Muted wheels and rails", (.085, .12, .16), .25, .53)
        for obj in scene.objects:
            if obj.name.startswith(("Step chain rail", "Trailing roller rail")):
                set_material(obj, muted)
            elif obj.name.startswith(("Roller", "Hub cap")) and obj.parent.parent != selected:
                set_material(obj, muted)

        for name, color in (("chain", (.025, .60, .82)), ("guide", (.98, .28, .045))):
            hub = scene.objects[f"Selected {name} -1"]
            bright = original["material"](f"Selected {name} highlight", color, .13, .34)
            shader = bright.node_tree.nodes["Principled BSDF"]
            shader.inputs["Emission Color"].default_value = (*color, 1)
            shader.inputs["Emission Strength"].default_value = .36
            roller = next(child for child in hub.children if child.name.startswith("Roller"))
            set_material(roller, bright)
            for child in scene.objects[f"Selected {name} 1"].children:
                if child.name.startswith(("Roller", "Hub cap")):
                    set_material(child, muted)
        level_material = original["material"]("Level guide", (.67, .48, .23), 0, .5)
        guider = level_material.node_tree.nodes["Principled BSDF"]
        guider.inputs["Emission Color"].default_value = (.92, .71, .40, 1)
        guider.inputs["Emission Strength"].default_value = .45
        level_guide = original["boxes"](
            "Wheel center level guide",
            [((x, -.81, 0), (.042, .008, .014)) for x in (-.35, -.275, -.20, -.125)],
            level_material,
            selected,
        )
    scene.view_settings.exposure = -.40

    def pose(t):
        duration = (count - 1) / 30
        u = min(1, t / duration)
        if shot == 0:
            travel = u + 1.64 * u * (1 - u) ** 2
            original_pose(travel * duration)
            x = original["END_X"] - 2.10 + .62 * original["smooth"]((t - 2) / 5)
            target = Vector((x, 0, original["END_Z"] + .21))
            frame_camera(scene, target, (-.15, -8, 2.16), 3.82)
        else:
            original_pose(t)
            x, _, z = selected.location
            level_guide.hide_render = not 3.8 <= t <= 9.2
            frame_camera(scene, Vector((x - .12, -.26, z + .09)), (0, -8, .18), 2.83)

    return scene, pose, measure


if __name__ == "__main__":
    original_main.__globals__["build"] = build
    if "check_mechanics" in globals():
        original_main.__globals__["check_mechanics"] = check_mechanics
    original_main()
