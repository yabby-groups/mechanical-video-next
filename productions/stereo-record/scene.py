"""Three-dimensional playback, groove geometry and historical teaching illustrations."""
import argparse
import json
from math import ceil, cos, pi, sin, sqrt, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'blender')]
from cinematic import surface
from demo_audio import INTRO, REPLAY, level

TOOLS = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
bead, block, camera, cylinder, ease, group, pipe, ring, setup = (
    TOOLS[name] for name in ('bead', 'block', 'camera', 'cylinder', 'ease', 'group',
                             'pipe', 'ring', 'setup'))
mesh = TOOLS['surface']

S = sqrt(.5)
TIP_RADIUS = .22
WALL_BOTTOM = .10
ROWS = 80
LABEL_HEIGHT = 1.04


def finishes():
    colors = {
        'ink': ((.016, .028, .049), .28, .24),
        'vinyl': ((.048, .064, .089), .49, .31),
        'smoke': ((.093, .130, .161), .40, .33),
        'desk': ((.12, .17, .20), .11, .58),
        'wood': ((.285, .138, .070), .12, .46),
        'bronze': ((.61, .32, .092), .76, .27),
        'foil': ((.64, .73, .78), .78, .28),
        'silver': ((.77, .85, .92), .62, .21),
        'white': ((.85, .90, .91), .11, .36),
        'blue': ((.025, .51, .93), .27, .26),
        'amber': ((.95, .31, .052), .31, .28),
        'blue glow': ((.04, .64, 1.), .18, .30),
        'amber glow': ((1., .29, .028), .19, .28),
    }
    materials = {name: surface(name, *properties) for name, properties in colors.items()}
    for name in ('blue glow', 'amber glow'):
        shader = materials[name].node_tree.nodes.get('Principled BSDF')
        shader.inputs['Emission Color'].default_value = (*colors[name][0], 1)
        shader.inputs['Emission Strength'].default_value = .62
    return materials


def base(m, width=200, depth=200, z=-.62):
    return block('Stage', (0, 0, z - .12), (width, depth, .24), m['desk'], edge=0)


def bar(name, a, b, width, m, parent=None):
    return pipe(name, [a, b], width, m, parent)


def speaker(name, x, y, m, finish):
    cabinet = group(name, (x, y, 0))
    block('Wood enclosure', (0, 0, .40), (.90, .61, 1.95), m['wood'], cabinet)
    block('Baffle', (0, -.325, .40), (.82, .085, 1.81), m['ink'], cabinet)
    for height, radius in ((.16, .313), (.89, .14)):
        driver = group('Driver', (0, -.383, height), cabinet)
        driver.rotation_euler.x = pi / 2
        ring('Surround', ((radius-.045, 0), (radius, 0), (radius, .027),
                           (radius-.045, .027)), m['smoke'], driver, sides=40)
        cylinder('Cone', radius-.038, .023, .027, m['vinyl'], driver, sides=40, edge=.006)
        cylinder('Dust cap', radius*.28, .036, .045, finish, driver, sides=28, edge=.01)
    signal = bead(name + ' output indicator', (0, -.405, 1.18), .045, finish, cabinet)
    signal.scale = (.50,) * 3
    return signal


def platter(m, root=None, *, radius=1.70, z=.09):
    disc = group('Record and center label', parent=root)
    cylinder('Record', radius, .046, z, m['vinyl'], disc, sides=112, edge=.011)
    cylinder('Paper label', .47 * radius / 1.7, .006, z+.024, m['bronze'], disc, sides=64, edge=.002)
    for index in range(18):
        r = radius * (.32 + index * .037)
        ring('Groove band', ((r, z+.023), (r+.006*radius/1.7, z+.023),
                             (r+.006*radius/1.7, z+.024)), m['ink'], disc, sides=112)
    block('Label registration stripe', (.16*radius/1.7, 0, z+.029),
          (.16*radius/1.7, .032*radius/1.7, .005), m['white'], disc, edge=0)
    return disc


