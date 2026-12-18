"""Workprint photography using the original episode's Blender assembly."""

import argparse
import importlib.util
import json
from math import pi, sin, cos
from pathlib import Path
import subprocess
import sys
from time import monotonic

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import motion

spec = importlib.util.spec_from_file_location("original_qr", HERE.parent / "scene.py")
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
from cinematic import area, render_settings, surface

CAMERA = {
    # target x, target z, shoulder angle, tilt, width
    "wheel": [(-1.55, .70, -.53, .24, 18.6), (-2.35, .04, -.42, .18, 13.8)],
    "first-reverse": [(-4.75, -1.12, -.17, .05, 7.8)],
    "through-axle": [(-4.12, .08, -.26, .13, 7.4), (2.75, .08, .24, .12, 7.4)],
    "sandwich": [(-.48, .08, -.07, .07, 11.7)],
    "eccentric": [(-5.08, .49, -.10, .055, 5.05), (-5.01, .38, -.043, .033, 4.6)],
    "exploded": [(-.48, .06, -.19, .14, 15.9), (-.42, .09, -.11, .10, 14.45)],
    "short-travel": [(-4.56, .51, -.05, .025, 4.55)],
    "uphill": [(-4.76, -.48, -.04, .031, 7.05)],
    "bias": [(-5.01, -.54, -.10, .14, 7.25), (-5.12, -.65, -.25, .13, 7.45)],
    "arc": [(-4.18, .85, -.06, .025, 8.05)],
    "take-up": [(-.65, .18, -.052, .055, 11.95)],
    "stored-load": [(-.47, -.29, -.075, .06, 11.05), (-.22, -.28, .01, .07, 10.64)],
    "thread": [(4.01, .20, .31, .18, 4.65), (4.16, .19, .085, .08, 4.20)],
    "compare": [(-.49, .36, 0., 0., 12.35)],
    "peak": [(-4.90, -1.12, -.14, .05, 7.7)],
    "stop": [(-4.90, -1.12, -.14, .05, 7.7)],
    "return-over": [(-4.75, -1.12, -.17, .05, 7.8)],
    "release": [(-2.13, -.24, -.44, .18, 13.9), (-1.46, .75, -.53, .24, 17.4)],
}

PARTS = (
    "Lever and eccentric axis", "Cam housing", "Cam follower", "Clamping face",
    "Nut contact face", "Adjusting nut", "Skewer in tension", "Eccentric cam",
    "Lever grip", "Fork dropout", "Fork dropout.001",
)


def add_thread():
    # Schematic thread geometry shares the nut's lead, and is only exposed in the nut close-up.
    finish = surface("Thread crest", (.48, .55, .62), .7, .29)
    thread = bpy.data.curves.new("Single-start helix", "CURVE")
    thread.dimensions = "3D"
    thread.resolution_u = 1
    thread.bevel_depth = .021
    thread.bevel_resolution = 2
    path = thread.splines.new("POLY")
    path.points.add(319)
    for i, point in enumerate(path.points):
        phi = i*2*pi/40
        point.co = (3.82+.106*i/40, -.147*cos(phi), .147*sin(phi), 1)
    obj = bpy.data.objects.new("Skewer thread", thread)
    bpy.context.collection.objects.link(obj)


def grip_mark(axis):
    material = surface("Ivory paint mark", (.89, .78, .52), .12, .35)
    mark = original.box("Lever reference mark", (-.102, -.980, 2.690), (.34, .032, .074), material, .013)
    mark.parent = axis


def glove():
    bpy.ops.object.empty_add()
    wrist = bpy.context.object
    wrist.name = "Mechanic glove"
    fabric = surface("Graphite work glove", (.085, .098, .124), .08, .67)
    cuff = surface("Glove cuff", (.032, .052, .073), .04, .78)

    def padded(name, location, size, material, turn=0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1, location=location)
        obj = bpy.context.object
        obj.name, obj.scale = name, size
        obj.rotation_euler.z = turn
        obj.data.materials.append(material)
        obj.data.polygons.foreach_set("use_smooth", [True]*len(obj.data.polygons))
        obj.parent = wrist

    padded("Gloved wrist", (-1.13, -.19, .26), (1.08, .30, .26), cuff, -.18)
    padded("Gloved palm", (-.60, -.15, .16), (.62, .34, .39), fabric, -.10)
    for i in range(4):
        z = .41-i*.155
        padded("Bent glove finger", (-.136, -.23, z), (.36-i*.027, .154, .107), fabric, .24)
    padded("Thumb pad", (.03, .18, -.29), (.32, .17, .129), fabric, -.42)
    return wrist


