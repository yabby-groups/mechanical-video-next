"""Original rail wheelset animation. Dimensions are scaled for teaching."""
import argparse
import json
from math import atan, cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from cinematic import area, render_settings, studio_world, surface

TRACK_RADIUS = 8.0
HALF_GAUGE = 1.08
WHEEL_RADIUS = .60
TAPER = .37
SHIFT = WHEEL_RADIUS * HALF_GAUGE / (TRACK_RADIUS * TAPER)
VIEWS = {
    "train": ((8.2, -9.1, 6.5), (.6, .5, 1.05), 9.2),
    "flat": ((4.1, -4.8, 15.3), (.1, .65, .20), 8.3),
    "profile": ((5.6, -7.0, 3.0), (0, -.50, .46), 4.8),
    "shift": ((9.0, -2.35, 2.2), (0, 0, .6), 5.3),
    "distance": ((.1, -4.5, 8.2), (.15, 0, .35), 8.3),
    "tight": ((6, -6.9, 9.2), (.1, .7, .2), 8.0),
    "return": ((6.7, -9.8, 5.5), (.48, .4, .75), 8.6),
}


def clamp(value):
    return min(1.0, max(0.0, value))


def ease(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def mesh(name, vertices, faces, material, parent=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    data.materials.append(material)
    for face in data.polygons:
        face.use_smooth = smooth
    return obj


def block(name, position, dimensions, material, parent=None, bevel=.035):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location, obj.dimensions = name, parent, position, dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        edge = obj.modifiers.new("Rounded edges", "BEVEL")
        edge.width, edge.segments = bevel, 3
        obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj


def ring(name, profile, material, parent):
    segments = 72
    vertices = [(radius * sin(tau * step / segments), y, radius * cos(tau * step / segments))
                for y, radius in profile for step in range(segments)]
    faces = [(idx * segments + step, idx * segments + (step + 1) % segments,
              following * segments + (step + 1) % segments, following * segments + step)
             for idx in range(len(profile)) for following in [(idx + 1) % len(profile)]
             for step in range(segments)]
    obj = mesh(name, vertices, faces, material, parent, smooth=True)
    edge = obj.modifiers.new("Machined edges", "BEVEL")
    edge.width, edge.segments = .008, 2
    return obj


def rail_point(theta, offset, z, radius):
    return ((radius - offset) * sin(theta), radius - (radius - offset) * cos(theta), z)


def strip(name, ends, offset, width, top, depth, radius, material):
    a, b = ends
    count = 64
    corners = ((offset-width/2, top), (offset+width/2, top),
               (offset+width/2, top-depth), (offset-width/2, top-depth))
    vertices = [rail_point(a + (b-a)*i/count, side, z, radius)
                for i in range(count + 1) for side, z in corners]
    faces = [(i*4+j, i*4+(j+1)%4, (i+1)*4+(j+1)%4, (i+1)*4+j)
             for i in range(count) for j in range(4)]
    return mesh(name, vertices, faces, material)


def track(kind, radius, mat):
    ends = (-.6,.63) if kind != "tight" else (-1.05,1.05)
    for side in (-1, 1):
        offset = side * HALF_GAUGE
        for width, height, depth in ((.17, 0, .08), (.065, -.08, .13), (.25, -.21, .055)):
            strip("Steel rail", ends, offset, width, height, depth, radius, mat["rail"])
        if kind in {"flat", "distance", "tight"}:
            strip("Measured path", (-.39,.44), offset, .071, .005, .01, radius, mat[side])
    spacing = .49 / radius
    for step in range(round(ends[0]/spacing), round(ends[1]/spacing) + 1):
        theta = step * spacing
        tie = block("Concrete sleeper", rail_point(theta, 0, -.335, radius),
                    (.22, 2.88, .15), mat["tie"], bevel=.025)
        tie.rotation_euler.z = theta
        for side in (-1, 1):
            chair = block("Rail seat", rail_point(theta, side*HALF_GAUGE, -.268, radius),
                          (.24, .34, .046), mat["black"], bevel=.012)
            chair.rotation_euler.z = theta


def wheelset(name, taper, mat):
    mount = empty(name)
    axle = empty("Common rotation " + name, mount)
    ring("Single steel axle", ((-1.55, .045), (-1.55, .115), (1.55, .115), (1.55, .045)),
         mat["steel"], axle)
    for side in (-1, 1):
        # The inboard flange is adjacent to the largest tread radius.
        shape = [(-.27, .12), (-.27, WHEEL_RADIUS - .27*taper),
                 (.28, WHEEL_RADIUS + .28*taper), (.31, .746), (.39, .746),
                 (.42, .57), (.36, .30), (.18, .26), (.08, .12)]
        ring("Outer wheel" if side == -1 else "Inner wheel",
             [(side*(HALF_GAUGE - u), r) for u, r in shape], mat["steel"], axle)
        ring("Hub", [(side*(HALF_GAUGE - y), r) for y,r in
                    [(-.29,.12),(-.29,.24),(-.11,.24),(-.11,.12)]], mat["black"], axle)
        for mark in range(1 if name == "Hero" else 3):
            angle = mark*tau/3
            tick = block("Painted rotation reference", (.43 * sin(angle),
                         side*(HALF_GAUGE + .273), .43 * cos(angle)),
                         (.10,.014,.20), mat[side], axle, bevel=.010)
            tick.rotation_euler.y = angle
    return mount, axle


def car_body(mat):
    body = empty("Railcar body")
    block("Dark underframe", (0,0,1.19), (3.92,2.13,.35), mat["black"], body)
    block("Silver side", (0,0,1.92), (4.38,2.31,1.22), mat["body"], body, .16)
    block("Roof", (-.06,0,2.63), (4.17,2.18,.26), mat["body"], body, .10)
    for side in (-1,1):
        block("Body stripe", (0,side*1.158,1.63), (4.14,.018,.11), mat["orange"], body, .004)
        for x in (-1.48,-.63,.25,1.28):
            block("Passenger window", (x,side*1.161,2.14), (.58,.03,.43), mat["glass"], body, .059)
        for x in (-1.44,1.31):
            block("Bogie side frame", (x,side*1.39,.79), (.48,.16,.31), mat["black"], body)
    block("Cab windscreen", (2.196,0,2.18), (.031,1.49,.45), mat["glass"], body, .04)
    for side in (-1,1):
        block("Headlamp", (2.205,side*.64,1.69), (.04,.18,.095), mat["lamp"], body, .035)
    return body


def set_wheel_pose(mount, axle, theta, shift, radius, taper, rotation):
    mount.location = rail_point(theta, -shift, WHEEL_RADIUS, radius)
    mount.rotation_euler = (-atan(taper*shift/HALF_GAUGE), 0, theta)
    axle.rotation_euler.y = rotation


def build(spec):
    kind = spec["id"]
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene["observation"] = kind
    render_settings(scene,"BLENDER_EEVEE",1920,1080,8)
    studio_world(scene,(.16,.22,.30),.54)
    palette = {
        "steel": ((.39,.45,.50),.76,.28), "rail": ((.33,.40,.43),.66,.27),
        "tie": ((.31,.31,.28),.01,.76), "ballast": ((.13,.18,.20),.04,.86),
        "black": ((.035,.052,.065),.18,.45), "body": ((.63,.74,.77),.55,.30),
        "orange": ((.83,.19,.041),.15,.36), "glass": ((.020,.095,.13),.38,.22),
        "lamp": ((1.0,.83,.49),.12,.24), -1: ((1.0,.23,.032),.18,.31),
        1: ((.008,.37,.79),.04,.47),
    }
    mat = {key: surface(str(key), *values) for key, values in palette.items()}
    floor = block("Backdrop", (0,0,-.58), (200,200,.31), mat["ballast"], bevel=0)
    radius = 3.7 if kind == "tight" else TRACK_RADIUS
    taper = 0.0 if kind == "flat" else TAPER
    if kind not in {"profile","distance"}:
        track(kind, radius, mat)
    elif kind == "distance":
        floor.location.z -= .20

    hero, spin = wheelset("Hero", taper, mat)
    body = car_body(mat) if kind == "train" else None
    extra = wheelset("Leading axle", taper, mat) if body else None
    if kind == "profile":
        block("Section platform", (0,-1.09,-.14), (2.6,1.24,.20), mat["black"])
        for side, u in ((-1,.17),(1,-.17)):
            ring("Rolling circle", [(-HALF_GAUGE+u-.014, .12),
                 (-HALF_GAUGE+u-.014,WHEEL_RADIUS+u*TAPER+.008),
                 (-HALF_GAUGE+u+.014,WHEEL_RADIUS+u*TAPER+.008),
                 (-HALF_GAUGE+u+.014,.12)], mat[side], spin)
    markers, guides, rulers = {}, {}, {}
    for side in (-1,1):
        if kind in {"shift","return","tight"}:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.083)
            marker = bpy.context.object
            marker.name = "Contact pointer " + str(side)
            marker.data.materials.append(mat[side])
            markers[side] = marker
            guides[side] = block("Rail contact guide", (0,0,0), (.81,.063,.026),
                                 mat[side], bevel=.010)
        if kind == "distance":
            y = -1.50 if side == -1 else 1.46
            rulers[side] = block("Unrolled contact path", (0,y,.021), (1,.235,.075),mat[side],bevel=.012)
            for i in range(11):
                block("Length reference", (-3+i*.53,y+.23,.015), (.025,.16,.04),mat["tie"],bevel=0)
    area(scene, "Long key", (2,-4,8), (0,0,0), 1400, (6,5), (1,.92,.82))
    area(scene, "Cool rim", (-4,6,5), (0,0,0), 1550, (5,4), (.68,.84,1))
    area(scene, "Rail fill", (-5,-4,3), (0,0,.4), 530, (4,3), (.80,.88,1))
    data = bpy.data.cameras.new("Camera")
    data.type = "ORTHO"
    camera = bpy.data.objects.new("Camera",data)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    point, target, scale = VIEWS[kind]

    def pose(seconds):
        progress = ease((seconds-.35)/spec["action_seconds"])
        shift = SHIFT
        theta = -.27 + .56*progress
        if kind == "profile":
            theta, shift = 0,0
        if kind == "shift":
            theta, shift = 0, SHIFT*progress
        if kind == "flat":
            shift = 0
        if kind == "tight":
            shift = min(SHIFT*TRACK_RADIUS/radius,.245)
        turn = (theta+.27)*radius/WHEEL_RADIUS
        if kind == "profile":
            turn = .75*progress
        if kind == "distance":
            theta, turn = 0, 5.9*progress
        set_wheel_pose(hero,spin,theta,shift,radius,taper,turn)
        if body:
            body.location = rail_point(theta+.15, -.06, 0, radius)
            body.rotation_euler.z = theta+.15
            set_wheel_pose(*extra,theta+.30,shift,radius,taper,turn)
        for side, marker in markers.items():
            marker.location = rail_point(theta, side*HALF_GAUGE, .035, radius)
            guides[side].location = rail_point(theta+.069, side*HALF_GAUGE, .018, radius)
            guides[side].rotation_euler.z = theta+.069
        for side, ruler in rulers.items():
            rolled = max(.012, turn*(WHEEL_RADIUS - side*TAPER*shift))
            ruler.scale.x = rolled
            ruler.location.x = -3 + rolled/2
        camera.location = Vector(point)+Vector((.34,.18,.26))*progress
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        data.ortho_scale = scale
    return scene, pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    spec = json.loads((HERE/"visual-clock.json").read_text())[str(args.shot)]
    scene, pose = build(spec)
    pose(0.)
    bpy.context.view_layer.update()
    if "check_mechanics" in globals():
        mount = scene.objects["Hero"]
        axle = scene.objects["Common rotation Hero"]

        def sample(graph):
            evaluated = mount.evaluated_get(graph)
            return dict(x=evaluated.location.x, y=evaluated.location.y,
                        turn=axle.evaluated_get(graph).rotation_euler.y)

        if check_mechanics(scene, pose, count, sample, model=lambda _: None):
            return
    scene.render.resolution_percentage = 42 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 8
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    rendered = {}
    hold = round((.35+spec["action_seconds"])*30)
    for frame in range(0,count,4 if args.preview else 1):
        out = folder/f"{frame:05d}.jpg"
        source = min(max(frame,10),hold)
        if not out.exists():
            if source in rendered:
                out.hardlink_to(rendered[source])
            else:
                pose(source/30)
                scene.render.filepath = str(out)
                bpy.ops.render.render(write_still=True)
        rendered[source] = out


if __name__ == "__main__":
    main()