def deck(cam, m, spec, finale=False):
    base(m)
    block('Turntable plinth', (0, 0, -.34), (4.70, 4.02, .49), m['wood'], edge=.13)
    block('Turntable top panel', (0, 0, -.073), (4.59, 3.95, .10), m['ink'], edge=.09)
    cylinder('Platter', 1.76, .13, .032, m['silver'], sides=112, edge=.01)
    disc = platter(m, z=.116)
    cylinder('Spindle', .054, .21, .16, m['silver'], sides=32, edge=.012)
    cylinder('Speed switch', .15, .08, .039, m['bronze'], sides=40).location.x = -2.0
    pivot_point = (1.84, 1.40, .295)
    pivot = cylinder('Tonearm bearing', .218, .36, .12, m['smoke'], sides=48)
    pivot.location.x, pivot.location.y = pivot_point[:2]
    arm = group('Tonearm', pivot_point)
    pipe('Tonearm tube', [(0, .11, 0), (-.04, -.60, 0), (-.145, -1.51, -.025),
                          (-.56, -2.16, -.035)], .075, m['silver'], arm, bezier=True)
    weight = cylinder('Rear counterweight', .138, .32, 0, m['smoke'], arm, sides=40)
    weight.location.y = .26
    weight.rotation_euler.x = pi / 2
    block('Headshell', (-.65, -2.29, -.04), (.33, .34, .112), m['ink'], arm)
    block('Stylus housing', (-.69, -2.39, -.11), (.228, .23, .092), m['blue'], arm)
    tip = bead('Playing stylus', (-.70, -2.45, -.154), .017, m['silver'], arm)
    left = speaker('Left monitor', -3.04, .05, m, m['blue glow'])
    right = speaker('Right monitor', 3.04, .05, m, m['amber glow'])
    sound = spec.get('sound', .2)
    events = REPLAY if finale else INTRO

    def pose(t):
        disc.rotation_euler.z = -tau * (33 + 1/3) / 60 * t
        arm.rotation_euler.z = -.045 if finale else 0
        playing = t >= sound - .00001
        tip.location.z = -.139 if playing else -.087
        for channel, light in enumerate((left, right)):
            envelope = max(level(t - sound - start, channel)
                           for start, side in events if side == channel)
            light.scale = (.78 + 3.18 * envelope,) * 3
        if finale:
            progress = ease(t, 1.5, 5.5)
            camera(cam, (.64*(1-progress), -.15, .14), (2.6, -6.0, 5.5), 4.1+4.5*progress)
        else:
            progress = ease(t, sound+2.2, min(spec['duration'], sound+8.5))
            camera(cam, (.51*progress, -.15, .18), (2.6, -6.0, 5.4), 8.25-3.35*progress)
    return pose


def spiral(cam, m, spec):
    base(m)
    disc = group('Enlarged record')
    cylinder('Enlarged record surface', 2.53, .18, -.19, m['vinyl'], disc, sides=144, edge=.014)
    cylinder('Center label', .57, .012, -.09, m['bronze'], disc, sides=64, edge=.002)
    turns = 4
    points = []
    for index in range(385):
        u = index / 384
        a = u * turns * tau
        r = 2.42 - 1.73 * u
        points.append((r * cos(a), r * sin(a), -.088))
    pipe('Unbroken spiral', points, .025, m['smoke'], disc)
    trail = pipe('Traced groove', points, .030, m['blue glow'], disc)
    scout = bead('Position of the stylus', points[0], .074, m['silver'], disc)

    def pose(t):
        progress = min(1, .12 + .88 * t / spec['duration'])
        disc.rotation_euler.z = -.31 - tau * turns * progress
        trail.data.bevel_factor_end = progress
        scout.location = points[round(progress * (len(points)-1))]
        camera(cam, (0, 0, -.05), (.40, -2.7, 9.0), 6.05)
    return pose


