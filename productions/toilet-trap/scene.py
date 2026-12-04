"""Original three-dimensional illustrations of gravity flushing and water seals."""
import argparse
from bisect import bisect_right
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import surface

TOOLS = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, group, pipe, ring, bead, camera, setup, ease = (
    TOOLS[name] for name in ('block', 'cylinder', 'group', 'pipe', 'ring', 'bead',
                             'camera', 'setup', 'ease')
)
TRAP = [
    (-1.03, .85), (-.77, .78), (-.48, .80), (-.24, .98), (-.03, 1.27),
    (.22, 1.46), (.47, 1.49), (.67, 1.42), (.80, 1.25), (.89, .95),
    (.92, .60), (.92, .08), (.92, -.38),
]
BOWL = [(.15, .70), (.32, .76), (.48, .88), (.63, 1.08), (.82, 1.33),
        (1.00, 1.65), (1.12, 1.88), (1.17, 1.99)]
WATERLINE = 1.35
FPS = 30


def finishes():
    styles = {
        'ceramic': ((.83, .90, .91), .05, .23),
        'porcelain cut': ((.45, .65, .70), .12, .44),
        'chrome': ((.51, .62, .66), .8, .23),
        'water': ((.015, .36, .62), .18, .19),
        'water pale': ((.13, .76, .87), .2, .23),
        'air': ((1, .44, .07), .07, .32),
        'tube': ((.32, .41, .48), .62, .37),
        'bench': ((.075, .14, .21), .29, .40),
        'tile': ((.072, .145, .153), .05, .58),
        'grout': ((.036, .070, .074), .05, .54),
        'brick': ((.51, .28, .16), .03, .61),
        'sandstone': ((.73, .53, .33), .01, .65),
        'roof': ((.14, .15, .18), .25, .45),
        'river': ((.10, .29, .30), .19, .28),
        'old water': ((.57, .27, .10), .10, .37),
        'slate': ((.23, .35, .38), .14, .57),
    }
    mats = {name: surface(name, *style) for name, style in styles.items()}
    for name, strength in [('water', .11), ('water pale', .23), ('air', .32)]:
        pbr = mats[name].node_tree.nodes.get('Principled BSDF')
        pbr.inputs['Emission Color'].default_value = (*styles[name][0], 1)
        pbr.inputs['Emission Strength'].default_value = strength
    return mats


