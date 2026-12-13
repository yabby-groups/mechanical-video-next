"""Original sectional visualization of a variable-displacement axial piston pump."""
import argparse
import json
from math import atan2, cos, pi, sin, tan, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, render_bevel, render_settings, studio_world, surface

RADIUS = 1.23
PISTONS = 9
BED = -1.06
PLATE_DEPTH = .20
SHOE_DEPTH = .12
BALL_RADIUS = .105
CHAMBER_END = 1.81
PISTON_LENGTH = 1.24
AXLE_SPEED = tau / 4.2
SMALL_ANGLE = .14
LARGE_ANGLE = .33
PISTON_RADIUS = .148
VALVE_Z = 1.90


def ease(value):
    value = max(0.0, min(1.0, value))
    return value ** 2 * (3 - 2 * value)


def empty(name, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    return obj


def solid(name, kind, location, size, material, bevel=0):
    if kind == "box":
        bpy.ops.mesh.primitive_cube_add(size=2)
    elif kind == "disk":
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=2)
    elif kind == "ball":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12)
    obj = bpy.context.object
    obj.name = name
    obj.location, obj.scale = location, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if kind != "box":
        for face in obj.data.polygons:
            face.use_smooth = len(face.vertices) < 8
    if bevel:
        render_bevel(obj, bevel, segments=2)
    return obj


def set_rod(obj, a, b, radius, base_thickness=1):
    start, stop = Vector(a), Vector(b)
    axis = stop - start
    obj.location = (start + stop) / 2
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    obj.scale = (radius, radius, axis.length / (2 * base_thickness))


def rod(name, a, b, radius, material):
    obj = solid(name, "disk", (0, 0, 0), (1, 1, 1), material)
    set_rod(obj, a, b, radius)
    return obj


def arc(name, r0, r1, start, stop, low, high, material, end_round=False, offset=(0, 0, 0)):
    steps = max(8, round(42 * abs(stop - start) / pi))
    ox, oy, oz = offset
    points = []
    for index in range(steps + 1):
        angle = start + (stop - start) * index / steps
        points.extend([(ox + r * cos(angle), oy + r * sin(angle)) for r in (r0, r1)])
    if end_round:
        width = (r1 - r0) / 2
        center = (r1 + r0) / 2
        for index in range(steps + 1):
            taper = min(1, (min(index, steps - index) + .4) / 1.5)
            angle = start + (stop - start) * index / steps
            points[index * 2:index * 2 + 2] = [
                (ox + r * cos(angle), oy + r * sin(angle))
                for r in (center - width * taper, center + width * taper)
            ]
    count = len(points)
    vertices = [(x, y, oz + z) for z in (low, high) for x, y in points]
    faces = [(0, 1, count + 1, count), (count - 2, 2 * count - 2, 2 * count - 1, count - 1)]
    for index in range(0, count - 2, 2):
        a, b, c, d = range(index, index + 4)
        faces.extend([(a, c, d, b), (a + count, b + count, d + count, c + count),
                      (a, a + count, c + count, c), (b, d, d + count, b + count)])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def attach(obj, parent):
    obj.parent = parent
    return obj


def materials():
    return {
        "steel": surface("Machined silver", (.49, .57, .62), .76, .29),
        "dark": surface("Phosphate steel", (.12, .18, .23), .72, .34),
        "gold": surface("Shoe bearing bronze", (.56, .32, .115), .63, .29),
        "teal": surface("Anodized swashplate", (.052, .37, .39), .65, .30),
        "steelblue": surface("Steel drum cross section", (.26, .35, .39), .67, .32),
        "blue": surface("Intake oil", (.015, .30, .73), .06, .59),
        "amber": surface("Delivery oil", (.96, .16, .017), .06, .58),
        "neutral": surface("Oil in transition", (.36, .47, .52), .25, .32),
        "lime": surface("Selected piston witness", (.70, .86, .12), .32, .29),
        "yellow": surface("Industrial paint", (.88, .39, .045), .41, .34),
        "rubber": surface("Track pads", (.035, .043, .049), .15, .53),
        "glass": surface("Cab tinted glazing", (.031, .116, .15), .38, .19),
        "floor": surface("Petrol set", (.029, .063, .09), .14, .47),
        "white": surface("Machined scale", (.61, .74, .77), .33, .38),
    }