def foil(cam, m, spec):
    base(m)
    block('Wood bed', (0, 0, -.54), (5.25, 2.95, .24), m['wood'], edge=.08)
    for x in (-1.81, 1.81):
        block('Cast bearing station', (x, .02, .02), (.22, .55, 1.10), m['ink'])
    shaft = group('Rotating foil cylinder', (0, 0, .61))
    shaft.rotation_euler.y = pi / 2
    drum = group('Cranked axis', parent=shaft)
    cylinder('Foil wrapped cylinder', .79, 2.79, 0, m['foil'], drum, sides=80, edge=.02)
    cylinder('Drum spindle', .118, 4.2, 0, m['bronze'], drum, sides=32)
    points = []
    for i in range(577):
        local = i / 576
        angle = 17 * tau * local
        points.append((.795*cos(angle), .795*sin(angle), -1.25 + 2.5*local))
    pipe('Helical path on foil', points, .012, m['smoke'], drum)
    pipe('Crank', [(0,0,2.05), (.5,0,2.05), (.5,0,2.39)], .065, m['bronze'], drum)
    head = group('Diaphragm and needle carriage', (-1.18, -.97, .62))
    horn = group('Mouthpiece', parent=head)
    horn.rotation_euler.x = pi / 2
    ring('Mouthpiece rim', ((.138,-.16), (.15,-.16), (.36,.5), (.365,.59),
                            (.33,.59), (.32,.5), (.115,-.14)), m['bronze'], horn, sides=64)
    membrane = cylinder('Diaphragm', .133, .034, -.142, m['white'], horn, sides=48)
    needle = group('Recording needle', parent=head)
    bar('Point', (0, -.02, 0), (0, .18, 0), .030, m['silver'], needle)
    pulses = [ring('Acoustic pulse', ((.32,0), (.346,0), (.346,.018)),
                   m['amber glow'], horn, sides=32) for _ in range(4)]
    reveal = spec['speech'][1]
    driver = bead('Membrane pointer', (-1.18, -1.40, .94), .062, m['amber glow'])
    driver.hide_render = True

    def pose(t):
        drum.rotation_euler.z = -t*2.28
        head.location.x = -1.13 + 2.16 * t / spec['duration']
        displacement = .031*sin(t*17)
        membrane.location.z = -.142 + displacement
        needle.location.y = -displacement
        for i, pulse in enumerate(pulses):
            travel = (t*.8 + i/4) % 1
            if t < reveal:
                travel = 1 - travel
            pulse.location.z = .62 + travel*.66
            pulse.scale = (.75 + travel*.75, .75 + travel*.75, 1)
        if t < reveal:
            camera(cam, (0, -.10, .52), (4.6, -8.2, 3.8), 6.1)
        else:
            # Keep the core assembly visible while moving alongside the membrane.
            lift = ease(t, reveal, reveal+1.2)
            horn.location.z = lift * .18
            driver.hide_render = lift < .3
            driver.location = (head.location.x, -.96, .67+lift*.21)
            camera(cam, (head.location.x*.62, -.32, .57), (7.6, -6.6, 3.6), 4.9)
    return pose


def cut_wall(side, m):
    vertices, faces = [], []
    for row in range(ROWS + 1):
        y = (row - ROWS/2)*.115
        vertices.extend([(0, y, WALL_BOTTOM), (side*LABEL_HEIGHT, y, WALL_BOTTOM+LABEL_HEIGHT),
                         (side*2.45, y, WALL_BOTTOM+LABEL_HEIGHT), (side*2.45, y, -.53),
                         (0, y, -.53)])
    for i in range(0, ROWS*5, 5):
        for j in range(5):
            a, b = i+j, i+(j+1)%5
            face = (a, b, b+5, a+5)
            faces.append(face if side < 0 else face[::-1])
    obj = mesh('Blue groove wall' if side < 0 else 'Amber groove wall', vertices, faces,
               m['vinyl'], None)
    obj.data.materials.append(m['blue' if side < 0 else 'amber'])
    for poly in obj.data.polygons:
        poly.material_index = int(poly.index % 5 == 0)
    return obj, vertices


def vector_arrow(name, direction, finish, parent):
    tip = Vector(direction)
    stem = tip * .80
    side = Vector((-tip.z, 0, tip.x)).normalized() * .082
    bar(name, (0,0,0), stem, .023, finish, parent)
    bar(name + ' head', stem+side, tip, .021, finish, parent)
    bar(name + ' head', stem-side, tip, .021, finish, parent)


