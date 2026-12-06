"""Original kitchen, period context and kettle cutaways."""
import argparse
import json
from math import cos, exp, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
shapes = runpy.run_path(str(HERE.parent / "quarter-turn-faucet/scene.py"))
block, cylinder, ease, group, look, material, pipe, ring, setup, surface = (
    shapes[name] for name in (
        "block", "cylinder", "ease", "group", "look", "material", "pipe", "ring", "setup", "surface"
    )
)
DUCT = ((1.14, -.05, 2.52), (1.28, -.05, 2.52), (1.32, -.05, 2.40),
        (1.26, -.05, 1.1), (1.14, -.05, .44), (1.10, -.05, .30))


def palette():
    finishes = {
        "ivory": ((.63, .59, .51), .025, .28),
        "tan": ((.36, .17, .063), .03, .53),
        "wood": ((.19, .072, .024), .05, .42),
        "clay": ((.44, .15, .063), .06, .4),
        "wall": ((.055, .15, .145), .02, .55),
        "tile": ((.034, .12, .106), .06, .34),
        "steel": ((.59, .65, .67), .77, .31),
        "silver": ((.75, .76, .71), .88, .21),
        "black": ((.019, .025, .03), .08, .33),
        "graphite": ((.062, .072, .085), .27, .42),
        "brass": ((.57, .31, .095), .73, .32),
        "copper": ((.66, .224, .08), .65, .29),
        "water": ((.055, .30, .39), .39, .18),
        "cool": ((.11, .49, .72), .45, .32),
        "foam": ((.62, .82, .83), .11, .36),
        "steam": ((.40, .83, .93), .04, .28),
        "tea": ((.44, .19, .058), .24, .22),
        "hot": ((.89, .26, .037), .12, .38),
        "lamp": ((1, .094, .004), .03, .25),
        "unlit lens": ((.091, .032, .019), .04, .31),
        "steam tracer": ((.021, .52, .69), .02, .31),
    }
    return {name: material(name, color, metal, rough, 4.5 if name == "lamp" else .85 if name in {"steam", "steam tracer"} else 0)
            for name, (color, metal, rough) in finishes.items()}


def camera(cam, target, offset, width):
    cam.location = Vector(target) + Vector(offset)
    look(cam, target)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width