def build_pump(prefix, position, mats, view, primary=False):
    root = empty(prefix + " assembly", position)
    axle = attach(empty(prefix + " rotating cylinder block"), root)
    plate = attach(empty(prefix + " swashplate"), root)
    plate.location.z = BED
    attach(arc(prefix + " swashplate bearing face", .35, 1.75, 0, tau,
               -PLATE_DEPTH / 2, PLATE_DEPTH / 2, mats["teal"]), plate)
    for side in (-1, 1):
        attach(solid(prefix + " trunnion", "disk", (0, 1.72 * side, 0),
                     (.19, .19, .24), mats["dark"], .018), plate).rotation_euler.x = pi / 2
    attach(solid(prefix + " input shaft", "disk", (0, 0, .08),
                 (.23, .23, 1.95), mats["steel"], .02), axle)
    for z in (-1.71, 2.041):
        attach(solid(prefix + " shaft witness", "box", (.236, 0, z),
                     (.043, .062, .18 if z < 0 else .036), mats["lime"], .012), axle)
    port_inner, port_outer = RADIUS - .133, RADIUS + .133
    attach(arc(prefix + " stationary port face", .38, 1.69, 0, tau,
               VALVE_Z - .10, VALVE_Z - .054, mats["dark"]), root)
    for inside, outside in ((.38, port_inner), (port_outer, 1.69)):
        attach(arc(prefix + " machined port face", inside, outside, 0, tau,
                   VALVE_Z - .055, VALVE_Z, mats["steelblue"]), root)
    for boundary in (0, pi):
        attach(arc(prefix + " closing land", port_inner, port_outer,
                   boundary - .13, boundary + .13, VALVE_Z - .055, VALVE_Z, mats["steelblue"]), root)
    for name, start, stop, material in (("intake kidney", .13, pi - .13, "blue"),
                                        ("delivery kidney", pi + .13, tau - .13, "amber")):
        attach(arc(prefix + " " + name, port_inner, port_outer, start, stop,
                   VALVE_Z - .055, VALVE_Z - .050, mats[material], end_round=True), root)
    if view != "ports":
        for start, stop in ((.51, 1.27), (2.43, 3.26), (4.63, 5.35)):
            attach(arc(prefix + " cut cylinder block strap", 1.51, 1.69, start, stop,
                       1.53, 1.73, mats["steelblue"]), axle)
    attach(arc(prefix + " cut cylinder block inner face", .29, .97, 0, tau,
               .33, 1.77, mats["dark"]), axle)
    selected_rows = []
    markers = []
    for index in range(PISTONS):
        rotation = index * tau / PISTONS
        x, y = RADIUS * cos(rotation), RADIUS * sin(rotation)
        mark = index == 0
        trim = mats["lime"] if mark else mats["steel"]
        attach(arc(f"{prefix} bore {index}", .159, .218, rotation - .10, rotation + pi + .10,
                   .23, CHAMBER_END, mats["steelblue"], offset=(x, y, 0)), axle)
        attach(arc(f"{prefix} bore lip {index}", .159, .237, 0, tau,
                   CHAMBER_END - .086, CHAMBER_END, mats["steel"], offset=(x, y, 0)), axle)
        piston = attach(solid(f"{prefix} piston {index}", "disk", (x, y, 0),
                             (PISTON_RADIUS, PISTON_RADIUS, PISTON_LENGTH / 2), trim, .012), axle)
        ball = attach(solid(f"{prefix} piston ball {index}", "ball", (x, y, 0),
                           (BALL_RADIUS,) * 3, mats["steel"]), axle)
        shoe = attach(solid(f"{prefix} shoe {index}", "disk", (0, 0, 0),
                           (.235, .235, SHOE_DEPTH / 2), mats["gold"], .012), root)
        fluid = attach(solid(f"{prefix} chamber {index}", "disk", (x, y, 0),
                             (.136, .136, .5), mats["neutral"]), axle)
        fluid.data = fluid.data.copy()
        marker = attach(arc(f"{prefix} cylinder port {index}", .067, .109 if mark else .092,
                            0, tau, .027, .051, trim), axle)
        marker.location = (x, y, VALVE_Z)
        markers.append(marker)
        selected_rows.append((x, y, piston, ball, shoe, fluid))
        if view == "ports":
            piston.hide_render = ball.hide_render = shoe.hide_render = True
    if view == "ports":
        for obj in bpy.context.scene.objects:
            if obj.parent == plate or obj.parent == axle and "port " not in obj.name:
                obj.hide_render = True
        for marker in markers:
            marker.hide_render = False
    needle = None
    if primary and view in ("comparison", "stroke", "neutral"):
        for height in range(12):
            attach(solid(prefix + " travel scale tick", "box", (1.93 + .05 * (height % 4 == 0),
                         -.77, -1.23 + height * .12),
                         (.047 + .036 * (height % 4 == 0), .026, .01), mats["white"]), root)
        attach(solid(prefix + " travel scale", "box", (2.05, -.77, -.57),
                     (.018, .025, .66), mats["white"]), root)
        needle = attach(solid(prefix + " tracked stroke height", "ball", (2.05, -.811, 0),
                             (.059, .045, .049), mats["lime"]), root)

    def pose(angle, tilt):
        axle.rotation_euler.z = angle
        plate.rotation_euler.y = -tilt
        normal = Vector((-sin(tilt), 0, cos(tilt)))
        for index, (x, y, piston, ball, shoe, fluid) in enumerate(selected_rows):
            wx = x * cos(angle) - y * sin(angle)
            wy = x * sin(angle) + y * cos(angle)
            # The joint center lies on a plane parallel to the shoe contact face.
            bz = BED + wx * tan(tilt) + (PLATE_DEPTH / 2 + SHOE_DEPTH + BALL_RADIUS) / cos(tilt)
            upper = bz + PISTON_LENGTH
            ball.location.z = bz
            piston.location.z = bz + PISTON_LENGTH / 2
            shoe.location = Vector((wx, wy, bz)) - (SHOE_DEPTH / 2 + BALL_RADIUS) * normal
            shoe.rotation_euler.y = -tilt
            fluid.location.z = (CHAMBER_END + upper) / 2
            fluid.scale.z = CHAMBER_END - upper
            material = "neutral" if abs(wy) < .162 or tilt < .002 else ("blue" if wy > 0 else "amber")
            fluid.data.materials[0] = mats[material]
            markers[index].data.materials[0] = (mats["lime"] if index == 0 else mats[material])
        if needle:
            needle.location.z = selected_rows[0][3].location.z

    return pose