def groove(cam, m, spec, mode):
    base(m, z=-.55)
    tip = group('Stylus section')
    bead('Diamond contact sphere', (0, 0, 0), TIP_RADIUS, m['silver'], tip)
    bar('Stylus shank', (0, 0, .07), (0, 0, 1.08), .080, m['foil'], tip)
    block('Stylus mount', (0, 0, 1.11), (.48, .48, .19), m['smoke'], tip)
    walls = [cut_wall(direction, m) for direction in (-1, 1)]
    alternate = []
    if mode == 'mono':
        table = group('Hypothetical two track deck', (10, 0, 0))
        block('Comparison material', (0,0,.15), (4.6,5.8,.3), m['vinyl'], table)
        for x, hue in ((-.82,'blue'),(.82,'amber')):
            points = [(x+.105*sin(tau*i/19), -2.4+i*.05, .305) for i in range(97)]
            pipe('Separate track', points, .039, m[hue], table)
            cursor = group('Independent pickup head', (x,0,.35), table)
            bead('Separate needle tip', (0,0,0), .065, m['silver'], cursor)
            block('Pickup carriage', (0,0,.50), (.37,.39,.28),m[hue],cursor)
            bar('Separate cantilever', (0,0,.01),(0,0,.5), .043,m['silver'],cursor)
            alternate.append((cursor,points))
        for y in (-1.6,0,1.6):
            bar('Equal time reference', (-1.62,y,.303),(1.62,y,.303), .010,m['foil'],table)

    origin = group('Displacement axes', (0, -.70, 1.16))
    shafts = []
    if mode != 'mono':
        for direction, finish in (((1.27,0,0), 'blue glow'), ((0,0,1.27), 'amber glow')):
            axis = group('Independent displacement', parent=origin)
            vector_arrow('Positive', direction, m[finish], axis)
            vector_arrow('Negative', tuple(-d for d in direction), m[finish], axis)
            shafts.append(axis)
    switch = spec['speech'][1]
    displays = []
    if mode != 'mono':
        for i, hue in enumerate(('blue','amber')):
            x = -2.12 if i == 0 else 2.12
            panel = block('Direction indicator back', (x,-1.55,1.65), (1.18,.13,.68), m['ink'])
            axis_y = panel.location.y - .085
            bar('Zero point', (x-.02,axis_y,1.40), (x-.02,axis_y,1.88), .014, m['foil'])
            needle = block('Oscillation indicator', (x,axis_y,1.65), (.09,.061,.33),
                           m[hue+' glow'], edge=.012)
            displays.append((x,needle))

    def pose(t):
        if mode == 'mono':
            ux, uz = .45, 0
        elif mode == 'axes':
            angle = pi/2 * ease(t, switch-.25, switch+.8)
            ux, uz = .46*cos(angle), .46*sin(angle)
        elif mode == 'left':
            ux, uz = .48*S, .48*S
        else:
            angle = pi/2 * ease(t, switch-.32, switch+.72)
            ux, uz = .46*cos(angle), .46*sin(angle)
        for wall, original in walls:
            vertices = wall.data.vertices
            for i in range(ROWS+1):
                y = original[i*5][1]
                n = sin(tau*(t*.60+y*.32))
                for corner in range(5):
                    index = i*5 + corner
                    x, _, z = original[index]
                    vertices[index].co = (x + ux*n, y, z + uz*n)
            wall.data.update()
        n = sin(tau*t*.60)
        tip.location = (ux*n, 0, WALL_BOTTOM + TIP_RADIUS*sqrt(2) + uz*n)
        if shafts:
            rotation = -pi/4 * ease(t, 1., 2.5) if mode == 'left' else (-pi/4 if mode == 'sum' else 0)
            origin.rotation_euler.y = rotation
            if mode == 'axes':
                movement = (ux*n, uz*n)
            elif mode == 'sum':
                movement = (ux*n, uz*n)
            else:
                movement = ((ux+uz)*S*n, (ux-uz)*S*n)
            for index, (indicator, (center, needle)) in enumerate(zip(shafts, displays, strict=True)):
                indicator.scale = (.80 + .30 * abs(movement[index]),) * 3
                needle.location.x = center + .87*movement[index]
        if mode == 'mono':
            comparison = switch + .53 * (spec['duration'] - switch)
            if t < comparison:
                camera(cam, (0, .35, .93), (2.4, -7.9, 5.4), 6.2)
            else:
                run = ease(t, comparison, spec['duration']-.1)
                for side, (probe, points) in enumerate(alternate):
                    lead = .81*run if side == 0 else .64*run
                    x,y,_ = points[round(lead*(len(points)-1))]
                    probe.location.x = x
                    probe.location.y = y
                camera(cam, (10, -.15, .28), (-.5,-3.3,8.8), 7.15)
        elif mode == 'sum':
            camera(cam, (0, -.80, 1.25), (.04, -8.2, 2.6), 6.48)
        else:
            camera(cam, (0, -.60, 1.25), (.21, -8.2, 3.2), 6.48)
    return pose


