"""Sectional animation of a truck mixer with a reversible twin helix."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, render_bevel, render_settings, studio_world, surface

PROFILE = ((-2.39, .68), (-2.26, .77), (-1.45, 1.38), (.71, 1.38),
           (1.53, 1.13), (2.69, .54), (2.88, .51))
PITCH = 1.46
DRUM_Z = 2.46
TILT = .155
SPEED = .90
INLET = (3.28, 0, 2.30)
OUTLET = (5.25, -.19, .73)


def clamp(value):
    return max(0., min(1., value))


def smooth(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


def radius(x):
    for (a, lo), (b, hi) in zip(PROFILE, PROFILE[1:]):
        if x <= b:
            return lo + (hi - lo) * clamp((x - a) / (b - a))
    return PROFILE[-1][1]


def radial(x, angle, r):
    return x, -r * sin(angle), r * cos(angle)


def world(x, y, z):
    return Vector((x * cos(TILT) - z * sin(TILT), y, DRUM_Z + x * sin(TILT) + z * cos(TILT)))


def mesh(name, points, faces, material, smooth_faces=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    if smooth_faces:
        for face in data.polygons:
            face.use_smooth = True
    return obj


def new_empty(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    return obj


def box(name, at, scale, material, bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        render_bevel(obj, bevel, segments=3)
    return obj


def cylinder(name, start, stop, r, material, *, to=None, sides=40):
    a, b = Vector(start), Vector(stop)
    axis = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r, depth=axis.length, location=(a + b) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    obj.parent = to
    return obj


def lathe(name, profile, begin, end, material, cap_ends=False):
    steps = max(12, round(100 * (end - begin) / tau))
    points = [radial(x, begin + (end - begin) * n / steps, r)
              for x, r in profile for n in range(steps + 1)]
    span = steps + 1
    faces = [(i * span + j, (i + 1) * span + j, (i + 1) * span + j + 1, i * span + j + 1)
             for i in range(len(profile) - 1) for j in range(steps)]
    if cap_ends:
        faces.extend([tuple(range(span - 1, -1, -1)), tuple(range(len(points) - span, len(points)))])
    return mesh(name, points, faces, material, True)


def chute(name, start, stop, half_width, rise, mat):
    points = []
    for x, y, z in (start, stop):
        for j in range(13):
            delta = j / 6 - 1
            points.append((x, y + half_width * delta, z + rise * delta ** 2))
    obj = mesh(name, points, [(j, j + 13, j + 14, j + 1) for j in range(12)], mat, True)
    thickness = obj.modifiers.new("Folded steel thickness", "SOLIDIFY")
    thickness.thickness = .045
    for side in (-1, 1):
        cylinder(name + " rolled edge",
                 (start[0], start[1] + side * half_width, start[2] + rise),
                 (stop[0], stop[1] + side * half_width, stop[2] + rise), .026, mat)
    return obj


def mats():
    return {
        "orange": surface("Industrial amber enamel", (.77, .249, .045), .33, .33),
        "white": surface("Warm off-white paint", (.77, .69, .54), .25, .30),
        "steel": surface("Brushed steel", (.34, .45, .52), .75, .31),
        "dark": surface("Dark teal chassis", (.028, .080, .10), .45, .37),
        "rubber": surface("Tyre rubber", (.015, .021, .025), .05, .57),
        "glass": surface("Smoked blue windscreen", (.035, .123, .16), .56, .16),
        "red": surface("Red reflectors", (.61, .043, .021), .23, .32),
        "blade": surface("Blue steel blade face", (.068, .31, .36), .45, .27),
        "marked_blade": surface("Ochre steel blade face", (.54, .25, .065), .27, .34),
        "cut": surface("Bright cut edge", (.78, .43, .13), .55, .26),
        "load": surface("Wet aggregate", (.38, .355, .305), .04, .64,
                        grain=(8, 8, 8), grain_colors=((.16, .151, .132), (.61, .565, .495)), bump=.075),
        "tracer": surface("Light aggregate tracer", (.73, .55, .32), .07, .52),
        "tracer_accent": surface("Ochre tracing aggregate", (.95, .51, .075), .04, .57),
        "ground": surface("Construction pad", (.132, .183, .183), .06, .78,
                          grain=(2, 2, 2), grain_colors=((.095, .137, .145), (.23, .27, .25)), bump=.042),
        "timber": surface("Formwork", (.27, .17, .092), .05, .61),
        "mark": surface("Painted fiducial", (.66, .67, .62), .15, .48),
        "active": surface("Orange pick-out", (.96, .28, .038), .14, .28),
    }


def truck(mat, visible=True):
    box("Chassis", (-.75, 0, 1.03), (7.94, 1.33, .30), mat["dark"], .09)
    for side in (-1, 1):
        box("Ladder frame", (-.77, side * .53, 1.29), (7.73, .14, .28), mat["dark"])
    for x in (-4.03, 1.24, 2.30):
        cylinder("Live axle", (x, -1.16, .54), (x, 1.16, .54), .11, mat["dark"])
        for side in (-1, 1):
            y = side * 1.03
            cylinder("Tyre", (x, y - .23, .54), (x, y + .23, .54), .54, mat["rubber"])
            for ring in (-.15, -.05, .05, .15):
                cylinder("Tyre tread", (x, y + ring - .012, .54), (x, y + ring + .012, .54),
                         .546, mat["dark"], sides=48)
            cylinder("Silver wheel rim", (x, y, .54), (x, y + side * .245, .54), .32, mat["steel"])
            cylinder("Wheel hub", (x, y, .54), (x, y + side * .274, .54), .13, mat["dark"])
            for index in range(6):
                angle = tau * index / 6
                point = (x + .225 * sin(angle), y + side * .247, .54 + .225 * cos(angle))
                cylinder("Hub bolt", point, (point[0], point[1] + side * .019, point[2]), .029, mat["dark"], sides=8)
        if x > 0:
            box("Rear fender", (x, 0, 1.14), (1.0, 2.55, .16), mat["dark"], .04)
    for side in (-1, 1):
        cylinder("Discharge frame upright", (2.77, side * .51, 1.20),
                 (3.06, side * .54, 3.12), .09, mat["dark"])
        cylinder("Rear triangulation", (1.9, side * .53, 1.23), (2.86, side * .53, 2.70), .075, mat["steel"])
        box("Rear light", (3.26, side * .73, 1.04), (.065, .28, .1), mat["red"])
    box("Rear impact beam", (3.18, 0, .83), (.19, 2.05, .18), mat["dark"])
    box("Mixer drive housing", (-2.56, 0, 2.05), (.38, .85, 1.10), mat["steel"], .09)
    if visible:
        box("Cab", (-3.93, 0, 2.22), (1.67, 2.05, 1.97), mat["orange"], .20)
        box("Cab roof", (-3.83, 0, 3.20), (1.50, 2.08, .16), mat["white"], .10)
        box("Cab dark windscreen frame", (-4.78, 0, 2.70), (.11, 1.84, .66), mat["dark"], .09)
        box("Windscreen", (-4.84, 0, 2.72), (.055, 1.66, .53), mat["glass"], .07)
        box("Radiator grille", (-4.81, 0, 1.73), (.10, 1.65, .56), mat["dark"], .05)
        for index in range(4):
            box("Grille rib", (-4.88, 0, 1.51 + index * .15), (.05, 1.32, .026), mat["steel"], .012)
        for side in (-1, 1):
            box("Cab side window", (-4.03, side * 1.035, 2.69), (1.08, .059, .52), mat["glass"], .10)
            box("Cab recessed step", (-3.59, side * .95, 1.10), (.77, .37, .17), mat["steel"], .045)
            box("Door handle", (-3.55, side * 1.075, 2.14), (.21, .04, .053), mat["dark"], .015)
            box("Mirror", (-4.67, side * 1.26, 2.70), (.10, .28, .23), mat["dark"])
            box("Headlamp", (-4.88, side * .79, 1.44), (.051, .27, .17), mat["white"])
        box("Front bumper", (-4.86, 0, 1.19), (.19, 2.0, .17), mat["dark"])
    chute("Fixed receiving chute", INLET, OUTLET, .44, .20, mat["orange"])
    for side in (-1, 1):
        cylinder("Chute support", (3.07, side * .32, 1.68), (4.04, side * .32 - .08, 1.75), .042, mat["steel"])
    hopper = ((3.07, 0, 3.04), (3.68, 0, 3.57))
    chute("Loading hopper trough", *hopper, .52, .29, mat["steel"])


def mixer(mat, cutaway, tail_view):
    axis = new_empty("Inclined mixer axis")
    axis.location.z = DRUM_Z
    axis.rotation_euler.y = -TILT
    rotor = new_empty("Mixer shell and blades")
    rotor.parent = axis
    if cutaway:
        begin, end = pi * .92, pi * 2.01
        section_profile = PROFILE
        if tail_view:
            seam = (.53, radius(.53))
            section_profile = (seam, *PROFILE[3:])
            sleeve = lathe("Forward drum exterior", ((-2.40, 0), *PROFILE[:3], seam),
                           0, tau, mat["orange"])
            sleeve.parent = rotor
            sleeve.modifiers.new("Wall thickness", "SOLIDIFY").thickness = .047
        shell = lathe("Sectioned far side of drum", section_profile, begin, end, mat["dark"])
        shell.parent = axis
        shell.modifiers.new("Wall thickness", "SOLIDIFY").thickness = .047
        for angle in (begin, end):
            for (x0, r0), (x1, r1) in zip(section_profile, section_profile[1:]):
                cylinder("Fixed cut edge", radial(x0, angle, r0), radial(x1, angle, r1),
                         .024, mat["cut"], to=axis)
    else:
        full_profile = ((-2.40, 0), *PROFILE)
        shell = lathe("Rotating steel drum", full_profile, 0, tau, mat["orange"])
        shell.parent = rotor
        shell.modifiers.new("Wall thickness", "SOLIDIFY").thickness = .045
        for x, width in ((-1.37, .17), (.58, .21), (1.8, .14)):
            profile = [(x - width + n * width * .2, radius(x - width + n * width * .2) + .019)
                       for n in range(11)]
            lathe("Ivory wrap", profile, 0, tau, mat["white"]).parent = rotor
        for clock in range(4):
            begin = clock * tau / 4 - 1.13
            lathe("Rotating paint stripe", ((-.59, radius(-.59) + .022),
                                             (.53, radius(.53) + .022)),
                  begin, begin + .25 + .13 * (clock % 2), mat["white"]).parent = rotor
    for x in (-2.18, .76, 2.8):
        ring = ((x - .06, radius(x) - .055), (x - .06, radius(x) + .056),
                (x + .06, radius(x) + .056), (x + .06, radius(x) - .055))
        rim = lathe("Stiffening ring", ring, begin if cutaway else 0, end if cutaway else tau,
                    mat["steel"])
        rim.parent = axis if cutaway else rotor
    for side in (-1, 1):
        center = world(.76, side * .845, -.91)
        cylinder("Support roller", center + Vector((-.12, 0, 0)), center + Vector((.12, 0, 0)),
                 .17, mat["steel"])
    for blade_index in (0, 1):
        points = []
        for step in range(151):
            x = -2.2 + 5.04 * step / 150
            thick = min(.41, radius(x) * .42)
            phi = PITCH * x + blade_index * pi
            points.extend((radial(x, phi, radius(x) + .006),
                           radial(x, phi + .09, radius(x) - thick)))
        faces = [(j, j + 2, j + 3, j + 1) for j in range(0, len(points) - 2, 2)]
        blade_material = mat["marked_blade"] if blade_index == 0 else mat["blade"]
        blade = mesh(f"Helical blade {blade_index + 1}", points, faces, blade_material, True)
        blade.parent = rotor
        blade.modifiers.new("Welded plate thickness", "SOLIDIFY").thickness = .052
        edge = []
        for step in range(151):
            x, y, z = points[2 * step + 1]
            r = radius(x) - min(.41, radius(x) * .42)
            phi = PITCH * x + blade_index * pi + .09
            edge.extend((radial(x, phi, r), radial(x, phi, r + .042)))
        mesh("Blade rim", edge, faces, blade_material, True).parent = rotor
    return rotor


def stone(name, mat, size, rng):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    obj = bpy.context.object
    obj.name = name
    for vertex in obj.data.vertices:
        vertex.co *= rng.uniform(.81, 1.16)
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    obj.scale = size
    return obj


def worksite(mat):
    box("Site ground", (0, 0, -.14), (200, 200, .25), mat["ground"], 0)
    for y in (1.52, 2.08, -1.78, -2.34):
        box("Cured slab joint", (0, y, -.011), (16, .022, .012), mat["dark"], 0)
    box("Form base", (5.25, -.21, .10), (1.55, 1.41, .18), mat["ground"])
    for side in (-1, 1):
        box("Screed form", (5.25, -.21 + side * .67, .23), (1.62, .08, .24), mat["timber"])
        box("Screed form", (5.25 + side * .78, -.21, .23), (.08, 1.41, .24), mat["timber"])
        for x in (4.53, 5.84):
            box("Form stake", (x, -.21 + side * .75, .20), (.09, .12, .39), mat["timber"])
    for index in range(4):
        start, stop = (4.59, -.65 + index * .29, .22), (5.94, -.65 + index * .29, .22)
        cylinder("Reinforcing bar", start, stop, .016, mat["dark"], sides=10)
        x = 4.69 + index * .36
        cylinder("Crossing reinforcing bar", (x, -.78, .235), (x, .37, .235), .016, mat["dark"], sides=10)
    for x in (-5.25, 3.8):
        box("Concrete lane curb", (x, 3.95, .14), (2.5, .32, .29), mat["steel"])


def outer_path(progress):
    mouth = world(2.9, 0, -.43)
    inlet, outlet = Vector(INLET), Vector(OUTLET)
    if progress < .16:
        s = progress / .16
        return mouth.lerp(inlet, s) + Vector((0, 0, .095 + .07 * s * (1 - s)))
    if progress < .84:
        return inlet.lerp(outlet, (progress - .16) / .68) + Vector((0, 0, .095))
    s = (progress - .84) / .16
    return outlet + Vector((.18 * s, 0, .095 - .59 * s ** 2))


def concrete_stream(material):
    lengths, width = 72, 12
    points = [(0., 0., 0.)] * ((lengths + 1) * width)
    faces = [(i * width + j, i * width + (j + 1) % width,
              (i + 1) * width + (j + 1) % width, (i + 1) * width + j)
             for i in range(lengths) for j in range(width)]
    stream = mesh("Continuous wet concrete stream", points, faces, material, True)

    def flow(t):
        for i in range(lengths + 1):
            s = i / lengths
            cx, cy, cz = outer_path(s)
            pulse = sin(40 * s - 8 * t)
            breadth = (.23 + .034 * pulse) * (1 - .49 * smooth((s - .83) / .12))
            cy += .040 * sin(16 * s - 4 * t)
            for j in range(width):
                a = j * tau / width
                crown = .093 + .022 * sin(73 * s - 13 * t + 3 * a)
                y = cy + breadth * sin(a)
                z = cz + crown * cos(a) + .036 * sin(a) ** 2
                x = cx - .14 * smooth((s - .83) / .11) * cos(a)
                stream.data.vertices[i * width + j].co = (x, y, z)
        stream.data.update()

    return flow


def rotation(shot, t, duration, angles):
    if shot == 0:
        return -SPEED * t
    if shot < 4:
        return angles[shot] + SPEED * t
    if shot == 4:
        stop, restart, ramp = 2.0, 3.12, 2.0
        a = min(t, stop)
        arrive = SPEED * (a - a ** 2 / (2 * stop))
        b = max(0., t - restart)
        c = min(b, ramp)
        reverse = SPEED * (c ** 2 / (2 * ramp) + max(0., b - ramp))
        return angles[shot] + arrive - reverse
    return angles[shot] - SPEED * t


def build(shot, duration, angles, preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render_settings(scene, "BLENDER_EEVEE", 1920, 1080, 5 if preview else 8)
    scene.render.resolution_percentage = 50 if preview else 100
    scene.render.fps = 30
    studio_world(scene, (.38, .48, .57), .42)
    mat = mats()
    cutaway = shot != 0
    tail_view = shot == 5
    truck(mat)
    worksite(mat)
    rotor = mixer(mat, cutaway, tail_view)
    rng = Random(129)
    spill = []
    bed = []
    tracked = []
    stream = None
    if not cutaway or tail_view:
        stream = concrete_stream(mat["load"])
        for i in range(27):
            size = tuple(rng.uniform(*bounds) for bounds in ((.045, .11), (.041, .095), (.025, .065)))
            spill.append((stone("Concrete moving along fixed chute", mat["load"], size, rng), rng.uniform(-.15, .14)))
        for i in range(22):
            grain = stone("Concrete already in form", mat["load"], (.16, .13, .08), rng)
            grain.location = (5.12 + rng.random() * .64, -.57 + rng.random() * .74, .24 + rng.random() * .04)
    if cutaway:
        # Use the same source distribution even where the external stream is present.
        rng = Random(129)
        for i in range(58):
            size = (rng.uniform(.155, .28), rng.uniform(.17, .30), rng.uniform(.12, .23))
            obj = stone("Wet concrete at bottom", mat["load"], size, rng)
            bed.append((obj, rng.uniform(-2.07, 2.43), rng.uniform(-.32, .34), rng.random()))
        for i in range(13):
            scale = (rng.uniform(.067, .14), rng.uniform(.061, .14), rng.uniform(.064, .095))
            material = mat["tracer_accent"] if i < 4 and shot >= 3 else mat["tracer"]
            tracked.append((stone("Representative lifted concrete", material, scale, rng),
                            rng.uniform(-.16, .16), rng.uniform(-.12, .12)))

    fiducials = []
    if shot in (3, 4):
        for x in (-1.5, -.55, .4, 1.35, 2.25):
            point = world(x, -.72, -radius(x) + .15)
            rod = cylinder("Fixed axial reference", point + Vector((0, -.13, 0)), point,
                           .048, mat["mark"], sides=12)
            marker = stone("Moving contact highlight", mat["active"], (.15, .10, .09), rng)
            fiducials.append((x, rod, marker))

    target, location, scale = (
        ((.50, -.04, 1.68), (10.5, -15.9, 8.7), 11.10),
        ((.08, 0, 2.04), (5.0, -14.9, 6.7), 9.71),
        ((-.61, .07, 2.38), (5.3, -8.6, 5.2), 5.63),
        ((.23, .07, 2.18), (1.2, -13.8, 6.0), 7.30),
        ((.23, .07, 2.18), (1.2, -13.8, 6.0), 7.30),
        ((3.72, -.06, 1.76), (10.8, -11.6, 7.9), 6.60),
    )[shot]
    area(scene, "Daylight over cab", (-3, -4, 9), target, 2200, (8, 7), (1, .86, .69))
    area(scene, "Cool sky", (1, 5.5, 6), target, 2100, (7, 5), (.61, .82, 1))
    area(scene, "Fill on rear steel", (7, -5, 5), target, 1020, (6, 4), (.83, .94, 1))
    sun = bpy.data.lights.new("Site sunlight", "SUN")
    sun.energy, sun.angle = 1.8, .24
    sun_ob = bpy.data.objects.new("Site sunlight", sun)
    scene.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (.38, -.46, -.26)
    for light in bpy.data.lights:
        light.use_shadow = light.type == "SUN"
        light.use_shadow_jitter = False
    data = bpy.data.cameras.new("Mixer camera")
    data.type, data.ortho_scale = "ORTHO", scale
    camera = bpy.data.objects.new("Mixer camera", data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    def pose(t):
        f = clamp(t / duration)
        phi = rotation(shot, t, duration, angles)
        rotor.rotation_euler.x = phi
        aim, cam = Vector(target), Vector(location)
        if shot == 4:
            follow = smooth((t - duration * .48) / (duration * .38))
            aim.x += 1.23 * follow
            data.ortho_scale = scale - 1.39 * follow
        if shot in (0, 1, 2, 5):
            travel = smooth(f)
            cam.x += (.92, .30, -.58, 0, 0, -2.2)[shot] * travel
            aim.x += (.39, .06, -.29, 0, 0, -.69)[shot] * travel
            data.ortho_scale = scale + (-.58, -.37, -.54, 0, 0, 3.75)[shot] * travel
        camera.location = cam
        camera.rotation_euler = (aim - cam).to_track_quat("-Z", "Y").to_euler()

        if stream:
            stream(t)
        for i, (obj, offset) in enumerate(spill):
            progress = (i / len(spill) + .32 * t) % 1
            point = outer_path(progress)
            point.y += offset * (.5 + .5 * smooth(5 * progress))
            point.z += .055 + .027 * sin(i)
            obj.location = point
            obj.rotation_euler = (.33 * t + i, i, -.3 * t)
        for obj, start, sideways, seed in bed:
            motion = .12 * sin(phi + seed * pi)
            x = start + motion
            r = radius(x)
            obj.location = world(x, sideways, -r + .147 + .073 * (1 + sin(3 * phi + seed * tau)))
            obj.rotation_euler.x = .4 * sin(phi + seed * tau)
        for obj, axial, lateral in tracked:
            x = -.60 - .62 * smooth(f)
            if shot == 3:
                x = 1.63 - 2.63 * smooth(f)
            if shot == 4:
                progress = smooth((t - 3.12) / max(.2, duration - 3.5))
                x = -1.0 - .17 * smooth(t / 2.0) + 3.95 * progress
            if tail_view:
                x = 2.78
            x = min(x + axial, 2.84)
            direction = 1.
            if shot == 4:
                direction -= 2. * smooth((t - 2.) / 3.12)
            if tail_view:
                direction = -1.
            phase = (phi + PITCH * x) % pi / pi
            rising = phase * direction + (1. - direction) / 2.
            lift = 1.16 * max(0., min(rising / .50, (1. - rising) / .50))
            r = radius(x) - .155 + lateral * .43
            point = world(*radial(x, pi + direction * (lift + lateral), r))
            if tail_view:
                # Bridge the cut from the outlet tracer to the actual stream, then let it join the pour.
                travel = max(0., t - .18 - (axial + .16))
                downstream = clamp((travel - .68) / 3.50)
                stream_point = outer_path(downstream) + Vector((0, lateral, .065))
                point = point.lerp(stream_point, smooth(travel / .68))
                obj.hide_render = downstream >= 1.
            obj.location = point
            obj.rotation_euler.x = .62 * phi + 6 * axial
        for x, rod, marker in fiducials:
            angle = (PITCH * x + phi) % tau - pi
            active = abs(angle) < .25
            rod.data.materials[0] = mat["active"] if active else mat["mark"]
            rod.scale.x = rod.scale.y = 1.55 if active else 1.
            marker.hide_render = not active
            marker.location = world(*radial(x, pi + angle, radius(x) - .25))
    pose(0)
    return scene, pose, rotor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample", type=float)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    counts = json.loads(Path(__file__).with_name("shot-lengths.json").read_text())
    count = json.loads(args.timing.read_text())[args.shot]
    if count != counts[args.shot]:
        raise ValueError("Scene frame count differs from the joint edit")
    lengths = [frames / 30 for frames in counts]
    angles = [0., -.37]
    for index in (1, 2, 3, 4):
        angles.append(rotation(index, lengths[index], lengths[index], angles))
    scene, pose, rotor = build(args.shot, lengths[args.shot], angles, args.preview or args.sample is not None)
    if check := globals().get("check_mechanics"):
        def measure(graph):
            transform = rotor.evaluated_get(graph).matrix_world
            return {"drum_up_y": transform[1][2], "drum_up_z": transform[2][2]}

        def model(_graph):
            if any(scene.objects[f"Helical blade {index}"].parent != rotor for index in (1, 2)):
                raise ValueError("Both blades must be mounted to the rotating assembly")

        if check(scene, pose, count, measure, model=model):
            return
    frames = range(0, count, 4 if args.preview else 1)
    if args.sample is not None:
        frames = (min(count - 1, round(args.sample * 30)),)
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True, exist_ok=True)
    for frame in frames:
        path = directory / f"{frame:05d}.jpg"
        if path.is_file():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
