"""Original freight train shots and qualitative railway air-brake teaching models."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "blender")]

from cinematic import area, render_settings, studio_world, surface


def smooth(t, start, end):
    x = min(1, max(0, (t - start) / (end - start)))
    return x * x * (3 - 2 * x)


def emissive(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    graph = mat.node_tree
    node = graph.nodes.new("ShaderNodeEmission")
    node.inputs["Color"].default_value = (*color, 1)
    graph.links.new(node.outputs[0], graph.nodes.get("Material Output").inputs["Surface"])
    mat.diffuse_color = (*color, 1)
    return mat


def attach(obj, name, mat):
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def box(name, xyz, dimensions, mat, radius=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    obj = attach(bpy.context.object, name, mat)
    obj.scale = dimensions
    if radius:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bevel = obj.modifiers.new("Machined edges", "BEVEL")
        bevel.width, bevel.segments = radius, 2
        obj.modifiers.new("Weighted corners", "WEIGHTED_NORMAL")
    return obj


def cylinder(name, xyz, radius, length, mat, axis="X"):
    rotation = {"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=length,
                                       location=xyz, rotation=rotation)
    obj = attach(bpy.context.object, name, mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def point_rod(obj, a, b):
    a, b = Vector(a), Vector(b)
    obj.location = (a + b) / 2
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    obj.scale.z = (b - a).length


def tube(name, points, radius, mat):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", radius, 2
    data.use_fill_caps = True
    line = data.splines.new("POLY")
    line.points.add(len(points) - 1)
    for point, xyz in zip(line.points, points):
        point.co = (*xyz, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return attach(obj, name, mat)


def ring(name, center, inner, outer, depth, mat, start=0, end=math.tau, axis="Y"):
    vertices, faces = [], []
    steps = max(13, math.ceil(48 * (end - start) / math.tau))
    for i in range(steps + 1):
        a = start + (end - start) * i / steps
        for y, radius in ((-depth / 2, inner), (-depth / 2, outer),
                          (depth / 2, outer), (depth / 2, inner)):
            s, c = radius * math.sin(a), radius * math.cos(a)
            vertices.append((y, s, c) if axis == "X" else (c, y, s))
    for i in range(steps):
        for j in range(4):
            a, b = 4 * i + j, 4 * i + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.extend([(0, 1, 2, 3), tuple(range(steps * 4 + 3, steps * 4 - 1, -1))])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    return attach(obj, name, mat)


def marker(name, loc, size, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size, location=loc)
    return attach(bpy.context.object, name, mat)


def visible(obj, state):
    obj.hide_render = not state


class Shot:
    def __init__(self, index, count):
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)
        self.index, self.count = index, count
        self.scene = bpy.context.scene
        render_settings(self.scene, "BLENDER_EEVEE", 1920, 1080, 8)
        self.scene.render.fps = 30
        self.scene.render.image_settings.quality = 88
        self.scene.render.threads_mode = "FIXED"
        self.scene.render.threads = 6
        self.part = surface("Blue black cast steel", (.042, .078, .102), .43, .38)
        self.steel = surface("Machined steel", (.43, .52, .55), .70, .28)
        self.copper = surface("Pressure circuit brass", (.65, .31, .075), .58, .34)
        self.shoe = surface("Composite brake lining", (.34, .082, .038), .13, .52)
        self.ochre = emissive("Stored compressed air", (1, .49, .085))
        self.cyan = emissive("Brake pipe and pressure signal", (.055, .69, 1))
        self.electric = emissive("Electrical command trace", (.55, .92, .23))
        self.ink = emissive("Warm white annotation", (.9, .96, 1))
        self.quiet = emissive("Inset background", (.024, .044, .057))
        self.faint = emissive("Idle graph marker", (.083, .15, .19))
        self.font = None
        for path in ("/System/Library/Fonts/STHeiti Medium.ttc",
                     "/Library/Fonts/Arial Unicode.ttf"):
            if Path(path).is_file():
                try:
                    self.font = bpy.data.fonts.load(path)
                    break
                except RuntimeError:
                    continue
        camera = bpy.data.cameras.new("Tracking camera")
        self.camera = bpy.data.objects.new("Tracking camera", camera)
        self.scene.collection.objects.link(self.camera)
        self.scene.camera = self.camera
        camera.clip_end = 1800
        self.readings = {"progress": 0.0}

    def view(self, eye, target, width=None, lens=39):
        self.camera.location = eye
        self.camera.rotation_euler = (Vector(target) - self.camera.location).to_track_quat("-Z", "Y").to_euler()
        self.camera.data.type = "PERSP" if width is None else "ORTHO"
        if width is None:
            self.camera.data.lens = lens
        else:
            self.camera.data.ortho_scale = width

    def light(self, exterior=False, archival=False):
        if exterior:
            studio_world(self.scene, (.22, .33, .47), .43)
            sun = bpy.data.lights.new("Late afternoon sun", "SUN")
            sun.energy, sun.color, sun.angle = 2.3, (1, .83, .67), .08
            obj = bpy.data.objects.new("Late afternoon sun", sun)
            self.scene.collection.objects.link(obj)
            obj.rotation_euler = (.57, -.62, -.37)
            return
        studio_world(self.scene, (.09, .12, .16) if not archival else (.24, .15, .071), .65)
        area(self.scene, "Broad overhead", (-3, -5, 8), (0, 0, 1), 1500, (7, 5), (1, .89, .75))
        area(self.scene, "Machined edges", (4, 3, 5), (0, 0, 1), 1650, (6, 4), (.63, .80, 1))
        area(self.scene, "Face detail", (1, -7, 2), (0, 0, 1), 420, (6, 3), (.73, .87, 1))

    def text(self, body, xyz, size, mat=None, center=True, planar=True):
        data = bpy.data.curves.new(body, "FONT")
        data.body, data.size = body, size
        data.align_x = "CENTER" if center else "LEFT"
        data.align_y = "CENTER"
        data.space_character = 1.08
        if self.font:
            data.font = self.font
        obj = bpy.data.objects.new(body, data)
        bpy.context.collection.objects.link(obj)
        obj.location = xyz
        if planar:
            obj.rotation_euler.x = math.pi / 2
        return attach(obj, body, mat or self.ink)

    def caption(self, body, x=-.43, y=.205, size=.028, mat=None):
        # Camera-normal titles remain legible through the tracking move.
        distance = 4.5
        width = self.camera.data.ortho_scale if self.camera.data.type == "ORTHO" else (
            distance * self.camera.data.sensor_width / self.camera.data.lens)
        obj = self.text(body, (x * width, y * width, -distance), size * width,
                        mat, center=False, planar=False)
        obj.parent = self.camera
        return obj

    def particles(self, name, path, mat, count=7, radius=.045):
        positions = tuple(Vector(p) for p in path)
        lengths = [(b - a).length for a, b in zip(positions, positions[1:])]
        total = sum(lengths)
        beads = [marker(name, positions[0], radius, mat) for _ in range(count)]

        def animate(t, active=True, speed=1.3, origin=(0, 0, 0)):
            shift = Vector(origin)
            for i, bead in enumerate(beads):
                visible(bead, active)
                if not active:
                    continue
                distance = ((t * speed + i / len(beads)) % 1) * total
                for j, length in enumerate(lengths):
                    if distance <= length or j == len(lengths)-1:
                        bead.location = shift + positions[j].lerp(positions[j + 1], distance / length)
                        break
                    distance -= length
        return animate

    def gauge(self, caption, x, z, mat, width=1.9):
        self.text(caption, (x, -.52, z + .25), .23, mat, False)
        box(caption + " scale", (x + width / 2, -.48, z), (width, .035, .12), self.faint)
        bar = box(caption + " current pressure", (x, -.53, z), (1, .04, .12), mat)

        def set_value(value):
            length = max(.008, width * value)
            bar.scale.x = length
            bar.location.x = x + length / 2
        return set_value, bar

    def reservoir(self, center, name="Local reservoir", size=1.0):
        x, y, z = center
        radius, length = .36 * size, 1.75 * size
        item = cylinder(name, center, radius, length, self.copper)
        for sign in (-1, 1):
            cylinder(name + " rolled rim", (x + sign * length * .47, y, z),
                     radius * 1.07, .12 * size, self.steel)
        for sign in (-1, 1):
            cylinder(name + " strap", (x + sign * length * .27, y, z),
                     radius * 1.025, .12 * size, self.part)
        return item


def brake_rig(shot, center=(0, 0, 0)):
    offset = Vector(center)

    def pt(x, y, z):
        return offset + Vector((x, y, z))

    wheel_x, wheel_z, wheel_r = -.82, 1.10, 1.02
    wheel = cylinder("Wheel web", pt(wheel_x, .13, wheel_z), .93, .26, shot.part, "Y")
    ring("Rolled tread", pt(wheel_x, .13, wheel_z), .875, wheel_r, .36, shot.steel)
    cylinder("Axle hub", pt(wheel_x, .13, wheel_z), .29, .48, shot.steel, "Y")
    for index in range(5):
        a = math.tau * index / 5
        cylinder("Web rivet", pt(wheel_x + .43 * math.cos(a), -.021,
                                wheel_z + .43 * math.sin(a)), .055, .025, shot.steel, "Y")
    box("Rail head", pt(wheel_x, .13, .054), (4.5, .34, .060), shot.steel, .01)
    box("Rail web", pt(wheel_x, .13, -.05), (4.5, .10, .16), shot.part)
    cylinder_x, cylinder_z = -2.78, 2.40
    ring("Sectioned brake cylinder", pt(cylinder_x, 0, cylinder_z),
         .38, .47, 1.75, shot.steel, 0, math.pi, "X")
    for x in (-3.68, -1.89):
        cylinder("Cylinder cover", pt(x, 0, cylinder_z), .45, .12, shot.part)
    piston = cylinder("Brake piston", pt(-3.23, 0, cylinder_z), .374, .13, shot.copper)
    rod = cylinder("Piston rod", (0, 0, 0), .082, 1, shot.steel, "Z")
    lever = cylinder("Brake lever", (0, 0, 0), .11, 1, shot.steel, "Z")
    pull = cylinder("Brake rigging link", (0, 0, 0), .075, 1, shot.steel, "Z")
    pivot = pt(1.23, .04, 1.83)
    cylinder("Lever fulcrum", pivot, .18, .37, shot.copper, "Y")
    # Normalize final shoe to tread without radial geometry intersecting the wheel.
    shoe = ring("Brake shoe", pt(wheel_x, .13, wheel_z),
                wheel_r, wheel_r + .145, .30, shot.shoe, -.31, .31)
    shoe_center = shoe.location.copy()
    tube("Cylinder inlet", (pt(-4.27, .23, 2.98), pt(-3.37, .23, 2.98),
                            pt(-3.37, .23, 2.36)), .07, shot.part)
    incoming = shot.particles("Compressed air entering cylinder",
                              (pt(-4.27, -.17, 2.98), pt(-3.48, -.17, 2.98),
                               pt(-3.48, -.17, 2.41), pt(-3.30, -.17, 2.41)),
                              shot.ochre, radius=.045)

    def pose(t, engagement, air=True):
        angle = .31 * engagement
        arm = Vector((math.sin(angle), 0, math.cos(angle)))
        joint = pivot - Vector((0, .05, 0))
        upper, lower = joint + .57 * arm, joint - .73 * arm
        rod_length = 4.46
        perpendicular = (upper.y - piston.location.y) ** 2 + (upper.z - piston.location.z) ** 2
        piston.location.x = upper.x - math.sqrt(rod_length ** 2 - perpendicular)
        point_rod(rod, piston.location, upper)
        point_rod(lever, upper, lower)
        shoe_joint_z, shoe_joint_y = shoe_center.z, shoe_center.y
        pull_length = .73 * (1 - math.sin(.31)) + .10
        perpendicular = (lower.y - shoe_joint_y) ** 2 + (lower.z - shoe_joint_z) ** 2
        shoe_joint_x = lower.x - math.sqrt(pull_length ** 2 - perpendicular)
        final_joint_x = pivot.x - .73 * math.sin(.31) - math.sqrt(
            pull_length ** 2 - (joint.y - shoe_joint_y) ** 2
            - (joint.z - .73 * math.cos(.31) - shoe_joint_z) ** 2)
        shoe.location.x = shoe_center.x + shoe_joint_x - final_joint_x
        point_rod(pull, lower, Vector((shoe_joint_x, shoe_joint_y, shoe_joint_z)))
        incoming(t, air)
        return piston, shoe, wheel
    return pose


def valve_shot(shot):
    index = shot.index
    release = index == 10
    ecp = index == 12
    shot.light()
    shot.view((.5, -15, 6.9), (0, 0, 1.7), 11.3)
    box("Valve support", (0, .24, 1.67), (1.85, .65, 1.26), shot.part, .13)
    tube("Brake pipe", ((-5.1, .2, 3.65), (5.05, .2, 3.65)), .124, shot.part)
    tube("Branch from brake pipe", ((-1.18, .2, 3.65), (-1.18, .2, 2.23),
                                  (-.54, .2, 2.23)), .095, shot.steel)
    tube("Reservoir line", ((-3.61, .16, 1.19), (-2.0, .16, 1.19),
                            (-2.0, .16, 1.62), (-.78, .16, 1.62)), .084, shot.copper)
    tube("Delivery to brake cylinder", ((.80, .16, 1.62), (2.1, .16, 1.62),
                                      (2.1, .16, 1.18), (3.06, .16, 1.18)), .084, shot.copper)
    tube("Exhaust passage", ((.44, .14, 1.08), (.44, .14, .39)), .084, shot.part)
    shot.reservoir((-3.65, .18, 1.18), size=1.18)
    cylinder("Brake-cylinder body", (3.86, .18, 1.18), .42, 1.50, shot.steel)
    cylinder("Brake-cylinder head", (4.63, .18, 1.18), .43, .13, shot.part)
    piston = cylinder("Brake-cylinder output rod", (4.74, .18, 1.18), .105, .86, shot.steel)
    shuttle = box("Section valve slide", (0, -.18, 1.71), (.76, .22, .27), shot.steel, .04)
    box("Highlighted valve section edge", (0, -.21, 2.28), (1.85, .03, .035), shot.steel)
    shot.text("制动管", (.10, -.11, 3.95), .32, shot.cyan)
    shot.text("储气筒", (-3.66, -.13, 1.91), .31, shot.ochre)
    shot.text("控制阀", (0, -.48, 2.61), .31)
    shot.text("制动缸", (3.80, -.13, 1.91), .31, shot.ochre)
    shot.caption("电控空气制动  /  功能示意" if ecp else "北美货车  /  气路示意")
    bp, bp_bar = shot.gauge("管压", -4.68, .04, shot.cyan)
    reservoir, tank_bar = shot.gauge("储气压力", -1.1, .04, shot.ochre)
    bc, bc_bar = shot.gauge("缸压", 2.65, .04, shot.ochre)
    if ecp:
        tube("ECP train cable", ((-5, .18, 3.09), (0, .18, 3.09), (0, .18, 2.25)), .038, shot.electric)
        shot.text("电缆", (-3.65, -.15, 2.91), .22, shot.electric)
    charge = shot.particles("Charging air", ((-5, -.04, 3.65), (-1.18, -.04, 3.65),
                        (-1.18, -.04, 2.24), (-.6, -.04, 2.24), (-.6, -.04, 1.62),
                        (-2, -.04, 1.62), (-2, -.04, 1.19), (-3.6, -.04, 1.19)), shot.cyan)
    apply = shot.particles("Local air to cylinder", ((-3.8, -.21, 1.19), (-2, -.21, 1.19),
                        (-2, -.21, 1.62), (2.1, -.21, 1.62), (2.1, -.21, 1.18),
                        (3.6, -.21, 1.18)), shot.ochre)
    vent = shot.particles("Exhaust from cylinder", ((3.4, -.21, 1.18), (2.1, -.21, 1.18),
                        (2.1, -.21, 1.62), (.44, -.21, 1.62), (.44, -.21, .31)), shot.ochre)
    control = shot.particles("Wired command", ((-5, .09, 3.09), (0, .09, 3.09),
                        (0, .09, 2.26)), shot.electric, count=4)

    def pose(t):
        shift = smooth(t, .23, .50)
        onset = smooth(t, .39, .53)
        if release:
            refill = smooth(t, .53, 1.16)
            pipe_pressure, tank_pressure, cylinder_pressure = .49 + .46 * shift, .60 + .34 * refill, .70 * (1 - onset)
        elif ecp:
            pipe_pressure, tank_pressure, cylinder_pressure = .94, .67 + .25 * t, .75
        else:
            pipe_pressure, tank_pressure, cylinder_pressure = .95 - .46 * shift, .94 - .22 * onset, .69 * onset
        bp(pipe_pressure)
        reservoir(tank_pressure)
        bc(cylinder_pressure)
        piston.location.x = 4.7 + .42 * cylinder_pressure
        shuttle.location.x = (1 - shift if release else (1 if ecp else shift)) * .31
        charge(t, (release and t > .53) or ecp)
        apply(t, not release and not ecp and t > .43)
        vent(t, release and .37 < t < .58)
        control(t, ecp)
        shot.readings.update(pipe_scale=bp_bar.scale.x, reservoir_scale=tank_bar.scale.x,
                             cylinder_scale=bc_bar.scale.x, piston_x=piston.location.x,
                             charge_open=float((release and t > .53) or ecp))
    return pose


def gear_shot(shot):
    shot.light()
    shot.view((.5, -16, 5.0), (0, 0, 1.5), 10.8)
    rail = box("Section stage", (0, .6, -.19), (13, 4, .15), shot.part, .04)
    apply_brake = brake_rig(shot)
    shot.caption("车底制动机构  /  联动示意")
    shot.text("制动缸", (-2.82, -.42, 3.36), .28)
    shot.text("闸瓦", (.49, -.40, .68), .27, shot.ochre)
    shot.text("车轮", (-.82, -.38, 2.32), .29)
    tube("Reservoir delivery highlight", ((-5.1, -.18, 3.0),
         (-4.28, -.18, 3.0)), .054, shot.ochre)
    meter, _ = shot.gauge("缸压", -4.70, .74, shot.ochre, width=1.95)

    def pose(t):
        pressure = smooth(t, .09, .28)
        contact = smooth(t, .29, .56)
        meter(pressure * .76)
        piston, shoe, wheel = apply_brake(t, contact, t > .09 and t < .76)
        shot.readings.update(piston_x=piston.location.x, shoe_gap=wheel.location.x-shoe.location.x)
    return pose


def history_shot(shot):
    import rail
    shot.light(archival=True)
    shot.view((.4, -18, 9), (0, 0, 1.55), 14.3)
    shot.caption("十九世纪  /  直通式空气制动", mat=shot.ochre)
    supply = shot.caption("供气和施加制动共用一条路径", y=.161, size=.021)
    ground = box("Exhibit floor", (0, .5, -.06), (14, 6, .11), shot.part, .03)
    for y in (-.73, .73):
        cylinder("Exhibit rail", (0, y, .02), .073, 13.5, shot.steel)
    # Original schematic artifacts evocative of early freight vehicles.
    historic = surface("Painted nineteenth-century iron", (.17, .086, .04), .45, .44)

    def undercarriage(name, x, engine):
        parts = []
        def fixed_box(label, xyz, dims, mat):
            part = box(label, (xyz[0]+x, xyz[1], xyz[2]), dims, mat, .04)
            parts.append(part)
        fixed_box(name + " chassis", (0, 0, .72), (4.48, 1.8, .28), shot.part)
        if engine:
            parts.extend([
                cylinder("Steam locomotive boiler", (x, 0, 1.75), .72, 3.55, historic),
                cylinder("Steam locomotive stack", (x-1.18, 0, 2.64), .19, 1.0, shot.part, "Z"),
            ])
            fixed_box("Steam locomotive cab", (1.53, 0, 1.93), (1.40, 1.90, 1.45), historic)
            fixed_box("Cab roof", (1.53, 0, 2.71), (1.48, 2.08, .12), shot.part)
        else:
            fixed_box("Freight wagon body", (0, 0, 1.44), (4.12, 1.75, 1.17), historic)
            for i in range(8):
                fixed_box("Wagon board seam", (i*.48-1.70, -.88, 1.44), (.043, .029, 1.10), shot.part)
        for dx in (-1.23, 1.23):
            for y in (-.75, .75):
                parts.append(cylinder("Early freight wheel", (x+dx, y, .47), .43, .18, shot.steel, "Y"))
                parts.append(cylinder("Early freight wheel hub", (x+dx, y-.075, .47), .14, .15, shot.copper, "Y"))
        return [(obj, obj.location.x) for obj in parts]
    undercarriage("Steam locomotive", -3.15, True)
    wagon = undercarriage("Wagon", 2.84, False)
    tube("Direct-flow supply", ((-3.38, -.99, .65), (-.24, -.99, .65)), .071, shot.copper)
    stem = cylinder("Train pipe flex", (.39, -.99, .65), .062, 1, shot.part, "Z")
    wagon_pipe = cylinder("Wagon air inlet", (1.91, -.99, .65), .068, 1.82, shot.copper)
    flow = shot.particles("Air sent from the engine", ((-3.3, -1.06, .65),
                         (2.84, -1.06, .65)), shot.ochre, 8, .058)
    shoe = box("Straight-air brake shoe", (1.60, -.77, .47),
               (.10, .17, .28), shot.shoe, .025)
    loss = shot.caption("连接断开  /  后车失去供气", y=.161, size=.021, mat=shot.ochre)

    def pose(t):
        gap = 1.30*smooth(t, .58, .79)
        for part, x in wagon:
            part.location.x = x + gap
        visible(stem, gap < .09)
        point_rod(stem, (-.24, -.99, .65), (1.0, -.99, .65))
        wagon_pipe.location.x = 1.91 + gap
        flow(t, .10 < t < .59)
        shoe.location.x = 1.06 + gap + .060*smooth(t, .15, .34)*(1-smooth(t, .59, .82))
        visible(supply, t <= .59)
        visible(loss, t > .59)
        shot.readings.update(gap=gap, flow=float(.10 < t < .59))
    return pose


def rail_land(shot, length, center):
    import rail
    rail.track(length, center)
    ground = surface("Dry valley earth", (.187, .158, .097), .0, .88, grain=(.4, .4, 1.7),
                     grain_colors=((.106, .105, .065), (.278, .235, .143)), bump=.026)
    box("Valley ground", (center, 0, -.67), (max(450, length+140), 430, .14), ground)
    ridge_material = surface("Low valley brush", (.16, .18, .105), 0, .91)
    for side in (-1, 1):
        if side < 0 and shot.index in (0, 1):
            continue
        for i in range(6):
            ob = marker("Valley slope", (center + (i - 2.5)*74, side*(33+i*4), -7.7),
                        1, ridge_material)
            ob.scale = (39+i*4, 18 + i*2, 11+2*(i % 2))
    return rail


def running_shot(shot):
    index = shot.index
    opening, break_close, charging, emergency = index in (0,), index == 1, index == 3, index == 6
    delayed, compression, relay, ecp = index == 7, index == 8, index == 9, index == 11
    ending = index == 13
    wide = delayed or ending
    gap_shot = opening or break_close or emergency or compression
    car_count = 16 if ending else 10 if delayed else 4 if opening or relay or ecp or emergency else 2
    distance = (car_count+1)*11.4
    shot.light(exterior=True)
    rail = rail_land(shot, 360 if wide else 195, -distance*.36)
    cars = rail.consist(car_count)
    bases = [car["root"].location.x for car in cars]
    wheel_offsets = [[(shoe, shoe.location.x) for shoe in car["shoes"]] for car in cars]
    boundary = 2 if opening or break_close or emergency else 1
    interface = -11.4 * (boundary - .5)
    range_title = {
        0: "货运列车 · 车厢分离示意",
        1: "制动软管和车底的储气筒",
        3: "自动空气制动  /  各车先储气",
        6: "断口两端  /  紧急制动",
        7: "常用制动  /  命令从车头向车尾传递",
        8: "后车追近  /  车钩受压",
        9: "紧急制动  /  沿途车阀接力排气",
        11: "电控空气制动  /  命令沿电缆传递",
        13: "整列减速  /  各车继续补气",
    }
    width = None
    if wide:
        focus = (-distance*.46, 0, 1.3)
        eye = (-distance*.08, -distance*.65, distance*.36)
        width = distance * .99
        lens = 35
    elif opening:
        focus = (interface-.8, 0, 1.50)
        eye = (interface+3.2, -17, 5.1)
        width = 32
        lens = 40
    elif break_close:
        focus = (interface-4.1, -.36, .86)
        eye = (interface-3.1, -11.2, 2.9)
        width = 17
        lens = 46
    elif compression:
        focus = (interface, -.05, .78)
        eye = (interface+.78, -7.3, 2.46)
        lens = 55
    elif charging:
        focus = (-11.45, -.38, .85)
        eye = (-13.8, -10.0, 2.05)
        lens = 50
    elif emergency:
        focus = (interface-2.1, 0, 1.25)
        eye = (interface+8.9, -21.4, 7.2)
        lens = 46
    else:
        focus = (-22, 0, 1.2)
        eye = (-18, -48, 26)
        lens = 32
    shot.view(eye, focus, width, lens)
    shot.caption(range_title[index], y=.221, size=.031 if opening else .024)
    if opening:
        loss = shot.caption("制动管失压", y=.166, size=.028, mat=shot.cyan)
        applied = shot.caption("各车用自己的储气制动", y=.119, size=.027, mat=shot.ochre)
    if delayed or relay or ending:
        shot.caption("时间与距离为定性示意", y=.18, size=.018)
    if charging:
        shot.caption("青色  制动管     琥珀色  储气筒", y=.181, size=.020)
    if break_close:
        shot.caption("青色  制动软管", y=.177, size=.024, mat=shot.cyan)
        stored = shot.caption("琥珀色  储气筒", y=.136, size=.024, mat=shot.ochre)
    if compression:
        shot.caption("车钩间隙", y=.177, size=.02, mat=shot.ochre)
    if emergency:
        shot.caption("两边都失压  /  后车用自己的储气制动", y=.177, size=.018)
    if ecp or ending:
        shot.caption("绿色  电信号    琥珀色  气动制动", y=.14 if ending else .175, size=.018)
    elif delayed or relay:
        shot.caption("青色  压力命令    琥珀色  各车制动", y=.14, size=.018)

    stamps, paths, cable = [], [], []
    for i, car in enumerate(cars):
        root = car["root"]
        if opening or delayed or relay or ecp or ending or emergency:
            stamp = box("Local brake application marker", (0, -1.54, .21),
                        (3.1 if wide or opening else 1.7, .47, .055), shot.ochre, .02)
            stamp.parent = root
            stamps.append(stamp)
        if ecp:
            wire = tube("ECP cable highlighted", ((-5.69, -1.43, .67),
                       (5.69, -1.43, .67)), .08, shot.electric)
            wire.parent = root
            cable.append(wire)
        if break_close and i != 0:
            pipe = car["brake_pipe"]
            pipe.data.materials[0] = shot.cyan
            for hose in car["hoses"]:
                hose.data.materials[0] = shot.cyan
            if i == boundary:
                reservoir = car["reservoir"]
                reservoir.location.y = -1.23
                reservoir.data.materials[0] = shot.ochre
        if (charging or ending) and i != 0:
            colored = cylinder("Auxiliary reservoir highlighted", (.6, -1.18, .87),
                               .245, 1.65, shot.copper)
            colored.parent = root
            raised = tube("Brake pipe highlighted", ((-5.26, -1.18, .53),
                           (5.26, -1.18, .53)), .060, shot.cyan)
            raised.parent = root
            pipe_branches = tube("Charging branch", ((0, -1.18, .53),
                           (0, -1.18, .86), (.48, -1.18, .87)), .052, shot.steel)
            pipe_branches.parent = root
            path = shot.particles("Air visibly charges a local vessel",
                    ((5.18, -1.24, .53), (0, -1.24, .53), (0, -1.24, .87),
                    (.65, -1.24, .87)), shot.cyan, radius=.17 if ending else .068)
            paths.append((i, path))

    trace = None
    if delayed or relay or ecp or ending:
        trace = marker("Travelling brake command", (0, -1.55, .73),
                       .53 if wide else .32, shot.electric if ecp or ending else shot.cyan)
    vents = []
    if relay or opening or break_close or emergency:
        stations = [interface-.22, interface+.22] if gap_shot else bases[1:]
        for s in stations:
            vents.append([
                marker("Exhaust air tracer", (s, -.68, .52), .13 if relay or opening else .064, shot.cyan)
                for _ in range(5)
            ])

    def pose(t):
        drift = (7.2 if wide else 2.8) * t
        if ending or ecp or delayed:
            apply_at = .31 if delayed else .27
            elapsed = max(0, t - apply_at)
            drift = (18 if wide else 9) * (t - .53 * elapsed ** 2 / (1 - apply_at))
        if compression or opening or break_close:
            drift = 1.55*t
        gap = 0.0
        if opening:
            gap = 1.45*smooth(t, .09, .49)
            visible(loss, .20 < t)
            visible(applied, .47 < t)
        if break_close:
            gap = 1.45
            visible(stored, t > .34)
        if emergency:
            gap = 2.75*smooth(t, .19, .61)
        if compression:
            gap = -.20*smooth(t, .15, .50)
        for i, (car, base) in enumerate(zip(cars, bases)):
            if gap_shot:
                offset = -gap if i >= boundary else 0
            else:
                offset = .20 * sum(smooth(t, .33+j*.048, .54+j*.048)
                                   for j in range(i)) if delayed else 0
            x = base + drift + offset
            car["root"].location.x = x
            for wheel in car["wheels"]:
                wheel.rotation_euler.y = (drift + offset)/.48
            if delayed:
                brake = smooth(t, .32+i*.055, .45+i*.055)
            elif relay:
                brake = smooth(t, .19+i*.13, .30+i*.13)
            elif ecp or ending:
                brake = smooth(t, .25+i*.0015, .39+i*.0015)
            elif opening:
                brake = smooth(t, .36+.019*i, .57+.019*i)
            elif break_close:
                brake = 1.0
            elif emergency:
                brake = smooth(t, .40+.019*i, .51+.019*i)
            else:
                brake = 0
            for shoe, start in wheel_offsets[i]:
                shoe.location.x = start + .055*(1-brake)
            if stamps:
                visible(stamps[i], brake > .35)
        if trace:
            start, stop = (.36, .92) if delayed else (.16, .68) if relay else (.22, .30)
            wave = min(1, max(0, (t-start)/(stop-start)))
            trace.location.x = bases[0]+drift - wave*car_count*11.4
            visible(trace, start <= t <= stop)
        for i, wire in enumerate(cable):
            visible(wire, .22 + .018*i <= t <= .43)
        for i, beads in enumerate(vents):
            if gap_shot:
                active = (.20 < t < .91 if opening else t < .32 if break_close else .24 < t < .67)
                base_x = interface + drift + (.02 if i else -.02 - gap)
            else:
                active = .31+.13*i < t < .49+.13*i
                base_x = stations[i]+drift
            for j, bead in enumerate(beads):
                offset = ((t*2.1 + j*.2) % 1)
                spread = .54 if relay or opening else .14
                bead.location = (base_x+(-spread if j%2 else spread)*offset,
                                 -.60-1.3*offset, .59-.49*offset)
                visible(bead, active)
        for i, animate in paths:
            animate(t, t > (.36 if ending else .08), origin=(cars[i]["root"].location.x, 0, 0))
        if opening:
            camera_move = Vector((drift - .26*gap, 0, 0))
        elif wide:
            camera_move = Vector((drift+2.5*t, -2.6*t, 1.2*t))
        elif charging:
            camera_move = Vector((drift+.83*t, .56*t, -.10*t))
        elif gap_shot:
            camera_move = Vector((drift - .34*max(0, gap), -.42*t, .13*t))
        else:
            camera_move = Vector((drift + 1.1*t, -1.0*t, .17*t))
        shot.view(Vector(eye)+camera_move, Vector(focus)+Vector((camera_move.x, 0, 0)), width, lens)
        shot.readings.update(front_x=cars[0]["root"].location.x, gap=gap)
        if len(cars) > boundary:
            shot.readings.update(second_x=cars[boundary]["root"].location.x,
                                 leading_shoe=cars[0]["shoes"][0].location.x,
                                 trailing_shoe=cars[-1]["shoes"][0].location.x)
        if trace:
            shot.readings.update(command_x=trace.location.x, command_visible=float(not trace.hide_render))
    return pose


def build(index, count):
    shot = Shot(index, count)
    if index in (4, 10, 12):
        operation = valve_shot(shot)
    elif index == 5:
        operation = gear_shot(shot)
    elif index == 2:
        operation = history_shot(shot)
    else:
        operation = running_shot(shot)

    def pose(seconds):
        t = min(1, max(0, seconds*30/max(1, count-1)))
        shot.readings["progress"] = t
        operation(t)
        bpy.context.view_layer.update()

    def measure(graph):
        return shot.readings.copy()

    return shot.scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot, count)
    pose(0)
    if "check_mechanics" in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 48 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 8
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f"{frame:05d}.jpg"
        if path.exists():
            continue
        pose(frame/30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