def excavator(mats):
    steel, rubber, yellow, glass = (mats[name] for name in ("steel", "rubber", "yellow", "glass"))
    for y in (-.72, .72):
        solid("Belt footprint", "box", (-1.15, y, -.17), (1.63, .35, .20), rubber, .17)
        for index in range(16):
            x = -2.55 + index * .186
            for z in (-.38, .035):
                solid("Individual tread", "box", (x, y, z), (.082, .363, .031), rubber, .018)
        for x in (-2.37, -1.76, -1.14, -.50, .04):
            wheel = solid("Track roller", "disk", (x, y - .015, -.17), (.183, .183, .32), steel, .020)
            wheel.rotation_euler.x = pi / 2
    solid("Slew ring", "disk", (-1.20, 0, .14), (.86, .86, .13), steel, .032)
    solid("Counterweight", "box", (-1.50, 0, .55), (1.43, .8, .31), yellow, .16)
    solid("Cab", "box", (-.91, -.43, 1.12), (.54, .43, .38), yellow, .09)
    solid("Cab side window", "box", (-.88, -.854, 1.17), (.405, .024, .25), glass, .05)
    solid("Cab front window", "box", (-.375, -.45, 1.18), (.028, .364, .25), glass, .044)
    for index in range(7):
        solid("Engine bay slot", "box", (-2.58 + index * .10, -.803, .61),
              (.026, .017, .12), glass, .007)
    boom_base = Vector((-.27, .06, .78))
    boom = solid("Box section boom", "box", (0, 0, 0), (.32, .22, 1), yellow, .10)
    upper = solid("Tapered second boom section", "box", (0, 0, 0), (.22, .18, 1), yellow, .08)
    stick = solid("Dipper arm", "box", (0, 0, 0), (.164, .17, 1), yellow, .055)
    hinges = [solid(label, "disk", (0, 0, 0), (.16, .16, .26), steel, .025)
              for label in ("Boom pivot", "Boom elbow", "Dipper hinge", "Bucket hinge")]
    for hinge in hinges:
        hinge.rotation_euler.x = pi / 2
    bucket = empty("Bucket at tip")
    attach(arc("Formed bucket sides", .19, .56, .1, 2.9, -.31, .31, steel), bucket)
    for y in (-.32, .32):
        attach(solid("Bucket cheek", "disk", (-.02, .17, y), (.43, .37, .037), yellow, .03), bucket)
    for y in (-.28, -.093, .093, .28):
        tooth = attach(solid("Replaceable tooth", "box", (.48, .12, y), (.23, .08, .045), steel, .025), bucket)
        tooth.rotation_euler.z = -.22
    mounts = ((-.65, -.29, .42), (-.65, .39, .42))
    cylinders = [(solid("Boom lift cylinder", "disk", (0, 0, 0), (1, 1, 1), steel),
                  solid("Chrome rod", "disk", (0, 0, 0), (1, 1, 1), steel))
                 for _ in mounts]

    def pose(boom_angle):
        elbow = boom_base + Vector((1.45 * cos(boom_angle), 0, 1.45 * sin(boom_angle)))
        head_angle = boom_angle - .53
        head = elbow + Vector((1.29 * cos(head_angle), 0, 1.29 * sin(head_angle)))
        stick_angle = boom_angle - 1.81
        tip = head + Vector((1.16 * cos(stick_angle), 0, 1.16 * sin(stick_angle)))
        for piece, a, b in [(boom, boom_base, elbow), (upper, elbow, head), (stick, head, tip)]:
            center = (a + b) / 2
            piece.location = center
            piece.scale.z = (b - a).length / 2 + .10
            piece.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
        for hinge, point in zip(hinges, (boom_base, elbow, head, tip), strict=True):
            hinge.location = point
        bucket.location = tip
        bucket.rotation_euler = (pi / 2, 0, -.30)
        for mount, (body, piston) in zip(mounts, cylinders, strict=True):
            end = boom_base.lerp(elbow, .80)
            end.y = mount[1]
            start = Vector(mount)
            collar = start + (end - start).normalized() * 1.02
            set_rod(body, start, collar, .119)
            set_rod(piston, collar, end, .061)

    return pose