def room(cam, m, spec):
    base(m)
    block('Room back wall', (0, 2.10, 1.6), (12,.12,5.2), m['smoke'])
    lamps = [speaker('Blue loudspeaker', -2.52, .52, m, m['blue glow']),
             speaker('Amber loudspeaker', 2.52, .52, m, m['amber glow'])]
    listener = group('Centered listener', (0,-1.83,-.35))
    block('Chair', (0,.15,.35), (.90,.63,1.33), m['wood'], listener, edge=.15)
    bead('Listener shoulders', (0,-.12,.72), .44, m['vinyl'], listener).scale = (1,.64,1)
    bead('Listener head', (0,-.12,1.29), .29, m['foil'], listener)
    listener.rotation_euler.z = pi
    front = []
    for x, hue in ((-2.52,'blue glow'),(2.52,'amber glow')):
        fronts = [ring('Correlated acoustic front', ((.59,0),(.62,0),(.62,.023)),
                       m[hue], sides=40) for _ in range(3)]
        for item in fronts:
            item.rotation_euler.x = pi/2
        front.append((x, fronts))

    def pose(t):
        for lamp in lamps:
            lamp.scale = (1 + .6*abs(sin(tau*t)),)*3
        for x, fronts in front:
            for i, wave in enumerate(fronts):
                u = (t + i/3)%1
                wave.location = (x*(1-.92*u), .08-1.87*u, .35+.40*u)
                wave.scale = (.30+u*.76, .30+u*.76, 1)
        camera(cam, (0,-.26,.53), (0,-6.5,5.8), 7.65)
    return pose


def pickup(cam, m, spec):
    base(m)
    roof = block('Cut cartridge shell roof', (0,.88,2.19), (2.59,2.69,.16), m['ink'])
    for x in (-1.24, 1.24):
        block('Cartridge side rail', (x,.90,1.87), (.20,2.70,.56), m['ink'])
    block('Cartridge rear', (0,2.08,1.69), (2.61,.22,1.06), m['smoke'])
    pivot = group('Cantilever pivot', (0,.69,1.33))
    cylinder('Compliant pivot support', .23, .18, 1.33, m['smoke'], sides=40).location.y = .69
    bar('Aluminum cantilever', (0,-1.81,-.88), (0,.78,.38), .078, m['silver'], pivot)
    bead('Mounted diamond', (0,-1.81,-.96), .11, m['white'], pivot)
    for side, hue in ((-1,'blue'),(1,'amber')):
        magnet = block('Moving magnet ' + hue, (side*.20,.71,.34), (.27,.53,.23),
                       m[hue], pivot)
        magnet.rotation_euler.y = side*pi/4
        coil = group('Fixed coil ' + hue, (side*.59,1.58,1.69))
        coil.rotation_euler.y = side*pi/4
        cylinder('Pole piece', .14,.62,0,m['smoke'],coil,sides=32,edge=.008)
        for winding in range(10):
            ring('Coil winding', ((.139,-.22+winding*.038),(.191,-.22+winding*.038),
                                  (.191,-.19+winding*.038)), m[hue], coil, sides=32)
        pipe('Signal wire', [(side*.69,1.66,1.75),(side*.89,1.94,1.46),
                             (side*1.49,2.24,1.46),(side*2.58,2.31,1.46)],
             .027, m[hue], bezier=True)
    track = block('Record excerpt', (0,-1.25,.15), (4.41,2.73,.37),m['vinyl'])
    dots = [bead('Output pulse', (0,0,0), .057, m[hue+' glow'])
            for hue in ('blue','amber') for _ in range(3)]

    def pose(t):
        reveal = ease(t, .1, 2.45)
        roof.location.z = 2.19 + reveal * .48
        roof.location.y = .88 + reveal * 2.18
        roof.hide_render = reveal > .99
        pivot.rotation_euler.y = .16*sin(tau*t*2/3)
        pivot.rotation_euler.x = .071*sin(tau*t*2/3)
        track.location.x = .17*sin(tau*t*2/3)
        switch = spec['speech'][1]
        for i, dot in enumerate(dots):
            side = -1 if i < 3 else 1
            u = (t*4/3 + i/3)%1
            dot.hide_render = t < switch
            dot.location = (side*(.7+1.88*u), 1.66+.65*u, 1.47)
        p = ease(t, 0, 4.0)
        camera(cam, (0,.25,1.25), (3.9-2.4*p,-6.7,4.0), 6.55-.40*p)
    return pose