def mesh(name, vertices, faces, material, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    obj.parent = parent
    return obj


def interpolate(a, b, t):
    return a * (1 - t) + b * t


class Route:
    def __init__(self, points):
        self.points = [Vector(p) for p in points]
        self.lengths = [0.]
        for a, b in zip(self.points, self.points[1:]):
            self.lengths.append(self.lengths[-1] + (b - a).length)

    def __call__(self, fraction):
        distance = max(0, min(1, fraction)) * self.lengths[-1]
        i = min(len(self.points) - 2, bisect_right(self.lengths, distance) - 1)
        portion = (distance - self.lengths[i]) / (self.lengths[i + 1] - self.lengths[i])
        return self.points[i].lerp(self.points[i + 1], portion)

    def tangent(self, fraction):
        return (self(fraction + .002) - self(fraction - .002)).normalized()


def along_plane(points, y=0):
    return Route([(x, y, z) for x, z in points])


def section_tube(name, route, radius, material, parent, *, wall=.06, rows=50, sides=18):
    vertices = []
    for i in range(rows + 1):
        u = i / rows
        p = route(u)
        tangent = route.tangent(u)
        normal = Vector((-tangent.z, 0, tangent.x)).normalized()
        for j in range(sides + 1):
            angle = pi * j / sides
            unit = cos(angle) * normal + Vector((0, sin(angle), 0))
            vertices.extend([p + unit * radius, p + unit * (radius + wall)])
    stride = 2 * (sides + 1)
    faces = []
    for i in range(rows):
        for j in range(sides):
            k = stride * i + j * 2
            faces.extend([(k, k + stride, k + stride + 2, k + 2),
                          (k + 1, k + 3, k + stride + 3, k + stride + 1)])
        for k in (stride * i, stride * i + 2 * sides):
            faces.append((k, k + 1, k + stride + 1, k + stride))
    for i in (0, rows):
        for j in range(sides):
            k = stride * i + j * 2
            faces.append((k, k + 2, k + 3, k + 1))
    obj = mesh(name, vertices, faces, material, parent)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def traces(name, route, count, radius, material, parent=None):
    dots = [bead(name, (0, 0, 0), radius, material, parent) for _ in range(count)]

    def update(t, *, start=0, stop=1, gain=1, reverse=False):
        for i, dot in enumerate(dots):
            phase = (t + i / count) % 1
            if reverse:
                phase = 1 - phase
            dot.location = route(interpolate(start, stop, phase))
            dot.scale = (gain, gain, gain)
            dot.hide_render = gain < .01
    return update


class WaterPath:
    """A visible, continuous half lumen with independently positioned flow ends."""
    def __init__(self, name, route, radius, material, parent, rows=56, sides=10):
        self.route, self.radius, self.rows, self.sides = route, radius, rows, sides
        stride = sides + 1
        vertices = [(0, 0, 0)] * ((rows + 1) * stride)
        faces = []
        for i in range(rows):
            a, b = i * stride, (i + 1) * stride
            for j in range(sides):
                faces.append((a+j, b+j, b+j+1, a+j+1))
            faces.append((a, a+sides, b+sides, b))
        faces.extend([tuple(range(stride)), tuple(range(rows*stride, (rows+1)*stride))])
        self.object = mesh(name, vertices, faces, material, parent)

    def pose(self, start, stop, *, ceiling=None, route=None):
        obj = self.object
        obj.hide_render = stop - start < .003
        obj['arc_fraction'] = max(0., stop - start)
        if obj.hide_render:
            return
        route = self.route if route is None else route
        for i in range(self.rows + 1):
            u = interpolate(start, stop, i / self.rows)
            p = route(u)
            tangent = route.tangent(u)
            perpendicular = Vector((-tangent.z, 0, tangent.x)).normalized()
            for j in range(self.sides + 1):
                angle = pi * j / self.sides
                position = p + self.radius * (cos(angle) * perpendicular + Vector((0, sin(angle), 0)))
                if ceiling is not None:
                    position.z = min(position.z, ceiling)
                obj.data.vertices[i * (self.sides + 1) + j].co = position
        obj.data.update()


def bowl_radius(level):
    heights = [z for _, z in BOWL]
    i = min(len(BOWL)-2, max(0, bisect_right(heights, level)-1))
    a, za = BOWL[i]
    b, zb = BOWL[i+1]
    return interpolate(a, b, (level - za)/(zb - za))


def bowl_water(name, material, parent, *, half):
    p = ring(name, [(0, -.034), (1, -.034), (1, 0), (0, 0)],
             material, parent, end=pi if half else tau, sides=60)
    p.location.x = -1.03

    def update(level):
        radius = bowl_radius(level)
        p.location.z = level
        p.scale = (radius * 1.055, radius * .79, 1)
    return update


def basin(materials, parent, *, half=True):
    cer, cut = materials['ceramic'], materials['porcelain cut']
    wall = BOWL + [(1.29, 2.00), (1.32, 1.92), (1.16, 1.65), (.95, 1.29),
                   (.73, 1.01), (.52, .79), (.31, .64), (.16, .65)]
    bowl = ring('Ceramic bowl wall', wall, cer, parent, end=pi if half else tau, sides=72)
    bowl.location.x = -1.03
    bowl.scale = (1.055, .79, 1)
    seat = [(1.04, 2.015), (1.12, 2.08), (1.32, 2.08), (1.37, 2.04), (1.34, 2.015)]
    top = ring('Round front seat', seat, cer, parent, end=pi if half else tau, sides=72)
    top.location.x = -1.03
    top.scale = (1.06, .79, 1)
    if half:
        block('Cutaway pedestal backing', (.20, .62, .28), (2.30, .70, .55), cut,
              parent, edge=.18)
    else:
        skirt_profile = [(.56,.045), (.86,.075), (.90,.16), (.80,.37),
                         (.64,.66), (.73,.94), (.56,1.10), (.36,.85)]
        skirt = ring('Glazed pedestal skirt', skirt_profile, cer, parent, sides=64)
        skirt.location.x = -.13
        skirt.scale = (1.42, .72, 1)
    block('Bowl tank connector', (.74, .53 if half else 0, 1.49),
          (1.49, .61 if half else 1.23, 1.10), cer, parent, edge=.17)
    return bowl_water('Bowl water surface', materials['water'], parent, half=half)


def cistern(materials, parent, half):
    cer, cut = materials['ceramic'], materials['porcelain cut']
    chrome, water = materials['chrome'], materials['water']
    block('Cistern rear wall', (1.25, .05, 2.72), (.18, 1.98, 1.64), cer, parent, edge=.065)
    block('Cistern bowl-side wall', (.42, .10, 2.72), (.15, 1.95, 1.64), cer, parent, edge=.060)
    for side in ((.94,) if half else (-.94, .94)):
        block('Cistern sidewall', (.83, side, 2.72), (.92, .15, 1.64), cer, parent, edge=.065)
    block('Cistern base', (.83, .06, 1.90), (.99, 2.04, .17), cut, parent)
    block('Cistern lid', (.84, .03, 3.55), (1.11, 2.13, .14), cer, parent, edge=.07)
    handle = group('Flush handle pivot', (.70, -.99 if not half else .004, 3.25), parent=parent)
    block('Chrome handle hub', (0, 0, 0), (.22, .18, .19), chrome, handle, edge=.062)
    block('Chrome trip lever', (-.20, -.03, .014), (.45, .13, .088), chrome, handle, edge=.039)
    cylinder('Valve seat', .188, .065, 2.018, chrome, parent, sides=32)
    valve = group('Canister valve', (.73, .29, 2.047), parent=parent)
    cylinder('Canister moving body', .143, .47, .242, materials['tube'], valve, sides=36)
    cylinder('Canister seal', .19, .06, .032, materials['air'], valve, sides=36)
    # Visible refill path enters the central overflow passage, then joins the bowl feed.
    refill_route = Route([(.58, .48, 2.13), (.58, .48, 3.12), (.68, .14, 3.23),
                          (.74, .13, 3.04), (.74, .13, 2.10), (.59, .11, 1.93),
                          (.23, .08, 1.76), (-.17, .055, 1.57), (-.76, .025, 1.21)])
    pipe('Refill hose', [refill_route(i/24) for i in range(12)], .035, materials['tube'], parent)
    if not half:
        return handle, valve, None, None
    body = block('Cistern stored water', (.83, .49, 2.04), (.67, .78, 1), water, parent, edge=.04)

    def tank_water(height):
        body.location.z = 2.04 + height/2
        body.scale.z = height
    return handle, valve, tank_water, refill_route


def toilet(m, parent, *, half=True, tank=True):
    bowl = basin(m, parent, half=half)
    route = along_plane(TRAP)
    shell = section_tube('Ceramic trapway section', route, .14, m['ceramic'], parent) if half else None
    moving = cistern(m, parent, half) if tank else None
    if not half:
        return bowl, moving[0]
    shell['resting_surface'] = WATERLINE
    main = WaterPath('Continuous water column', route, .133, m['water'], parent)
    pool = WaterPath('Retained trap water', route, .131, m['water pale'], parent, rows=28)
    runoff = traces('Moving water in trap', route, 12, .043, m['water pale'], parent)
    air = traces('Air entering trap', route, 8, .052, m['air'], parent)

    def update(t, *, level=WATERLINE, full=0., inlet=0., gas=0., tank_fill=1., flow=0.):
        bowl(level)
        pool.pose(0, interpolate(.24, .52, ease(level, .80, WATERLINE)), ceiling=level)
        main.pose(0., full)
        runoff(t*1.25, start=max(0, .53 if full < .4 else 0),
               stop=max(full, .97), gain=flow)
        air(t*.77, stop=.79, gain=gas)
        if moving is not None:
            handle, valve, tank_water, _ = moving
            handle.rotation_euler.y = -.28 * inlet
            valve.location.z = 2.047 + .27 * inlet
            tank_water(.09 + tank_fill * 1.29)
    return update, moving


def wet_room(m, *, wall=True):
    block('Bathroom floor', (0, 0, -.09), (19, 14, .17), m['grout'])
    for i in range(-4, 5):
        for j in range(-2, 5):
            block('Stone floor tile', (1.2*i, 1.2*j, -.007), (1.184, 1.184, .025), m['tile'], edge=.006)
    if wall:
        block('Bathroom wall', (0, 3.2, 3.0), (20, .15, 6), m['grout'])
        for i in range(-5, 6):
            for j in range(5):
                block('Wall tile', (1.16*i, 3.10, .61+j*1.16),
                      (1.145, .048, 1.145), m['tile'], edge=.006)


def flush_states(t, start, break_at, refill_at):
    prime = ease(t, start, start + .85)
    drain = ease(t, start + .85, break_at)
    refill = ease(t, refill_at, refill_at + 2.15)
    return dict(level=WATERLINE + .30*prime - .87*drain + .57*refill,
                full=prime*(1-ease(t, break_at-.15, break_at+.50)),
                inlet=ease(t, start-.34, start+.18)-ease(t, start+1.10, start+1.50),
                gas=ease(t, break_at-.14, break_at+.12)-ease(t, break_at+.54, break_at+1.00),
                tank_fill=1-.87*ease(t, start, start+1.55)+.87*refill,
                flow=ease(t, start+.45, start+.91)-ease(t, break_at+.06, break_at+.44))


def toilet_shot(shot, m, cam, spec):
    sid, duration, speech = spec['id'], spec['duration'], spec['speech']
    wet_room(m)
    section_root = group('Teaching section')
    update, moving = toilet(m, section_root)
    tap = moving[3] if moving else None
    refill = traces('Refill water', tap, 13, .048, m['water pale'], section_root)
    stream_route = along_plane([(.73, 2.12), (.73, 1.76), (.27, 1.64), (-.47, 1.60), (-.86, 1.21)], .035)
    stream = traces('Cistern release', stream_route, 15, .051, m['water pale'], section_root)
    if sid == 'flush':
        whole_root = group('Whole toilet')
        whole, handle = toilet(m, whole_root, half=False)

    def pose(t):
        if sid in ('flush', 'return'):
            event_start = .77 if sid == 'flush' else .64
            break_at = 2.70 if sid == 'flush' else min(3.35, speech[1] - .25)
            refill_at = 3.27 if sid == 'flush' else speech[1] + .48
            state = flush_states(t, event_start, break_at, refill_at)
            if sid == 'flush':
                section = t >= 1.32
                for obj in whole_root.children_recursive:
                    obj.hide_render = section
                for obj in section_root.children_recursive:
                    obj.hide_render = not section
                whole(state['level'])
                handle.rotation_euler.y = -.28*state['inlet']
                width = 7.65 - .35 * ease(t, 1.4, 4.0)
                direction = (-1.05, -9, interpolate(3.0, 1.5, ease(t, .80, 1.32)))
                target = (-.29, 0, 1.82)
            else:
                direction = (-.68, -10, 1.45)
                width = 7.8 - 1.08*ease(t, refill_at, refill_at+2.10)
                target = (-.34, 0, 1.83 - .48*ease(t, refill_at, refill_at+2.07))
            update(t, **state)
            for flow, gain, speed in ((refill, ease(t, refill_at-.25, refill_at+.15)
                                         -ease(t, refill_at+1.80, refill_at+2.08), .72),
                                      (stream, state['inlet'], 1.6)):
                flow(t*speed, gain=gain)
            if sid == 'flush' and t < 1.32:
                for obj in section_root.children_recursive:
                    obj.hide_render = True
        elif sid == 'crest':
            add = ease(t, speech[1]+.08, speech[1]+1.65)
            stop = ease(t, duration-2.3, duration-1.30)
            update(t, level=WATERLINE+.23*add-.23*stop, flow=add-stop)
            refill(t, gain=0)
            stream(t*1.2, gain=add-stop, start=.62)
            direction = (-.36, -11, .57)
            width = 6.8 - 1.55 * ease(t, 1.1, 3.1)
            target = (-.37, 0, 1.38-.30*ease(t, 1.1, 3.1))
        elif sid == 'prime':
            opening = ease(t, .75, 1.2) - ease(t, speech[1]+2.15, speech[1]+2.5)
            prime = ease(t, speech[1]+.20, speech[1]+2.5)
            drain = ease(t, speech[1]+2.50, duration-.55)
            update(t, level=WATERLINE+.32*prime-.39*drain, full=prime,
                   inlet=opening, tank_fill=1-.86*ease(t, .97, speech[1]+2.6), flow=prime)
            stream(t*1.55, gain=opening)
            refill(t, gain=0)
            direction, width, target = (-.40, -10, .80), 7.05, (-.19, 0, 1.88)
        else:
            restore = ease(t, .82, speech[1]+2.10)
            update(t, level=.78+.57*restore, tank_fill=.10+.90*ease(t, 0, duration-.5),
                   flow=.56*ease(t, speech[1]+2.10, speech[1]+2.72)
                       -.56*ease(t, duration-1.0, duration-.45))
            refill(t*1.05, gain=ease(t, .42, .85)-ease(t, duration-1.10, duration-.42))
            stream(t, gain=0)
            direction, width, target = (-.80, -10, 1.1), 7.1, (-.24, 0, 1.86)
        camera(cam, target, direction, width)

    return pose


def lab(m):
    block('Laboratory background', (0, 3.00, 2.6), (20, .13, 7), m['slate'])
    block('Lab counter', (0, 0, -.17), (19, 8, .28), m['bench'])
    for i in range(-12, 13):
        block('Surface grid', (i*.40, .25, -.024), (.010, 2.8, .012), m['slate'])


def arm_route(lift=0.):
    return along_plane([(-.71, 1.48), (-.71, 2.59), (-.63, 2.93), (-.42, 3.03),
                        (-.15, 3.07), (.13, 2.88), (.33, 2.45), (.51, 1.68+lift*.38),
                        (.68, .71+lift), (.94, .57+lift)])


def siphon_rig(name, x, m, *, primed):
    parent = group(name, (x, 0, 0))
    vessel = [(0, .54), (.78, .54), (.80, .62), (.80, 2.39),
              (.73, 2.39), (.72, .65), (0, .65)]
    bowl = ring('Cutaway supply beaker', vessel, m['porcelain cut'], parent, end=pi, sides=48)
    bowl.location.x = -.71
    fluid = ring('Reservoir level', [(0, 0), (.72, 0), (.72, 1), (0, 1)], m['water'],
                 parent, end=pi, sides=48)
    fluid.location = (-.71, 0, .66)
    jar = ring('Outlet beaker', [(0, .03), (.47, .03), (.49, .09), (.49, .55),
                                (.44, .55), (.44, .12), (0, .12)],
               m['porcelain cut'], parent, end=pi, sides=48)
    jar.location.x = .95
    output = cylinder('Received water', .42, .08, .14, m['water'], parent, sides=40)
    output.location.x = .95
    stages = [arm_route(.12*i) for i in range(19)]
    sections = [section_tube('Hose cross section', route, .092, m['tube'], parent,
                             wall=.032, rows=36, sides=12) for route in stages]
    column = WaterPath('Primed blue water', stages[0], .088, m['water'], parent, rows=36)
    joint = group('Outlet valve', parent=parent)
    lever = block('Outlet lever', (.025, -.10, .09), (.30, .07, .07), m['air'], joint)
    spill = traces('Discharge drops', along_plane([(.94, .53), (.94, .26)], -.04),
                   3, .063, m['water pale'], parent)
    if primed:
        marks = traces('Water passes over crest', stages[0], 14, .040, m['water pale'], parent)

    def update(t, opening, lift, transferred):
        index = min(18, round(lift*18))
        route = stages[index]
        for i, section in enumerate(sections):
            section.hide_render = i != index
        joint.location = route(1).to_tuple()
        lever.rotation_euler.y = -pi*.45*opening
        fluid.scale.z = 1.37-.51*transferred
        output.scale.z = .05+3.9*transferred
        output.location.z = .11+.13*transferred
        column.pose(0, 1 if primed else 0, route=route)
        spill(t*2.4, gain=opening*(1-ease(lift, .44, .56)) if primed else 0)
        if primed:
            marks(t*.82, gain=opening*(1-ease(lift, .44, .56)))
    return update


def bench_shot(m, cam, spec, *, change=False):
    lab(m)
    speech = spec['speech']
    if change:
        right = siphon_rig('Filled hose with hinged outlet height', -1.35, m, primed=True)
        potty = group('Toilet reference', (2.13, 0, 0))
        toilet_pose, _ = toilet(m, potty, tank=False)
    else:
        left = siphon_rig('Hose initially filled with air', -2.15, m, primed=False)
        right = siphon_rig('Hose primed with water', 1.95, m, primed=True)

    def pose(t):
        if change:
            lift = ease(t, 1.90, speech[1]-.45)
            right(t, 1., lift, .40 + .21*ease(t, 0, 2.60))
            collapse = ease(t, speech[1]+1.55, speech[1]+2.84)
            toilet_pose(t, level=1.54-.76*collapse, full=1-collapse,
                        flow=1-collapse, gas=ease(t, speech[1]+1.43, speech[1]+1.77))
            look = ease(t, speech[1]-.2, speech[1]+.75)
            camera(cam, (-1.65+3.40*look, 0, 1.62-.53*look), (-.45, -10, 1.40), 6.25)
        else:
            opening = ease(t, speech[1]-.17, speech[1]+.35)
            left(t, opening, 0, 0)
            right(t, opening, 0, .78*ease(t, speech[1]+.25, spec['duration']-.65))
            camera(cam, (-.12, 0, 1.57), (-.22, -10, 1.65), 9.2)
    return pose


def london_shot(m, cam, spec):
    block('Thames surface', (0, -1.5, -.41), (22, 5.8, .08), m['river'])
    block('North bank earth section', (0, 3.32, -.43), (22, 4.92, .50), m['brick'])
    block('North bank surface', (0, 3.29, -.11), (22, 4.91, .15), m['sandstone'])
    block('South bank', (0, -4.00, -.25), (22, 1.4, .49), m['sandstone'])
    for i in range(14):
        x = (i-7) * 1.04
        h = 1.20 + (i % 4) * .24 + (.60 if i in (4, 10) else 0)
        y = 2.0 + (i % 3) * .19
        house = block('Brick riverside building', (x, y, h/2), (.92, 1.06, h), m['brick'], edge=.04)
        for side in (-1, 1):
            roof = block('Pitched slate roof', (x+side*.25, y, h+.15), (.56, 1.16, .09),
                         m['roof'], edge=.012)
            roof.rotation_euler.y = side*.37
        block('Chimney stack', (x+.26, y+.28, h+.36), (.17, .19, .53), m['brick'], edge=.025)
        for z in (.49, .93):
            for dx in (-.24, .24):
                block('Recessed window', (x+dx, house.location.y-.535, z),
                      (.18, .043, .27), m['bench'], edge=.008)
    old_paths = []
    for x in (-5, -2.5, -.2, 2.8, 5.75):
        path = Route([(x, 1.26, .05), (x, .79, -.14), (x, .25, -.37), (x+.10, -.40, -.38)])
        pipe('Outfall to river', [path(0), path(.30), path(.65)], .095, m['slate'])
        old_paths.append(traces('Old outfall flow', path, 5, .07, m['air']))
    trunk = along_plane([(-7, -.28), (7.1, -.28)], .75)
    collector = section_tube('Interceptor schematic in bank', trunk, .16, m['sandstone'], None)
    intercept = traces('Intercepted flow toward downstream', trunk, 26, .074, m['water pale'])
    downstream = []
    for x in (-5, -2.5, -.2, 2.8, 5.75):
        feeder = Route([(x, 1.26, .04), (x, 1.09, -.03), (x, .80, -.28)])
        downstream.append(traces('Local drains to interceptor', feeder, 3, .056, m['water pale']))

    def pose(t):
        change = ease(t, spec['speech'][1]+1.48, spec['speech'][1]+2.45)
        for flow in old_paths:
            flow(t*.90, gain=1-change)
        for flow in downstream:
            flow(t*.91, gain=change)
        collector.hide_render = change < .13
        intercept(t*.61, gain=change)
        camera(cam, (.2+1.4*change, .10, .22), (3.0, -12, 8.8-3.4*change), 13.6)
    return pose


DRAIN = [
    (-1.22, 2.45), (-1.22, .96), (-1.17, .62), (-1.05, .40), (-.85, .28),
    (-.62, .32), (-.43, .49), (-.31, .70), (-.15, .86), (.12, .90),
    (.37, .85), (.57, .61), (.73, .43), (1.25, .40),
]


def drain_rig(name, x, m, *, drain=False):
    root = group(name, (x, 0, 0))
    route = along_plane(DRAIN)
    bend = section_tube('Retaining elbow', route, .143, m['tube'], root)
    pool = WaterPath('Standing water in low elbow', route, .136, m['water'], root)
    gas = traces('Air path from sewer', route, 16, .052, m['air'], root)
    drops = traces('Poured water', route, 10, .052, m['water pale'], root)
    if drain:
        block('Tiled platform', (0, .56, 2.51), (2.85, 1.15, .14), m['tile'], root)
        block('Drain cover frame', (-1.22, .10, 2.53), (.76, .71, .09),
              m['chrome'], root, edge=.04)
        for i in range(7):
            block('Drain cover slot', (-1.46+i*.08, .063, 2.58),
                  (.043, .43, .022), m['bench'], root, edge=.009)
    else:
        straight = along_plane([(-1.22, 2.45), (-1.22, 1.26), (-1.15, .94),
                                (-.93, .73), (-.59, .68), (.34, .65), (1.25, .40)])
        direct = section_tube('Straight connection example', straight, .143, m['tube'], root)
        direct_gas = traces('Unblocked return air', straight, 16, .052, m['air'], root)

    def update(t, wet, pouring=0., swap=1.):
        bend.hide_render = swap < .5
        pool.pose(interpolate(.49, .395, wet), interpolate(.49, .67, wet),
                  ceiling=interpolate(.24, .758, wet))
        gas(t*.46, start=.68 if wet > .69 else .025, gain=swap, reverse=True)
        drops(t*.97, start=.015, stop=.55, gain=pouring)
        if not drain:
            direct.hide_render = swap >= .5
            direct_gas(t*.46, reverse=True, gain=1-swap)
    return update


def drain_shot(m, cam, spec, *, compare=False):
    lab(m)
    speech = spec['speech']
    if compare:
        left = drain_rig('Wet floor drain', -2.32, m, drain=True)
        right = drain_rig('Dry floor drain', 2.12, m, drain=True)
    else:
        rig = drain_rig('Illustrated domestic building drain', .35, m)
        block('Inset slab', (-.50, .48, 2.48), (4.66, 1.14, .13), m['tile'])
        block('House wall', (-2.26, 1.13, 1.77), (.21, 1.06, 3.60), m['brick'])
        block('Drain opening in house', (-.87, .19, 2.55), (.61,.56,.14),
              m['chrome'], edge=.055)
        block('Sewer-side conduit', (2.06, .33, .40), (1.12, .66, .45), m['porcelain cut'])

    def pose(t):
        if compare:
            wet = ease(t, speech[1]+2.80, speech[1]+4.45)
            left(t, 1)
            right(t, wet, pouring=ease(t,speech[1]+2.45,speech[1]+2.86)
                  - ease(t,speech[1]+4.43,speech[1]+5.05))
            width = 8.70-.35*ease(t,speech[1]+2.4,speech[1]+4.60)
            target = (-.05+.28*wet, 0, 1.34)
        else:
            bent = ease(t, speech[1]+.60, speech[1]+1.20)
            wet = ease(t, speech[1]+1.20, speech[1]+2.65)
            rig(t, wet, pouring=bent-wet, swap=float(bent >= .50))
            target, width = (-.15, 0, 1.48-.23*wet), 7.45-.88*wet
        camera(cam, target, (-.65,-10,1.18), width)
    return pose


def build(shot, spec):
    scene, cam = setup(shot)
    scene.eevee.shadow_ray_count = 1
    scene.objects['Front fill'].data.use_shadow = False
    scene.objects['Rim strip'].data.use_shadow = False
    m = finishes()
    match spec['id']:
        case 'bench':
            pose = bench_shot(m, cam, spec)
        case 'break':
            pose = bench_shot(m, cam, spec, change=True)
        case 'london':
            pose = london_shot(m, cam, spec)
        case 'house':
            pose = drain_shot(m, cam, spec)
        case 'drains':
            pose = drain_shot(m, cam, spec, compare=True)
        case _:
            pose = toilet_shot(shot, m, cam, spec)
    return scene, pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    clock = json.loads((HERE / 'visual-clock.json').read_text())
    scene, pose = build(args.shot, clock[str(args.shot)])
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(
            scene, pose, count, lambda _: {}, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True, parents=True)
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        if not path.exists():
            pose(frame/FPS)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