def wheel_motion(scene):
    bpy.ops.object.empty_add()
    spin = bpy.context.object
    for obj in scene.objects:
        if obj.name == "Tire" or obj.name == "Rim" or obj.name.startswith(("Spoke", "Hub flange")):
            obj.parent = spin
    # The original continuous rim gets a valve so even an untextured spin reads at the opening.
    material = bpy.data.materials.get("Brushed steel")
    valve = original.cylinder("Rim valve", (0, -.03, 8.42), .075, .26, "z", material)
    valve.parent = spin
    return spin


def camera_pose(scene, shot, p):
    start, end = CAMERA[shot][0], CAMERA[shot][-1]
    x, z, shoulder, tilt, width = [a+(b-a)*p for a, b in zip(start, end)]
    target = Vector((x, -.15, z))
    camera = scene.camera
    camera.location = target + Vector((shoulder, -1., tilt))*27
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = width


def apply(parts, theta, gap):
    housing, draw, nut, stack, left, right = motion.state(theta, gap)
    axis, shell, follower, shoulder, far, cap, rod, _, _, _, dropout = parts
    axis.location.x = -5.43-draw
    axis.rotation_euler.y = theta
    shell.location.x = -5.22+housing
    follower.location.x = housing
    shoulder.location.x = housing-left
    far.location.x = right-nut-stack
    cap.location.x = 4.15+right-nut-stack
    dropout.location.x = -stack
    rod.location.x = (axis.location.x+cap.location.x)/2
    rod.scale.z = cap.location.x-axis.location.x


def bay(scene, objects, x, scale):
    bpy.ops.object.empty_add()
    mount = bpy.context.object
    mount.location.x = x
    mount.scale = (scale,)*3
    clones = {}
    for obj in objects:
        twin = obj.copy()
        bpy.context.collection.objects.link(twin)
        twin.parent = clones[obj.parent.name] if obj.parent else mount
        clones[obj.name] = twin
    return clones


def make_shot(shot):
    cutaway = shot not in ("wheel", "release")
    scene, _ = original.build(int(cutaway), {})
    parts = [scene.objects[key] for key in PARTS]
    grip_mark(parts[0])
    parts[1].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .29
    area(scene, "Narrow reflection on steel", (-7.8, -4.2, 3.8), (-3.2, 0, -.2),
         440, (.75, 5.5), (.69, .88, 1.))
    area(scene, "Edge of nut", (6.3, -4.7, 3.6), (3.85, 0, 0),
         520, (2.0, 3.3), (1., .80, .63))
    spin = wheel_motion(scene) if not cutaway else None
    configs = [parts]
    if shot == "thread":
        add_thread()
        # A sectioned adjustment nut exposes the threaded rod through its near half.
        parts[5].hide_render = True
        cap = original.ring("Nut body section", 4.13, .57, .57, .165,
                            parts[5].data.materials[0], half=True)
        for vertex in cap.data.vertices:
            vertex.co.x -= 4.13
        parts[4].hide_render = True
    if shot in ("through-axle", "exploded"):
        for obj in scene.objects:
            if obj.name.startswith(("Spoke", "Hub flange")):
                obj.hide_render = True
    if shot == "compare":
        model = [obj for obj in scene.objects if obj.type in {"MESH", "EMPTY"} and
                 not obj.name.startswith(("Spoke", "Fork blade", "Stage", "Rim", "Tire"))]
        model.sort(key=lambda obj: obj.parent is not None)
        configs = []
        for x in (-4.11, 0., 4.11):
            clones = bay(scene, model, x, .342)
            configs.append([clones[key] for key in PARTS])
        for obj in scene.objects:
            if obj.type == "MESH" and (obj in model or obj.name.startswith(("Fork blade", "Spoke", "Rim", "Tire"))):
                obj.hide_render = True
    if not cutaway:
        glove()
    if shot in ("first-reverse", "peak", "stop", "return-over", "bias", "uphill"):
        alloy = surface("Stop block", (.23, .29, .32), .68, .32)
        original.box("Lever stop", (-6.16, -.59, -.86), (.40, .78, .26), alloy, .045)
    return scene, configs, spin