def radius_comparison(cam, m, spec):
    base(m)
    disc = platter(m, radius=1.49, z=-.50)
    disc.location = (-2.23,.32,0)
    panels = []
    for radius, hue in ((1.39,'blue glow'),(.60,'amber glow')):
        start_angle, stop_angle = -.25, 1.47
        points = [(-2.23 + radius*cos(start_angle+(stop_angle-start_angle)*index/64),
                   .32 + radius*sin(start_angle+(stop_angle-start_angle)*index/64), -.46)
                  for index in range(65)]
        pipe('Selected track radius', points, .025, m[hue])
    for index, (hue, width) in enumerate((('blue',3.7),('amber',1.59))):
        y = .65 - index * 1.40
        block('Comparison panel', (1.29,y,-.44), (4.46,1.14,.17), m['ink'])
        start = -.62
        points = [(start+width*i/128, y+.17*sin(tau*6*i/128), -.336)
                  for i in range(129)]
        bar('Equal sampling markers', (start,y-.42,-.337), (start+width,y-.42,-.337),
            .016, m[hue])
        segments = [bar('Revealed groove wave', a,b,.026,m[hue+' glow'])
                    for a,b in zip(points[:-1],points[1:])]
        pen = bead('Same elapsed time', points[0], .062, m['white'])
        panels.append((segments, points, pen))

    def pose(t):
        disc.rotation_euler.z = -tau * (33+1/3) / 60*t
        progress = ease(t, spec['speech'][0]+.6, spec['speech'][1]+.9)
        for segments, points, pen in panels:
            for index, segment in enumerate(segments):
                segment.hide_render = index >= round(progress*len(segments))
            pen.location = points[round(progress*(len(points)-1))]
        camera(cam, (0,0,-.40), (.02,-3.7,8.8), 8.25)
    return pose


def build(index, spec):
    scene, cam = setup(index)
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.11,.17,.24,1)
    # Only the main area light casts a fixed shadow. Fill and rim light keep the
    # diagonal faces clear without adding moving shadow noise to the diagrams.
    scene.eevee.shadow_ray_count = 1
    for light in bpy.data.lights:
        light.use_shadow_jitter = False
        light.use_shadow = light.name == 'Window'
    m = finishes()
    match spec['id']:
        case 'turntable' | 'return':
            pose = deck(cam, m, spec, finale=spec['id'] == 'return')
        case 'spiral':
            pose = spiral(cam, m, spec)
        case 'foil':
            pose = foil(cam, m, spec)
        case 'mono' | 'axes' | 'left' | 'sum':
            pose = groove(cam, m, spec, spec['id'])
        case 'room':
            pose = room(cam, m, spec)
        case 'pickup':
            pose = pickup(cam, m, spec)
        case 'radius':
            pose = radius_comparison(cam, m, spec)
    return scene, pose



def repeated_source(frame, spec):
    """Return an identical earlier pose when the camera and inputs are periodic."""
    cut = spec['id']
    switch = spec['speech'][1]
    if cut == 'mono':
        start, end, period = 0., switch + .53*(spec['duration']-switch), 50
    elif cut == 'axes':
        if frame / 30 < switch-.25:
            start, end, period = 0., switch-.25, 50
        else:
            start, end, period = switch+.80, spec['duration'], 50
    elif cut == 'left':
        start, end, period = 2.5, spec['duration'], 50
    elif cut == 'sum':
        if frame / 30 < switch-.32:
            start, end, period = 0., switch-.32, 50
        else:
            start, end, period = switch+.72, spec['duration'], 50
    elif cut == 'room':
        start, end, period = 0., spec['duration'], 30
    elif cut == 'pickup':
        if frame / 30 < switch:
            start, end, period = 4., switch, 45
        else:
            start, end, period = max(4.,switch), spec['duration'], 45
    elif cut == 'radius':
        start, end, period = switch+.90, spec['duration'], 54
    elif cut == 'turntable':
        start, end, period = spec['sound']+8.5, spec['duration'], 54
    elif cut == 'return':
        start, end, period = 5.5, spec['sound'], 54
    else:
        return frame
    first_frame = ceil(30 * start)
    if first_frame <= frame < 30 * end:
        return first_frame + (frame - first_frame) % period
    return frame

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    spec = json.loads((HERE/'visual-clock.json').read_text())[str(args.shot)]
    scene, pose = build(args.shot, spec)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(
            scene, pose, count, lambda _: {}, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True, parents=True)
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        if path.exists():
            continue
        earlier = folder / f'{repeated_source(frame, spec):05d}.jpg'
        if earlier != path and earlier.is_file():
            path.hardlink_to(earlier)
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
