"""Original 3D study of the enclosed-cam front-wheel quick release."""

import argparse
import json
from math import asin, cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from cinematic import area, render_settings, studio_world, surface


def polish(obj, material, radius):
    obj.data.materials.append(material)
    if radius:
        bevel = obj.modifiers.new("Machined edge", "BEVEL")
        bevel.width, bevel.segments = radius, 3
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def box(name, loc, size, material, radius=.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name, obj.dimensions = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return polish(obj, material, radius)


def cylinder(name, loc, radius, length, axis, material, vertices=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
                                       depth=length, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = {"x": (0, pi/2, 0), "y": (pi/2, 0, 0), "z": (0, 0, 0)}[axis]
    return polish(obj, material, min(.04, radius*.12, length*.12))


def ring(name, x, length, outer, inner, material, half=False, dropout=False):
    # A true hollow sleeve, with a planar section lip in the cutaway.
    steps = 48 if half else 96
    open_profile = half or dropout
    points = steps + 1 if open_profile else steps
    angle = pi if half else 2*pi
    verts = []
    for xp, radius in ((x-length/2, outer), (x+length/2, outer),
                       (x+length/2, inner), (x-length/2, inner)):
        limit = pi - asin(inner / radius)
        for i in range(points):
            theta = limit*(2*i/steps - 1) if dropout else angle*i/steps
            verts.append((xp, radius*sin(theta), radius*cos(theta)))
    faces = [(k*points+i, k*points+(i+1)%points,
              ((k+1)%4)*points+(i+1)%points, ((k+1)%4)*points+i)
             for k in range(4) for i in range(steps)]
    if open_profile:
        faces += [(0, points, 2*points, 3*points),
                  tuple(k*points+steps for k in reversed(range(4)))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", [True]*len(faces))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return polish(obj, material, .024)


def beam(name, a, b, width, depth, material):
    av, bv = Vector(a), Vector(b)
    obj = box(name, (av+bv)/2, (width, depth, (bv-av).length), material, .095)
    obj.rotation_euler = (bv-av).to_track_quat("Z", "Y").to_euler()
    return obj


def ramp(t, start, end):
    p = max(0., min(1., (t-start)/(end-start)))
    return p*p*(3-2*p)


def build(shot, cues):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    half = shot == 1
    steel = surface("Brushed steel", (.43, .49, .56), .85, .30)
    gold = surface("Cam · warm highlighting", (.58, .27, .073), .68, .31)
    teal = surface("Painted fork", (.025, .22, .225), .43, .32)
    shell = surface("Graphite alloy", (.087, .103, .124), .72, .34)
    dark = surface("Rubber", (.027, .033, .043), .04, .50)
    face = surface("Fresh section", (.22, .35, .39), .59, .34)
    floor = surface("Workbench", (.041, .063, .083), .27, .45)

    for sign in (-1, 1):
        outer_x = 3.8*sign
        ring("Fork dropout", sign*3.57, .46, .69, .36, teal, dropout=True)
        beam("Fork blade", (outer_x-sign*.23, .04, .44),
             (sign*2.6, .35, 10.2), .63, .82, teal)
        ring("Axle end", sign*3.15, .84, .35, .20, steel, half)
        ring("Hub flange", sign*2.16, .19, .86, .25, shell)
        for i in range(12):
            theta = 2*pi*i/12
            phi = theta + (-1)**i*.16
            a = (sign*2.16, .72*sin(theta), .72*cos(theta))
            b = (sign*.13, 8.62*sin(phi), 8.62*cos(phi))
            # Thin tubes avoid oversize spokes in the macro view.
            av, bv = Vector(a), Vector(b)
            spoke = cylinder("Spoke", (av+bv)/2, .022, (bv-av).length, "z", steel, 8)
            spoke.rotation_euler = (bv-av).to_track_quat("Z", "Y").to_euler()
    ring("Rim", 0, .47, 8.83, 8.51, steel)
    ring("Tire", 0, .68, 9.26, 8.79, dark)
    ring("Hub barrel", 0, 4.21, .48, .20, shell, half)
    box("Stage", (0, 0, -9.34), (200, 200, .13), floor, 0)

    rod_start = -5.43
    left = box("Cam housing", (-5.22, .69 if half else 0, 0),
               (1.88, .24 if half else 1.54, 1.50), shell, .16)
    shoulder = ring("Clamping face", -4.025, .45, .64, .21, face, half)
    # The left edge of the follower is flush with the cam's open support plane.
    follower = ring("Cam follower", -4.805, .45, .65, .15, face)
    if not half:
        follower.hide_render = True
    lever = beam("Quick-release lever", (0, -.77, 0), (0, -.81, 2.39), .37, .24, shell)
    grip = beam("Lever grip", (0, -.81, 1.62), (-.10, -.83, 2.88), .52, .28, steel)
    pivot = cylinder("Skewer pivot pin", (0, 0, 0), .166, 1.98, "y", steel)
    cam = cylinder("Eccentric cam", (-.23, -.25, 0), .63, .69, "y", gold, 96)
    rod = cylinder("Skewer in tension", (0, 0, 0), .131, 1, "x", steel)
    nut = cylinder("Adjusting nut", (4.15, 0, 0), .57, .59, "x", shell, 12)
    nut_face = ring("Nut contact face", 3.8935, .075, .58, .13, steel)
    if not half:
        cam.hide_render = True
    bpy.ops.object.empty_add(type="PLAIN_AXES")
    axis = bpy.context.object
    axis.name = "Lever and eccentric axis"
    for obj in (lever, grip, pivot, cam):
        obj.parent = axis

    studio_world(scene, (.20, .31, .43), .42)
    area(scene, "Large softbox", (-5, -8, 9), (0, 0, 0), 1800, (8, 6), (1., .81, .64))
    area(scene, "Cool overhead strip", (3, 4, 8), (0, 0, 0), 2200, (7, 4), (.56, .79, 1.))
    area(scene, "Front fill", (6, -9, 1), (0, 0, 0), 680, (7, 5), (.76, .88, 1.))
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    scene.camera = camera

    def pose(frame):
        if half:
            closing = cues["close"]
            close = ramp(frame, *closing)
            if "clamp" in cues:
                close = .645*close + .09*ramp(frame, *cues["pull"])
                close += .265*ramp(frame, *cues["clamp"])
            close += ramp(frame, *cues["repeat"]) - ramp(frame, *cues["open"])
            wide = ramp(frame, *cues["wide"])
            near = ramp(frame, 0, cues.get("near_end", cues["close"][0]+60))
            target = Vector((-3.9 + 3.55*wide, 0, .12))
            direction = Vector((-.22+.17*wide, -1., .22-.10*wide))
            zoom = 6.1 - .8*near + 7.7*wide
        else:
            close = 1.
            if shot == 0:
                close += ramp(frame, *cues["intro_close"]) - ramp(frame, *cues["intro_open"])
            turn = ramp(frame, 0, 125 if shot == 0 else 105)
            target = Vector((-1.45-.55*turn, 0, 1.6-.6*turn))
            direction = Vector((-.69+.30*turn, -1, .25))
            zoom = 15.4-3.4*turn
        angle = close*(pi+.17)
        travel = .23*(1-cos(angle))
        shell_travel = min(.35, travel)
        rod_pull = travel-shell_travel
        nut_pull = min(.056, rod_pull)
        axis.location.x = rod_start-rod_pull
        axis.rotation_euler.y = angle
        left.location.x = -5.22 + shell_travel
        shoulder.location.x = shell_travel - .35
        follower.location.x = shell_travel
        nut.location.x = 4.15 - nut_pull
        nut_face.location.x = -nut_pull
        rod.location.x = (axis.location.x+nut.location.x)/2
        rod.scale.z = nut.location.x-axis.location.x
        camera.location = target + direction*19
        camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = zoom
        return round(close, 9), round(wide if half else turn, 9), round(near if half else 0, 9)

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    cues = json.loads((HERE/"cues.json").read_text())
    scene, pose = build(args.shot, cues)
    render_settings(scene, "BLENDER_EEVEE", *( (768, 432, 12) if args.preview else (1920, 1080, 16)))
    if "check_mechanics" in globals():
        if check_mechanics(scene, lambda seconds: pose(seconds*30), count, lambda graph: {},
                           model=lambda graph: None):
            return

    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    rendered = {}
    frames = [args.sample_frame] if args.sample_frame is not None else range(0, count, 3 if args.preview else 1)
    for frame in frames:
        path = folder / f"{frame:05d}.jpg"
        state = pose(frame)
        if not path.exists():
            if state in rendered:
                path.hardlink_to(rendered[state])
            else:
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        rendered[state] = path


if __name__ == "__main__":
    main()