def gap_setting(shot):
    return motion.GAPS[0] if shot in ("eccentric", "arc", "short-travel") else motion.GAP


def pose(shot, t, scene, configs, spin):
    theta = motion.angle(shot, t)
    turn = 0.
    p = 0.
    if shot in ("wheel", "through-axle", "eccentric", "stored-load", "thread", "release", "exploded", "bias"):
        # A camera move has its own pace. Long explanations can cut to another angle.
        windows = {"wheel": (.0, 1.8), "through-axle": (1.8, 4.45),
                   "eccentric": (.0, 1.4), "stored-load": (.35, 2.45),
                   "thread": (.0, 1.04), "release": (1.35, 2.9),
                   "exploded": (.24, 1.24), "bias": (.15, 1.95)}
        p = motion.ease(t, *windows[shot])
    if spin:
        spin.rotation_euler.x = .66*motion.ease(t, 0., 1.8) if shot == "wheel" else 0.
        turn = spin.rotation_euler.x
    angles = (theta, theta, min(theta, motion.STALL)) if shot == "compare" else (theta,)
    gaps = motion.GAPS if shot == "compare" else (gap_setting(shot),)
    if shot == "thread":
        adjust = motion.ease(t, 1.04, 1.93)
        gaps = (motion.GAP + 1.24*(1-adjust),)
    for parts, value, gap in zip(configs, angles, gaps, strict=True):
        apply(parts, value, gap)
    if spin:
        wrist = scene.objects["Mechanic glove"]
        reach = motion.ease(t, .0, .42)*(1-motion.ease(t, 1.50, 2.05))
        if shot == "release":
            reach = 1-motion.ease(t, 1.43, 2.10)
        axis = configs[0][0]
        wrist.location = axis.location + Vector((2.69*sin(theta)-.10*cos(theta)-1.45*(1-reach),
                                                  -.89-2.0*(1-reach), 2.69*cos(theta)+.10*sin(theta)))
        wrist.rotation_euler.y = .45*theta
        for child in wrist.children:
            child.hide_render = reach < .02
    separated = 0.
    if shot == "exploded":
        separated = (motion.ease(t, .6, 1.4) - motion.ease(t, 3.35, 4.15))*.85
        axis, shell, follower, shoulder, far, cap, rod, *_ = configs[0]
        for obj in (axis, shell, follower, shoulder):
            obj.location.x -= separated
        for obj in (far, cap):
            obj.location.x += separated
        rod.scale.z += 2*separated
    if shot == "thread":
        configs[0][6].scale.z += .86
        configs[0][6].location.x += .43
        scene.objects["Nut body section"].location.x = configs[0][5].location.x
    camera_pose(scene, shot, p)
    bpy.context.view_layer.update()
    return tuple(round(v, 6) for v in (*angles, *gaps, turn, p, separated, reach if spin else 0.))