def light(name, at, target, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.shape, data.size = energy, color, "DISK", size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = at
    look(obj, target)


def orb(name, at, size, finish, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8)
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.location, obj.scale = at, size
    obj.data.materials.append(finish)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def annulus(name, inner, outer, bottom, top, finish, parent=None, **kwargs):
    return ring(name, ((inner, bottom), (outer, bottom), (outer, top), (inner, top)),
                finish, parent, **kwargs)


def screw(name, xyz, mats, parent):
    stem = group(name, xyz, parent)
    cylinder("Pan head", .078, .043, 0, mats["steel"], stem, sides=24, edge=.009)
    for direction in (0, pi/2):
        slot = block("Cross recess", (0, 0, .0215), (.087, .014, .003), mats["graphite"], stem, edge=.001)
        slot.rotation_euler.z = direction


def stamp(name, body, at, size, finish, parent=None):
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.size, data.align_x, data.align_y = body, size, "CENTER", "CENTER"
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent, obj.location = parent, at
    obj.data.materials.append(finish)
    return obj


def cup(m, x, y):
    root = group("Tea cup", (x, y, .04))
    ring("Glazed stoneware", ((0, .04), (.41, .04), (.49, .65), (.43, .66),
                              (.35, .12), (0, .12)), m["clay"], root)
    handle = [( .46+.25*sin(t*pi/12), 0, .33+.23*cos(t*pi/12)) for t in range(13)]
    pipe("Cup handle", handle, .058, m["clay"], root)
    annulus("Glazed lip", .435, .493, .609, .658, m["ivory"], root, sides=64)
    return root


def wall(m, period=False):
    block("Counter", (0, 0, -.18), (14, 8, .36), m["wood"] if period else m["tan"], edge=.06)
    block("Wall", (0, 3.62, 2.8), (15, .25, 6), m["ivory"] if period else m["wall"])
    for row in range(3):
        for col in range(-5, 6):
            block("Glazed backsplash", (col*1.3+(row%2)*.65, 3.44, .38+row*.69),
                  (1.27, .09, .658), m["ivory"] if period else m["tile"], edge=.019)
    light("Kitchen window", (-4, -1, 6.5), (0, 0, 1), 1750, (1, .82, .64), 5.2)
    light("Wall bounce", (4, 1.5, 4.1), (0, 0, .6), 800, (.70, .85, 1), 4)


def stage(m, finish="graphite"):
    block("Sweep", (0, 0, -.22), (30, 30, .30), m[finish], edge=0)
    light("Specular strip", (-4, .5, 5.0), (0, 0, 1), 1800, (.83, .92, 1), 3.2)


def mesh_spout(m, root, section=False):
    """Tapered pouring lip with rolled outer and inner walls."""
    vertices = []
    for x, width, bottom, top in ((-1.13, .46, 1.86, 2.70), (-1.48, .35, 2.19, 2.73),
                                  (-1.89, .25, 2.63, 2.80)):
        vertices.extend(((x, -width, top), (x, -width*.69, bottom),
                         (x, width*.69, bottom), (x, width, top),
                         (x, width*.83, top), (x, width*.55, bottom+.072),
                         (x, -width*.55, bottom+.072), (x, -width*.83, top)))
    faces = [(8*i+j, 8*i+(j+1)%8, 8*(i+1)+(j+1)%8, 8*(i+1)+j)
             for i in range(2) for j in range(8)]
    surface("Moulded pouring lip", vertices, faces, m["ivory"], root, smooth=True)
    if not section:
        pipe("Rounded lip edge", [vertices[i] for i in (16, 17, 18, 19)], .035, m["ivory"], root)


def bubbles(m, parent, height, radius, add_surface=True):
    if add_surface:
        cylinder("Water surface", radius, .016, height, m["water"], parent, sides=64, edge=0)
    points = []
    for index in range(25):
        angle = index*2.399963
        distance = radius*(.2+.74*((index*17 % 29)/29))
        points.append((distance*cos(angle), distance*sin(angle)))
    wave = [orb(f"Surface bubble {i}", (x, y, height), (.04,)*3, m["foam"], parent)
            for i, (x, y) in enumerate(points)]

    def pose(t, strength):
        for i, obj in enumerate(wave):
            phase = (t*(1.1 + i/90) + i*.137) % 1
            radius = (.035 + (i%5)*.011)*sin(pi*phase)*strength
            obj.scale = (radius, radius, radius*(.35+.65*phase))
            obj.location.z = height + .08*phase
    return pose


def vapor(name, at, parent=None):
    """Soft crossed sheets, with tapered alpha and a time-shifted noise texture."""
    root = group(name, at, parent)
    finish = bpy.data.materials.new(name)
    finish.use_nodes = True
    finish.surface_render_method = "BLENDED"
    nodes, links = finish.node_tree.nodes, finish.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    transparent, diffuse, blend = (nodes.new(kind) for kind in
        ("ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeMixShader"))
    diffuse.inputs[0].default_value = (.78, .86, .90, 1)
    diffuse.inputs[1].default_value = 1.32
    strength = nodes.new("ShaderNodeValue")
    tex = nodes.new("ShaderNodeTexCoord")
    shift = nodes.new("ShaderNodeVectorMath")
    shift.operation = "ADD"
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.6
    noise.inputs["Detail"].default_value = 3.2
    sep = nodes.new("ShaderNodeSeparateXYZ")
    remap = nodes.new("ShaderNodeMath")
    remap.operation = "PINGPONG"
    remap.inputs[1].default_value = .5
    spread = nodes.new("ShaderNodeMath")
    spread.operation = "MULTIPLY"
    spread.inputs[1].default_value = 2
    fade = nodes.new("ShaderNodeMath")
    fade.operation = "SUBTRACT"
    fade.inputs[0].default_value = 1
    fades = nodes.new("ShaderNodeMath")
    fades.operation = "MULTIPLY"
    haze = nodes.new("ShaderNodeMath")
    haze.operation = "MULTIPLY"
    alpha = nodes.new("ShaderNodeMath")
    alpha.operation = "MULTIPLY"
    for a, b in ((tex.outputs["UV"], sep.inputs[0]), (tex.outputs["UV"], shift.inputs[0]),
                 (shift.outputs[0], noise.inputs["Vector"]), (sep.outputs[0], remap.inputs[0]),
                 (remap.outputs[0], spread.inputs[0]), (sep.outputs[1], fade.inputs[1]),
                 (spread.outputs[0], fades.inputs[0]), (fade.outputs[0], fades.inputs[1]),
                 (fades.outputs[0], haze.inputs[0]), (noise.outputs["Fac"], haze.inputs[1]),
                 (haze.outputs[0], alpha.inputs[0]), (strength.outputs[0], alpha.inputs[1]),
                 (alpha.outputs[0], blend.inputs[0]), (transparent.outputs[0], blend.inputs[1]),
                 (diffuse.outputs[0], blend.inputs[2]), (blend.outputs[0], out.inputs[0])):
        links.new(a, b)
    for index in range(3):
        positions, uvs = [], []
        for i in range(8):
            h = i/7
            width = .045+.49*h
            drift = -.15*h+.09*sin(h*pi)
            positions.extend(((drift-width, 0, 1.65*h), (drift+width, 0, 1.65*h)))
            uvs.extend(((0, h), (1, h)))
        sheet = surface("Steam density sheet", positions,
                        [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(7)], finish, root)
        sheet.rotation_euler.z = index*pi/3
        uv = sheet.data.uv_layers.new()
        for loop in sheet.data.loops:
            uv.data[loop.index].uv = uvs[loop.vertex_index]

    def pose(t, opacity):
        strength.outputs[0].default_value = opacity*1.34
        shift.inputs[1].default_value = (.18*sin(t*1.6), -t*.48, 0)
    return pose


def kettle(m, at=(0, 0, 0), *, section=False, show_water=True, parent=None):
    root = group("Cordless kettle jug", at, parent)
    case = ((1.17, .25), (1.36, .27), (1.46, .58), (1.43, 1.89),
            (1.38, 2.55), (1.31, 2.70), (1.19, 2.70), (1.23, 2.52),
            (1.26, 1.86), (1.29, .61), (1.23, .46), (1.17, .42))
    sweep = dict(start=0, end=pi, sides=56) if section else dict(sides=80)
    ring("Injection moulded shell with inner wall", case, m["ivory"], root, **sweep)
    annulus("Base gasket", 1.18, 1.405, .24, .345, m["graphite"], root, **sweep)
    cylinder("Concealed heating floor", 1.22, .135, .57, m["steel"], root, sides=64)
    mesh_spout(m, root, section)
    handle_points = [(1.23, .05, 2.52), (1.77, .05, 2.48), (2.03, .05, 2.12),
                     (2.09, .05, 1.35), (1.93, .05, .72), (1.66, .05, .42), (1.32, .05, .38)]
    pipe("Moulded loop handle", handle_points, .18, m["ivory"], root, bezier=True)
    pipe("Textured inner grip", [(1.88, .048, 2.19), (1.95, .048, 1.72),
                                (1.96, .048, 1.30), (1.81, .048, .80)],
         .096, m["graphite"], root, bezier=True)
    for z in (.98, 1.10, 1.22, 1.34, 1.46, 1.58, 1.70):
        pipe("Grip rib", [(1.846, -.024, z), (1.86, .05, z), (1.846, .124, z)],
             .013, m["black"], root, bezier=True)
    ring("Hinged lid", ((0, 2.68), (1.29, 2.68), (1.33, 2.73), (1.15, 2.84),
                         (.46, 2.89), (0, 2.89)), m["ivory"], root, **sweep)
    if not section:
        block("Lid release", (.45, 0, 2.89), (.45, .43, .085), m["graphite"], root, edge=.07)
    rocker = block("Power rocker", (1.53, -.075, .30), (.45, .29, .108), m["graphite"], root, edge=.05)
    lens = orb("Amber window", (1.64, -.197, .342), (.138, .045, .055), m["lamp"], root)
    if section:
        water_source = group("Water cutaway", (0, -.02, 0), root)
        if show_water:
            ring("Water volume half section", ((0, .648), (1.19, .648),
                     (1.23, 1.66), (0, 1.66)), m["water"], water_source, **sweep)
        bubble_pose = bubbles(m, water_source, 1.67, .96, add_surface=False) if show_water else None
    else:
        # A recessed viewing window and printed fill marks on the front wall.
        block("Water window bezel", (.38, -1.412, 1.46), (.39, .10, 1.31), m["graphite"], root, edge=.06)
        block("Translucent water gauge", (.38, -1.471, 1.46), (.28, .035, 1.19), m["water"], root, edge=.041)
        block("Water height", (.38, -1.492, 1.19), (.248, .006, .59), m["cool"], root, edge=.02)
        for z in (.99, 1.28, 1.57, 1.87):
            block("Water gauge tick", (.43, -1.495, z), (.129, .008, .015), m["ivory"], root, edge=.004)
        bubble_pose = None
    return root, rocker, lens, bubble_pose


def modern_base(m, at=(0, 0, 0)):
    base = group("Corded 360 degree base", at)
    cylinder("Backing plate", 1.37, .20, .115, m["graphite"], base, sides=80)
    annulus("Recess for corded coupler", .12, .39, .204, .255, m["black"], base, sides=48)
    pipe("Power lead", ((.6, 1.1, .10), (1.25, 1.94, .08), (2.25, 2.40, .07),
                        (3.1, 2.90, .09), (3.15, 3.28, .5)), .043, m["black"], base, bezier=True)


def kitchen(m, cam, speech, question=False, end=False):
    wall(m)
    modern_base(m)
    root, rocker, lamp, _ = kettle(m)
    cup_root = cup(m, -3.18 if end else -2.46, -.34)
    tea = cylinder("Tea rising in cup", .38, .012, .31, m["tea"], cup_root, sides=64, edge=0)
    kettle_steam = vapor("Steam at spout", (-1.79, 0, 2.81), root)
    cup_steam = vapor("Steam over tea", (0, 0, .61), cup_root)
    folded = block("Folded tea towel", (-3.11, .45, .027), (1.29,.91,.07),
                   m["ivory"], edge=.06)
    folded.rotation_euler.z = -.18
    for row in range(4):
        seam = block("Woven towel stripe", (-3.12, .12+row*.115, .070), (1.27,.019,.008),
                     m["wall"], edge=.002)
        seam.rotation_euler.z = -.18
    block("Tea board", (-2.52, .04, .045), (2.18, 1.4, .088), m["clay"], edge=.12)
    tin = group("Tea tin", (-2.83, 1.03, .11))
    cylinder("Tea tin body", .35, .83, .42, m["tile"], tin)
    cylinder("Tea tin lid", .366, .102, .856, m["brass"], tin)
    text = stamp("Tin label", "TEA", (0, -.356, .45), .19, m["ivory"], tin)
    text.rotation_euler.x = pi/2
    block("Wall socket", (3.15, 3.355, .64), (.68, .065, .41), m["ivory"], edge=.04)
    pipe("Plug grip", ((3.15, 3.31, .50), (3.15, 3.31, .62)), .096, m["graphite"])
    stream = pipe("Pour into the cup", ((-1.57, -.10, 2.76), (-2.22, -.26, 1.68),
                                       (-2.90, -.34, .41)), .052, m["water"], bezier=True)

    def pose(t, duration):
        close = question or end
        camera(cam, (-.45 if end else .07, .08, 1.88 if not question else 1.49),
               (3.2, -8.8, 3.3) if not question else (1.16, -8.8, 2.85),
               (7.3 if end else 7.0) if not question else 5.7)
        cutoff = (t >= 1.23) or close
        rocker.rotation_euler.y = -.20 if cutoff else .09
        lamp.data.materials[0] = m["unlit lens"] if cutoff else m["lamp"]
        kettle_steam(t, .73*exp(-max(0, t-1.22)/2.1) if not close else .36*exp(-t/.95))
        pour_start = duration - 5.1
        lift = (ease(t, pour_start-.70, pour_start+.1)
                * (1-ease(t, duration-.88, duration-.23))) if end else 0
        tilt = ease(t, pour_start, pour_start+.9) * (1-ease(t, duration-1.60, duration-.98)) if end else 0
        root.location = (.30*lift, 0, .53*lift)
        root.rotation_euler.y = -.61*tilt
        tip = root.location + root.rotation_euler.to_matrix() @ Vector((-1.87, 0, 2.79))
        stream.hide_render = not (end and tilt > .83)
        if not stream.hide_render:
            spline = stream.data.splines[0]
            target = Vector((-3.18, -.34, .45))
            for point, location in zip(spline.bezier_points, (tip, tip.lerp(target, .35), target), strict=True):
                point.co = location
        tea.hide_render = not end or t < pour_start+.95
        tea.location.z = .065 + .24*ease(t, pour_start+.95, duration-1.05)
        cup_steam(t, .47*ease(t, pour_start+1, duration-1.4) if end else 0)
    return pose


def round_kettle(m, x, electric):
    root = group("K1-era electric kettle" if electric else "Stovetop kettle", (x, .16, .09 if electric else .38))
    profile = ((0, .12), (.91, .12), (1.10, .32), (1.16, .71), (1.10, 1.03),
               (.77, 1.35), (.49, 1.43), (0, 1.43))
    ring("Polished spun vessel", profile, m["silver"], root)
    cylinder("Lid", .51, .074, 1.44, m["silver"], root)
    cylinder("Phenolic lid knob", .16, .12, 1.53, m["black"], root, sides=32)
    arc = [(1.05*cos(t*pi/18), .01, .96+1.30*sin(t*pi/18)) for t in range(19)]
    pipe("Bakelite carry bow", arc, .106, m["black"], root)
    pipe("Raised spout", ((-.77, 0, .60), (-1.06, 0, .75), (-1.36, 0, .99),
                         (-1.55, 0, 1.27), (-1.68, 0, 1.49)), .16, m["silver"], root, bezier=True)
    collar = group("Spout rim", (-1.68, 0, 1.48), root)
    collar.rotation_euler.y = -.56
    annulus("Rolled spout edge", .123, .174, -.035, .03, m["silver"], collar, sides=36)
    cylinder("Dark spout interior", .125, .004, -.034, m["black"], collar, sides=36, edge=0)
    for side in (-1, 1):
        orb("Handle mount", (side*.97, 0, 1.00), (.19, .18, .19), m["steel"], root)
    if electric:
        block("Cord socket", (.89, .109, .31), (.45, .43, .30), m["black"], root, edge=.08)
        pipe("Insulated cord", ((1.08, .12, .30), (1.44, .51, .098), (1.8, .94, .08), (2.26, 2.17, .16)),
             .046, m["black"], root, bezier=True)
        return root, orb("Switch indicator", (.93, -.20, .38), (.10, .08, .084), m["lamp"], root)
    return root, None


def history(m, cam, speech):
    wall(m, period=True)
    old, _ = round_kettle(m, -2.46, False)
    automatic, lamp = round_kettle(m, 1.84, True)
    block("Enamel tabletop stove", (-2.42, .18, .19), (3.12, 2.47, .36), m["ivory"], edge=.09)
    stove = group("Cast iron grate", (-2.46, .16, .39))
    annulus("Cast iron ring", .78, 1.12, -.044, .034, m["black"], stove, sides=56)
    for i in range(6):
        tooth = group("Grate spoke", parent=stove)
        tooth.rotation_euler.z = i*tau/6
        block("Spoke", (.98, 0, .005), (.48, .10, .094), m["black"], tooth, edge=.012)
    dial = group("Manual gas control", (-1.85, -1.08, .21))
    dial.rotation_euler.x = pi/2
    wheel = cylinder("Knob", .13, .094, 0, m["black"], dial, sides=32)
    block("Knob index", (0, .074, .05), (.019, .085, .004), m["ivory"], wheel, edge=0)
    cup(m, .14, -.76)
    plume_a = vapor("Stovetop kettle steam", (-1.65, 0, 1.53), old)
    plume_b = vapor("Electric kettle steam", (-1.65, 0, 1.53), automatic)

    def pose(t, duration):
        move = ease(t, speech[1]-.25, speech[1]+1.2)
        camera(cam, (-1.0+1.77*move, .05, 1.34), (.62, -9, 3.4), 8.6-1.65*move)
        wheel.rotation_euler.z = -1.23*ease(t, .95, 1.48)
        cut = speech[1]+min(4.8, duration-speech[1]-1.0)
        lamp.data.materials[0] = m["clay"] if t >= cut else m["lamp"]
        plume_a(t, .58*(1-.85*ease(t, 1.36, 3.8)))
        plume_b(t, .58*(1-.79*ease(t, cut, cut+2)))
    return pose


def duct_scene(m, cam, speech):
    stage(m)
    root, _, _, liquid = kettle(m, section=True)
    # Two partial shell walls leave the passage open to the camera.
    pipe("Steam passage rear wall", [(x, y+.072, z) for x, y, z in DUCT], .073,
         m["steel"], root, bezier=False)
    pipe("Steam passage cut lip", [(x+.105, y-.01, z) for x, y, z in DUCT], .030,
         m["graphite"], root)
    mouth = group("Lid steam takeoff", DUCT[0], root)
    mouth.rotation_euler.y = pi/2
    annulus("Steam takeoff rim", .071, .12, -.025, .025, m["silver"], mouth, sides=36)
    sensor = group("Steam sensor seat", (1.10, -.05, .25), root)
    annulus("Sensor ring", .124, .199, -.048, .053, m["graphite"], sensor, sides=48)
    face = cylinder("Sensor face", .13, .027, .041, m["brass"], sensor, sides=40)
    for x in (.92, 1.28):
        screw("Sensor bracket fastener", (x, .05, .19), m, root)
    tracer = orb("Steam route leading point", DUCT[0], (.057, .057, .078), m["steam tracer"], root)
    points = [Vector(point) for point in DUCT]
    lengths = [(end-start).length for start, end in zip(points, points[1:])]
    distance = sum(lengths)

    def on_path(progress):
        remaining = progress*distance
        for index, length in enumerate(lengths):
            if remaining <= length:
                return points[index].lerp(points[index+1], remaining/length)
            remaining -= length
        return points[-1]

    trail = [orb("Flow trail", DUCT[0], (.037, .037, .065), m["steam tracer"], root) for _ in range(9)]

    def pose(t, duration):
        arrival = speech[1]+2.85
        progress = ease(t, speech[1]+.36, arrival)
        tracer.location = on_path(progress)
        tracer.hide_render = t < speech[1]+.30
        face.data.materials[0] = m["steam tracer"] if progress >= 1 else m["brass"]
        for index, item in enumerate(trail):
            delay = (index+1)*.045
            item.location = on_path(max(0, progress-delay))
            item.hide_render = progress < delay
        liquid(t, .44+.56*ease(t, speech[1]-.3, speech[1]+.9))
        close = ease(t, speech[1]+1.25, arrival+.45)
        camera(cam, (.10+.79*close, 0, 1.43-.70*close), (.42,-8,2.2-1.22*close), 6.05-2.32*close)
    return pose


def strip_mesh(m, name, root, y, z, finish, bonded):
    segments = 32
    thickness, width = .11, .34
    vertices = [(i/segments, y+dy, z+dz) for i in range(segments+1)
                for dy,dz in ((-width/2,-thickness/2),(width/2,-thickness/2),
                              (width/2,thickness/2),(-width/2,thickness/2))]
    faces = [(4*i+j, 4*i+(j+1)%4, 4*(i+1)+(j+1)%4, 4*(i+1)+j)
             for i in range(segments) for j in range(4)]
    faces += [(3,2,1,0), tuple(range(4*segments, 4*(segments+1)))]
    obj = surface(name, vertices, faces, m[finish], root)
    obj.shape_key_add(name="Cold")
    hot = obj.shape_key_add(name="Heated")
    for index, vertex in enumerate(obj.data.vertices):
        u, y, zp = vertex.co
        gauge = zp-z
        obj.data.shape_keys.key_blocks[0].data[index].co = (-1.94 + u*3.44, y, zp)
        if bonded:
            # Two neutral surfaces share a center of curvature and the same angle.
            theta = 1.19*u
            radius = 2.89+z+gauge
            hot.data[index].co = (-1.94+radius*sin(theta), y, radius*cos(theta)-2.89)
        else:
            stretch = .62 if finish == "copper" else .14
            hot.data[index].co = (-1.94 + u*(3.44+stretch), y, zp)
    return hot


def thermal_strips(m, cam, speech):
    stage(m, "wall")
    root = group("Expansion bench", (0, 0, 1.7))
    free = group("Two metal strips with common datum", parent=root)
    pair = group("Bonded bimetal", parent=root)
    separate = (
        strip_mesh(m, "High expansion layer, free", free, 0, .37, "copper", False),
        strip_mesh(m, "Low expansion layer, free", free, 0, -.36, "silver", False),
    )
    attached = (
        strip_mesh(m, "High expansion layer, bonded", pair, 0, .055, "copper", True),
        strip_mesh(m, "Low expansion layer, bonded", pair, 0, -.055, "silver", True),
    )
    block("Left clamp", (-2.08, 0, -.01), (.39, .62, 1.16), m["graphite"], root)
    for x in (-1.94, 1.50):
        block("Cold length datum", (x, .21, 0), (.018, .020, 1.21), m["steam"], root, edge=0)

    def pose(t, duration):
        together = t >= speech[1]-.1
        for obj in free.children:
            obj.hide_render = together
        for obj in pair.children:
            obj.hide_render = not together
        heat = ease(t, speech[1]+1.05, speech[1]+3.) if together else ease(t, .50, 2.9)
        for key in (*separate, *attached):
            key.value = heat
        camera(cam, (.12, 0, 1.43 if together else 1.70), (.10,-7,2.1), 6.6)
    return pose


def disc_mesh(m, root, radius=.87):
    """A slotted bimetal blade with a fixed outside rim and a deforming tongue."""
    radial_steps, arc_steps = 6, 84
    vertices, faces = [], []
    for side in (-1, 1):
        for i in range(arc_steps):
            angle = tau*i/arc_steps
            grip = max(0, (cos(angle)-.35)/.65)
            inner = .64-.545*grip
            for j in range(radial_steps+1):
                r = radius*(inner+(1-inner)*j/radial_steps)
                vertices.append((r*cos(angle), r*sin(angle), side*.025))
    stride = radial_steps+1
    layer = arc_steps*stride
    for side in (0, layer):
        for i in range(arc_steps):
            this, nxt = side+i*stride, side+((i+1)%arc_steps)*stride
            for j in range(radial_steps):
                face = (this+j, nxt+j, nxt+j+1, this+j+1)
                faces.append(face if side else tuple(reversed(face)))
    for i in range(arc_steps):
        for j in (0, radial_steps):
            a, b = i*stride+j, ((i+1)%arc_steps)*stride+j
            face = (a, b, b+layer, a+layer)
            faces.append(tuple(reversed(face)) if j else face)
    obj = surface("Slotted bimetal rim", vertices, faces, m["brass"], root, smooth=True)
    # Tongue rises from the right side and keeps two clearance slots beside it.
    xs = (-.37, -.30, -.18, .03, .23, .43, .65)
    tongue = surface("Free tip of snap tongue",
        [(x, y, z) for x in xs for y,z in ((-.103,-.027),(.103,-.027),(.103,.027),(-.103,.027))],
        [(4*i+j, 4*i+(j+1)%4, 4*(i+1)+(j+1)%4, 4*(i+1)+j)
         for i in range(len(xs)-1) for j in range(4)] + [(3,2,1,0),(24,25,26,27)],
        m["brass"], root)
    for part in (obj, tongue):
        part.shape_key_add(name="Heater cold")
        hot = part.shape_key_add(name="Heater tripped")
        for i, vertex in enumerate(part.data.vertices):
            x,y,z = vertex.co
            flex = max(0, (.71-x)/1.08)*.22 if part == tongue else .077*max(0, 1-(x*x+y*y)/radius**2)
            part.data.shape_keys.key_blocks[0].data[i].co.z = z-flex
            hot.data[i].co.z = z+flex
    return obj, tongue


def module(m, at=(0,0,0)):
    root = group("Steam thermostat module", at)
    for x in (-.88, .88):
        block("Moulded thermostat frame", (x, .01, -.14), (.36, 2.04, .24),
              m["graphite"], root, edge=.11)
    for y in (-.86, .86):
        block("Moulded thermostat frame crossmember", (0, y, -.14), (1.58, .36, .24),
              m["graphite"], root, edge=.11)
    annulus("Cup rim in thermostat", .865, 1.014, -.047, .033, m["graphite"], root, sides=60)
    for x in (-.78,.76):
        for y in (-.73,.72):
            screw("Thermostat mounting cross screw", (x, y, .007), m, root)
    for y in (-.87,.87):
        block("Bimetal retention tab", (0,y,.049), (.24,.16,.16), m["black"], root, edge=.03)
    return root, disc_mesh(m, root)


def switch_pose(parts, state):
    for part in parts:
        part.data.shape_keys.key_blocks["Heater tripped"].value = state


def snap_time(t, timing):
    return .31 * ease(t, timing-1.15, timing) + .69 * ease(t, timing, timing+.18)


def snap_scene(m, cam, speech):
    stage(m)
    root, parts = module(m, (0, 0, .84))
    inlet = group("Aiming tube", (-1.46, .21, 1.20))
    inlet.rotation_euler.y = -.83
    annulus("Tube wall", .145, .223, -.74, .03, m["silver"], inlet, sides=48)
    heat = vapor("Warm wet air at the disc", (-1.09, .16, .88))
    camera(cam, (-.09, .04, .86), (1.65,-4.8,4.0), 4.3)

    def pose(t, duration):
        event = min(duration-.70, .77*duration)
        switch_pose(parts, snap_time(t, event))
        heat(t, .55*ease(t, .6, event))
    return pose


def lid_scene(m, cam, speech):
    stage(m, "wood")
    root = group("Twist-off lid on a jar", (0,0,.1))
    ring("Jar body", ((0,0),(1.02,0),(1.08,.19),(1.07,.79),
                      (.87,.98),(.87,1.13),(.78,1.13),(.78,1.02),
                      (.95,.80),(.95,.22),(0,.22)), m["water"], root)
    annulus("Stiff metal skirt", .81,.95,1.03,1.20,m["clay"],root)
    for i in range(44):
        angle = i*tau/44
        obj = block("Knurled grip rib", (.947*cos(angle),.947*sin(angle),1.113),
                    (.043,.035,.107),m["clay"],root,edge=.007)
        obj.rotation_euler.z = angle
    center = ring("Spring cap panel", ((0,1.21),(.52,1.21),(.79,1.19),(.93,1.19),
                   (.93,1.224),(.80,1.223),(.51,1.255),(0,1.31)), m["clay"], root)
    center.shape_key_add(name="Raised center")
    lower = center.shape_key_add(name="Pressed center")
    for vertex in lower.data:
        radius = Vector((vertex.co.x,vertex.co.y)).length
        vertex.co.z -= max(0, (1-(radius/.82)**2))*.27
    probe = group("Pressing finger", (-.16, -.04, 1.60))
    orb("Fingertip", (0,0,0), (.30,.26,.32), m["ivory"], probe)
    pipe("Finger", ((0,0,.02),(.24,.02,.53),(.62,.02,.91)), .24, m["ivory"], probe, bezier=True)
    camera(cam, (.17,0,1.26), (2.17,-6.4,3.1), 4.75)

    def pose(t, duration):
        event = .67*duration
        flex = snap_time(t, event)
        lower.value = flex
        probe.location.z = 1.94-.33*ease(t, .20, event)-.07*ease(t,event,event+.11)
    return pose


def contact_scene(m, cam, speech):
    stage(m)
    root = group("Control module underside", (0, 0, .51))
    # The disc is mounted beside the coupler, in a pocket open to the steam passage.
    thermostat, parts = module(m, (-1.20, -.21, 1.09))
    thermostat.scale = (.80,)*3
    coupler = group("Concentric base coupler", (1.82, .52, .65), root)
    for a,b,z in ((.14,.21,0),(.27,.35,.04),(.43,.50,.08)):
        annulus("Coupler contact ring", a,b,z,z+.083,m["brass"],coupler,sides=48)
    for x, y in ((-1.8,.60),(.75,.83),(1.8,-.24)):
        screw("Backplate screw", (x,y,.27), m, root)
    ring("Trimmed aluminum heater plate", ((0,.15),(2.40,.15),(2.40,.27),(0,.27)),
         m["steel"], root, sides=80)
    coil = [(2.03*cos(a*tau/63),2.03*sin(a*tau/63),.30) for a in range(7,58)]
    pipe("Concealed U-shaped heating element sheath", coil,.086,m["silver"],root)
    for y in (-.62,.54):
        pipe("Insulated lead", ((.10,y,.12),(.73,y,.13),(1.23,y-.28,.25),(2.0,y-.16,.28)),
             .041,m["black"],root,bezier=True)
    # Section at the tongue. Its tip moves +Z, closing a small clearance before
    # lifting an insulating pushpiece. The switch contact stack is an explanatory reconstruction.
    pusher = block("Insulated pushpiece", (-1.49, -.21, 1.1821), (.22,.22,.091), m["ivory"],edge=.028)
    link = block("Reconstructed switch rocker", (-.85, -.19, 1.246), (1.40,.21,.09), m["graphite"],edge=.032)
    pivot = group("Contact carrier pivot", (-.20, -.20, 1.13))
    cylinder("Pivot head", .14,.105,0,m["graphite"],pivot,sides=32)
    fixed = group("Fixed contact pad", (-.04, -.18, 1.01))
    moving = group("Moving contact pad", (-.04, -.18, 1.07))
    for obj in (fixed,moving):
        cylinder("Silver contact face", .13,.06,0,m["silver"],obj,sides=40,edge=.006)
    block("Fixed live terminal", (.25,-.18,.971),(.83,.27,.037),m["brass"],edge=.009)
    blade = block("Spring current carrier", (.25,-.18,1.112),(.77,.24,.033),m["copper"],edge=.01)
    light("Contact highlights", (-.75,-3,3.4), (-.7,0,1.1), 650, (1,.80,.59), 2.35)

    def pose(t, duration):
        # Hold open across the second sentence. Contact timing is deliberately slowed.
        event = min(2.0, speech[1]-.65)
        state = snap_time(t, event)
        switch_pose(parts, state)
        lift = (.44*state-.22)*.80
        travel = max(0, lift-.025)
        pusher.location.z = 1.1821 + travel
        link.location.z = 1.246 + travel*.82
        moving.location.z = 1.07 + travel*1.16
        blade.location.z = 1.112 + travel*.76
        move = ease(t, -.2, 1.45)
        if t < 4.20:
            camera(cam, (-.20-.26*move, -.13, 1.32-.15*move),
                   (.85,-7.3,4.2-2.20*move), 5.45-1.44*move)
        else:
            camera(cam, (-.60,-.18,1.30), (.30,-7.3,1.18), 2.83)
    return pose


def protection(m, cam, speech):
    stage(m)
    left, _, _, bubble = kettle(m, (-2.36,0,0), section=True)
    right, _, _, _ = kettle(m, (2.36,0,0), section=True, show_water=False)
    left_steam = vapor("Water present steam", (1.07,-.078,1.96), left)
    heat = annulus("Qualitative heat at empty heater", .23, 1.20, .645, .653, m["hot"],
                   right, start=0, end=pi, sides=56)
    lamp = orb("Overheat protection event", (.91,-.18,.49), (.098,)*3, m["lamp"], right)
    camera(cam, (.08,0,1.51), (.19,-8.9,2.65), 10.30)

    def pose(t, duration):
        bubble(t, .85)
        left_steam(t, .59)
        heat.scale.x = heat.scale.y = .27+.73*ease(t, .75, speech[1]+.65)
        lamp.hide_render = t < speech[1]+2.35
    return pose


def build(index, shot):
    scene, cam = setup(index)
    mats = palette()
    speech = shot["speech"]
    choices = (
        lambda: kitchen(mats,cam,speech),
        lambda: kitchen(mats,cam,speech,question=True),
        lambda: history(mats,cam,speech),
        lambda: duct_scene(mats,cam,speech),
        lambda: thermal_strips(mats,cam,speech),
        lambda: snap_scene(mats,cam,speech),
        lambda: lid_scene(mats,cam,speech),
        lambda: contact_scene(mats,cam,speech),
        lambda: protection(mats,cam,speech),
        lambda: kitchen(mats,cam,speech,end=True),
    )
    animate = choices[index]()
    scene.eevee.shadow_ray_count = 1
    for name in ("Rim strip", "Front fill", "Wall bounce", "Specular strip", "Contact highlights"):
        light_data = bpy.data.lights.get(name)
        if light_data is not None:
            light_data.use_shadow = False
    return scene, lambda t: animate(t, shot["frames"]/30)


def render_frames(scene, pose, shot, directory, count, preview):
    scene.render.resolution_percentage = 38 if preview else 100
    scene.eevee.taa_render_samples = 3 if preview else 8
    stride = 4 if preview else 1
    directory.mkdir(parents=True,exist_ok=True)
    rendered = {}
    for frame in range(0, count, stride):
        path = directory / f"{frame:05d}.jpg"
        # Still portions of the comparison hold the exact evaluated pose.
        if shot["id"] == "strips":
            t = frame/30
            turn = shot["speech"][1]
            reference = min(frame, 87) if t < turn-.1 else min(frame, round((turn+3)*30))
        elif shot["id"] == "contacts":
            reference = 126 if frame >= 126 else min(frame, 70)
        elif shot["id"] == "lid":
            reference = min(frame, round(shot["frames"]*.67)+10)
        else:
            reference = frame
        if not path.exists():
            if reference in rendered:
                path.hardlink_to(rendered[reference])
            else:
                pose(reference/30)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        rendered[reference] = path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    frames = json.loads(args.timing.read_text())[args.shot]
    shot = json.loads((HERE/"visual-clock.json").read_text())[str(args.shot)]
    scene, pose = build(args.shot,shot)
    pose(0.)
    if "check_mechanics" in globals() and check_mechanics(
            scene, pose, frames, lambda _: {}, model=lambda _: None):
        return
    render_frames(scene, pose, shot, args.directory/f"shot-{args.shot}", frames, args.preview)


if __name__ == "__main__":
    main()