def cylinder_rig(prefix, y, mats):
    shell = mats["steelblue"]
    angle = pi / 2
    for start, stop in ((.12, 2.57), (4.82, 6.15)):
        part = arc(prefix + " cut tube", .31, .36, start, stop, -1.42, 1.12, shell)
        part.location.y = y
        part.rotation_euler.y = angle
    for x in (-1.42, 1.12):
        obj = solid(prefix + " gland", "disk", (x, y, 0), (.37, .37, .078), shell, .024)
        obj.rotation_euler.y = angle
    fluid = solid(prefix + " cap volume", "disk", (-1.4, y, 0), (.277, .277, .5), mats["amber"])
    piston = solid(prefix + " piston head", "disk", (0, y, 0), (.308, .308, .074), mats["gold"], .018)
    shaft = solid(prefix + " chrome rod", "disk", (0, y, 0), (.115, .115, 1.18), mats["steel"], .012)
    for part in (fluid, piston, shaft):
        part.rotation_euler.y = angle
    witness = solid(prefix + " output marker", "disk", (0, y, 0), (.164, .164, .066), mats["lime"], .019)
    witness.rotation_euler.y = angle
    for index in range(10):
        solid(prefix + " fixed ruler", "box", (1.30 + index * .13, y - .46, -.26),
              (.012, .051 + .026 * (index % 3 == 0), .012), mats["white"])
    def pose(travel):
        head = -.45 + travel
        fluid.location.x = (-1.34 + head - .074) / 2
        fluid.scale.z = head - .074 + 1.34
        piston.location.x, shaft.location.x, witness.location.x = head, head + 1.20, head + 2.36
    return pose


