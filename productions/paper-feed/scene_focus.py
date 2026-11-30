"""Close views and moving annotation marks for the revised paper-feed edit."""
from pathlib import Path
import runpy

import bpy

# Reuse the evaluated mechanism and the same preflight and render loop.
source = runpy.run_path(str(Path(__file__).with_name("scene.py")),
                         init_globals={key: globals()[key] for key in ("check_mechanics",)
                                       if key in globals()})
environment = source["main"].__globals__
original_build = source["build"]
block, camera, material, profile = (source[key] for key in ("block", "camera", "material", "profile"))


def focus_build(shot):
    scene, original_pose, measure = original_build(shot)
    cam = scene.camera
    tire_mark = scene.objects["Tire rotation marker"]
    blue = material("Graphic blue", (.034, .42, .85), roughness=.45, glow=.25)
    gold = material("Graphic amber", (.93, .34, .042), roughness=.47, glow=.25)
    green = material("Graphic teal", (.06, .64, .46), roughness=.48, glow=.35)
    if shot == 4:
        pad = scene.objects["Separation pad"]
        indicator = block("Separation pad highlight", (0, 0, 0), (.55, .025, .077), green, edge=.008)
    else:
        sheets = (scene.objects["Top sheet"], scene.objects["Second sheet"])
        markers = (
            block("Top paper edge annotation", (0, 0, 0), (.53,.031,.061), blue, edge=.012),
            block("Second paper edge annotation", (0, 0, 0), (.53,.031,.061), gold, edge=.012),
        )
        tire_mark.data.materials.clear()
        tire_mark.data.materials.append(gold)
        tire_mark.scale = (1.45, 1, 1.18)

    def pose(t):
        original_pose(t)
        if shot == 4:
            camera(cam, (-.08,-.4,.38), (.10,-1,.16), 5.0)
            indicator.location = pad.location.x, -.461, pad.location.z
        else:
            camera(cam, (.71,-.41,.41), (.075,-1,.21), 5.8)
            for index, (paper, marker) in enumerate(zip(sheets, markers, strict=True)):
                lead = paper.location.x
                # The highlights sit just outside the exposed section.
                edge_x = lead-.29
                height = profile(edge_x) - (.012 if index == 0 else .117)
                marker.location = edge_x, -.316, height

    return scene, pose, measure


environment["build"] = focus_build
if __name__ == "__main__":
    source["main"]()