def markers(scene, configs, shot, t):
    def screen(point):
        uv = world_to_camera_view(scene, scene.camera, Vector(point))
        return [uv.x, 1-uv.y]

    readings = []
    for i, parts in enumerate(configs):
        axis, _, follower, shoulder, far, _, _, cam, _, left, right = parts
        transform = axis.parent.matrix_world if axis.parent else Matrix.Identity(4)

        def mount(x, y, z):
            return screen(transform @ Vector((x, y, z)))

        theta = axis.rotation_euler.y
        gap = motion.GAPS[i] if shot == "compare" else gap_setting(shot)
        if shot == "thread":
            gap += 1.24*(1-motion.ease(t, 1.04, 1.93))
        housing, draw, nut, stack, left_clear, right_clear = motion.state(theta, gap)
        pivot = axis.location.x
        readings.append({
            "pivot": mount(pivot, -1.05, 0),
            "cam": screen(cam.matrix_world.translation + Vector((0, -.51, 0))),
            "tip": screen(axis.matrix_world @ Vector((-.102, -1.06, 2.69))),
            "arc": [mount(-5.43-.102*cos(a)+2.69*sin(a), -1.06, .102*sin(a)+2.69*cos(a))
                    for a in (.45+(theta-.45)*j/20 for j in range(21))] if shot == "arc" else [],
            "face_a": mount(-5.03+motion.travel(.45), -.90, .62),
            "face_b": mount(-5.03+housing, -.90, .62),
            "left": [mount(-3.8-left_clear+housing, -.69, -.2), mount(-3.8, -.69, -.2)],
            "right": [mount(3.8+right_clear-nut-stack, -.69, -.2), mount(3.8-stack, -.69, -.2)],
            "nut": mount(4.15+right_clear-nut-stack, -.54, .38),
            "rod": mount(0., -.24, 0),
            "axle": mount(1.3, -.42, .24),
            "clamp": motion.load(theta, gap),
            "housing": housing,
            "theta": theta,
        })
    return readings


def inspect(scene, configs, shot, count):
    def measure(graph):
        def extent(obj, fn):
            evaluated = obj.evaluated_get(graph)
            return fn((evaluated.matrix_world @ vertex.co).x for vertex in evaluated.data.vertices)

        axis, _, follower, shoulder, far, cap, _, cam, _, left, right = configs[0]
        return {
            "left_gap": extent(left, min)-extent(shoulder, max),
            "right_gap": extent(far, min)-extent(right, max),
            "cam_gap": extent(follower, min)-extent(cam, max),
            "review.angle": axis.rotation_euler.y,
            "review.extension": -5.43 - axis.location.x + cap.location.x - 4.15
                         - motion.E*motion.GAP*(1-motion.LEFT_SHARE),
        }

    def validate(graph):
        values = measure(graph)
        if shot not in ("compare", "exploded") and (min(values[key] for key in ("left_gap", "right_gap")) < -.002
                                  or abs(values["cam_gap"]) > .003):
            raise ValueError(f"{shot} contact geometry: {values}")

    return measure, validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    shot = motion.SHOTS[args.shot]
    scene, configs, spin = make_shot(shot)
    render_settings(scene, "BLENDER_EEVEE", *((640, 360, 8) if args.preview else (1920, 1080, 24)))
    seek = lambda seconds: pose(shot, seconds, scene, configs, spin)
    if "check_mechanics" in globals():
        measure, validate = inspect(scene, configs, shot, count)
        if check_mechanics(scene, seek, count, measure, model=validate):
            return

    started = monotonic()
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    raw = args.directory / "raw"
    raw.mkdir(exist_ok=True)
    step = 2 if shot in ("wheel", "first-reverse", "arc", "compare", "peak", "stop", "return-over", "release") else 3
    frames = [args.sample_frame] if args.sample_frame is not None else range(0, count, step if args.preview else 1)
    states, graphics = {}, {}
    for frame in frames:
        t = frame/30
        state = seek(t)
        name = f"{frame:05d}.jpg"
        if state not in states:
            picture = raw / name
            if not picture.is_file():
                scene.render.filepath = str(picture)
                bpy.ops.render.render(write_still=True)
            states[state] = picture
        graphics[name] = [str(states[state]), t, markers(scene, configs, shot, t)]
    manifest = args.directory / "graphics.json"
    manifest.write_text(json.dumps(graphics))
    subprocess.run([str(ROOT / ".venv/bin/python"), str(HERE / "graphics.py"),
                    shot, str(manifest), str(folder)], check=True)
    print(f"QR_RENDER {shot} {len(states)} unique poses for {len(graphics)} samples {monotonic()-started:.2f}s")


if __name__ == "__main__":
    main()