def build(shot, count):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    render_settings(scene, "BLENDER_EEVEE", 1920, 1080, 10)
    studio_world(scene, (.24, .33, .48), .33)
    mats = materials()
    configurations = (
        ((0, 0, .92), (6.5, -11.6, 5.0), 8.3),
        ((.16, 0, .12), (0, -11.8, 3.45), 10.55),
        ((0, 0, .02), (2.6, -9.7, 3.1), 7.55),
        ((0, 0, VALVE_Z), (1.8, -2.0, 10.7), 7.25),
        ((.23, 0, .04), (1.45, -10.6, 2.77), 7.58),
        ((.23, 0, .04), (1.45, -10.6, 2.77), 7.58),
        ((.38, 0, .03), (2.4, -6.4, 9.0), 6.6),
        ((0, 0, .95), (5.9, -10.9, 4.9), 8.55),
    )
    target, at, scale = configurations[shot]
    floor_z = -.45 if shot in (0, 7) else (-.59 if shot == 6 else -2.05)
    solid("Matte studio floor", "box", (0, 0, floor_z - .15), (100, 100, .15), mats["floor"])
    area(scene, "Warm overhead key", (0, -3.4, 7.4), target, 1540, (7.2, 5.2), (1, .88, .73))
    area(scene, "Cold softbox", (0, 5.4, 5), target, 2000, (6, 5), (.59, .77, 1))
    area(scene, "Soft face fill", (4, -6.9, 1.7), target, 720, (5, 4), (.73, .87, 1))
    area(scene, "Narrow edge", (-5, .4, 3.5), target, 900, (1.8, 4.5), (.71, .91, 1))
    for light in bpy.data.lights:
        light.use_shadow = light.name == "Warm overhead key"
        light.use_shadow_jitter = False
    camera_data = bpy.data.cameras.new("Inspection camera")
    camera_data.type, camera_data.ortho_scale = "ORTHO", scale
    camera = bpy.data.objects.new("Inspection camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = at
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    seconds = count / 30
    if shot in (0, 7):
        machine = excavator(mats)
        def pose(time):
            progress = time / seconds
            angle = (.52 + .40 * ease(progress / .62) + .11 * ease((progress - .64) / .36)
                     if shot == 0 else .54 + .46 * ease(progress / .74) + .065 * ease((progress - .74) / .22))
            machine(angle)
            camera_data.ortho_scale = scale - .39 * ease(progress)
    elif shot == 6:
        slow = cylinder_rig("Low flow", -1.00, mats)
        fast = cylinder_rig("High flow", 1.00, mats)
        def pose(time):
            progress = max(0, min(1, (time / seconds - .12) / .76))
            slow(.46 * progress)
            fast(.96 * progress)
    else:
        view = {1: "comparison", 2: "shoe", 3: "ports", 4: "stroke", 5: "neutral"}[shot]
        a = build_pump("A", (-2.54 if shot == 1 else 0, 0, 0), mats, view, primary=True)
        b = build_pump("B", (2.54, 0, 0), mats, view, primary=True) if shot == 1 else None
        def pose(time):
            progress = time / seconds
            angle = -.85 + time * AXLE_SPEED
            if shot == 3:
                angle = -.40 + time * AXLE_SPEED * .73
            tilt = {1: SMALL_ANGLE, 2: LARGE_ANGLE, 3: LARGE_ANGLE,
                    4: SMALL_ANGLE + (LARGE_ANGLE - SMALL_ANGLE) * ease((progress - .10) / .39),
                    5: LARGE_ANGLE * (1 - ease((progress - .14) / .49))}[shot]
            a(angle, tilt)
            if b:
                b(angle, LARGE_ANGLE)
            if shot == 2:
                camera_data.ortho_scale = scale - .41 * ease(progress)
    pose(0)
    return scene, pose


def measure(shot, scene, graph):
    from episode_mechanics import position, require_range

    if shot in (0, 7):
        return {"tip_z": position(scene.objects["Bucket at tip"], graph).z}
    if shot == 6:
        return {prefix: position(scene.objects[prefix + " output marker"], graph).x
                for prefix in ("Low flow", "High flow")}
    plate = scene.objects["A swashplate"].evaluated_get(graph)
    piston = scene.objects["A piston 0"]
    shoe = scene.objects["A shoe 0"].evaluated_get(graph)
    shoe_contact = shoe.matrix_world @ Vector((0, 0, -SHOE_DEPTH / 2))
    relative = plate.matrix_world.inverted() @ shoe_contact
    require_range("Shoe face stays in the swashplate plane", relative.z, .09999, .10001)
    chamber = scene.objects["A chamber 0"]
    return {"piston_z": position(piston, graph).z, "shoe_contact": relative.z,
            "chamber_length": chamber.evaluated_get(graph).scale.z}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample", type=float)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot, count)
    if checker := globals().get("check_mechanics"):
        evaluate = lambda graph: measure(args.shot, scene, graph)
        if checker(scene, pose, count, evaluate, model=evaluate, substeps=2):
            return
    scene.render.resolution_percentage = 50 if args.preview else 100
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True, exist_ok=True)
    frames = range(0, count, 4 if args.preview else 1)
    if args.sample is not None:
        frames = (round(args.sample * 30),)
        scene.render.resolution_percentage = 50
    for frame in frames:
        path = directory / f"{frame:05d}.jpg"
        if path.is_file():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
