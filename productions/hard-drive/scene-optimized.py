"""Reframe the actuator and visualize two successive servo-burst reads."""
import argparse
import json
from pathlib import Path
import runpy
import sys

import bpy

original = runpy.run_path(str(Path(__file__).with_name("scene.py")))
setup, camera, ease, finishes, block, group, surface, pipe = (
    original[key] for key in ("setup", "camera", "ease", "finishes", "block", "group", "surface", "pipe")
)


def torque_shot():
    scene, pose, measure = original["build"](5)

    def reframe(time):
        pose(time)
        slide = ease(time, 0, 6)
        camera(scene.camera, (1.81+.08*slide, -1.91+.04*slide, 1.12),
               (.13, -.40, 1), 11.55-.25*slide)

    return scene, reframe, measure


def emission(name, color, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    emitter = tree.nodes.new("ShaderNodeEmission")
    emitter.inputs["Color"].default_value = (*color, 1)
    emitter.inputs["Strength"].default_value = strength
    tree.links.new(emitter.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    return material, emitter.inputs["Strength"]


def feedback_shot():
    scene, cam = setup(8)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .48
    for light in bpy.data.lights:
        light.energy *= .63
    finish = finishes()
    block("Studio surface", (0,0,-.83), (120,120,.16), finish["ground"], edge=0)
    block("Unwrapped disk patch", (0,0,-.08), (9.45,5.1,.14), finish["shell"], edge=.12)
    for y in (-1.5,0,1.5):
        block("Track guide" if y else "Target track centerline", (0,y,.035), (9.1,.043,.035),
              finish["cyan"] if not y else finish["marks"], edge=.004)
    a, a_glow = emission("Upper servo burst", (.58,.13,.66), .72)
    b, b_glow = emission("Lower servo burst", (.23,.20,.88), .72)
    reader_x = -.92
    passes = []
    for index in range(2):
        pair = group(f"Servo burst pair {index+1}")
        for name, x, y, material in (("A",-.30,.32,a),("B",.30,-.32,b)):
            block(f"{name} magnetic region", (x,y,.085), (.53,.62,.050),
                  material, pair, .025)
        passes.append(pair)

    head = group("Diagram head", (reader_x,.30,.30))
    block("Read head", (0,0,.05), (.30,.34,.095), finish["yellow"], head, .045)
    pipe("Enlarged sampling footprint", [(-.22,-.43,-.04),(.22,-.43,-.04),(.22,.43,-.04),
                                           (-.22,.43,-.04),(-.22,-.43,-.04)],
         .014, finish["yellow"], head)

    arrow = group("Correction arrow")
    pipe("Correction shaft",[(0,.28,.18),(0,.13,.18)],.022,finish["yellow"],arrow)
    surface("Correction tip",[(0,.04,.18),(-.090,.17,.18),(.090,.17,.18)],
            [(0,1,2)],finish["yellow"],arrow)
    arrow.location.x = reader_x+.46

    first = 2.16
    bars = []
    for y, burst_material in ((1.04,a),(.65,b)):
        block("Signal background", (3.19,y,.115), (2.05,.215,.046),
              finish["black"], edge=.025)
        bars.append(block("Read amplitude", (first,y,.154), (2.05,.15,.042),
                          burst_material, edge=.018))

    def pose(time):
        camera(cam, (0,-.05,0), (0,-.0001,1), 10.65)
        offset = .30 * (1-ease(time,3.95,5.23))
        head.location.y = offset
        for pair, begins in zip(passes,(.28,5.08),strict=True):
            pair.location.x = 4.95 - 10.0 * max(0, min(1, (time - begins)/2.08))
            hide = time < begins or time > begins+2.08
            for part in pair.children:
                part.hide_render = hide

        # The two readbacks sample equal track widths. Offset favors the upper
        # burst on the first pass. After correction, both readings are equal.
        before = .34
        first_read = ease(time,1.27,1.79)
        second_read = ease(time,6.07,6.58)
        strength_a = (.5+before)*first_read - before*second_read
        strength_b = (.5-before)*first_read + before*second_read
        for bar, strength in zip(bars,(strength_a,strength_b),strict=True):
            bar.scale.x = max(.0001,strength)
            bar.location.x = first + 1.025*strength
            bar.hide_render = strength < .005
        highlighted = max(ease(time,1.22,1.39)-ease(time,1.83,2.08),
                          ease(time,6.02,6.19)-ease(time,6.63,6.88))
        a_glow.default_value = .72+.35*highlighted
        b_glow.default_value = .72+.35*highlighted
        for part in arrow.children:
            part.hide_render = not 3.92 <= time <= 4.98

    def measure(graph):
        reading_a, reading_b = (bar.evaluated_get(graph).scale.x for bar in bars)
        offset = head.evaluated_get(graph).matrix_world.translation.y
        return {"offset":offset,"reading_a":reading_a,"reading_b":reading_b}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True, choices=(5,8))
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene, pose, measure = (torque_shot if args.shot == 5 else feedback_shot)()
    count = json.loads(args.timing.read_text())[args.shot]
    if "check_mechanics" in globals():
        if check_mechanics(scene, pose, count, measure, model=lambda graph: None, substeps=2):
            return
    scene.render.resolution_percentage = 38 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 7
    output = args.directory/f"shot-{args.shot}"
    output.mkdir(exist_ok=True)
    for frame in range(0,count,4 if args.preview else 1):
        path = output/f"{frame:05}.jpg"
        if not path.is_file():
            scene.frame_set(frame)
            pose(frame/30)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
