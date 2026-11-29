"""Original Riten exterior and a separately identified rotary-bell teaching model."""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('studio', HERE.parent / 'quarter-turn-faucet/scene.py')
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)

bead, block, cylinder, group = studio.bead, studio.block, studio.cylinder, studio.group
material, pipe, ring, surface = studio.material, studio.pipe, studio.ring, studio.surface
TAU = math.tau
INPUT = Vector((-1.33, -.22, 0))
IDLER = Vector((-.44, .48, 0))
CONTACT = Vector((1.77, 0, 1.03))
INPUT_PITCH = (IDLER - INPUT).length * 30 / 42
IDLER_PITCH = (IDLER - INPUT).length * 12 / 42
LOWER_PITCH = IDLER.length * 2 / 3
ROTOR_PITCH = IDLER.length / 3
FIRST, SECOND, END = math.radians(52), math.radians(232), math.radians(270)


def polar(radius, angle, z=0):
    return (radius * math.cos(angle), radius * math.sin(angle), z)


def dome(name, parent, finish, *, full=True, exterior=True):
    # Lathed shell wall, lip, crown and inner return. One unit represents 15 mm.
    contour = [(1.82,.65),(1.88,.69),(1.90,.76),(1.89,.88),(1.85,1.02),
               (1.77,1.17),(1.65,1.32),(1.48,1.48),(1.25,1.61),
               (.98,1.73),(.67,1.81),(.38,1.85),(.03,1.86)]
    if not exterior:
        contour = [(r, z - .11) for r, z in contour]
    if not full:
        contour = [(1.84,.71),(1.92,.73),(1.93,.84),(1.91,1.03),(1.86,1.21),
                   (1.79,1.27),(1.75,1.25),(1.82,1.04),(1.85,.84),(1.84,.77)]
        return ring(name, contour, finish, parent, start=-.30, end=1.67, sides=48)
    profile = contour + [(max(.015, r-.065), z-.073) for r, z in reversed(contour)]
    return ring(name, profile, finish, parent, sides=128)


def exterior(name, root, brass, steel, dark, *, compact=False):
    dome(name + ' brass dome', root, brass)
    cylinder(name + ' rim', 1.80, .1, .64, brass, root)
    cylinder(name + ' top medallion', .44, .038, 1.873, steel, root)
    ring(name + ' medallion edge', ((.392,1.883),(.422,1.883),(.422,1.902),(.392,1.902)),
         dark, root)
    for tick in range(40):
        angle = tick * TAU / 40
        mark = block(name + ' crown milling', polar(.415, angle, 1.901),
                     (.044,.015,.009), steel, root, edge=.003)
        mark.rotation_euler.z = angle
    lever = group(name + ' thumb lever axis', (-.94,-.16,.57), root)
    pipe(name + ' stamped arm', [(0,0,0),(-.85,-.24,0),(-1.23,-.51,.02)],
         .079, steel, lever)
    paddle = cylinder(name + ' pressed thumb pad', .34, .075, .027, steel, lever, edge=.025)
    paddle.location.x, paddle.location.y = -1.36, -.55
    paddle.scale.x, paddle.scale.y = 1.24, .81
    paddle.rotation_euler.z = .42
    bar = group(name + ' handlebar axis', (.15,.06,-.61), root)
    bar.rotation_euler.y = -math.pi / 2
    cylinder(name + ' handlebar', .73, 4.38 if compact else 7.4, 0, dark, bar, edge=.07)
    ring(name + ' steel band', ((.734,-.30),(.791,-.30),(.791,.30),(.734,.30)),
         steel, bar)
    block(name + ' band saddle', (.16,0,.43), (.63,.84,.37), steel, root)
    far = 2.17 if compact else 3.72
    ring(name + ' grip', ((.725,1.60),(.81,1.61),(.85,1.72),(.85,far-.13),
                (.81,far),(.725,far)), dark, bar)
    for z in [1.8 + .14 * i for i in range(3 if compact else 13)]:
        ring(name + ' grip rib', ((.842,z-.017),(.866,z-.01),(.866,z+.012),(.842,z+.02)),
             dark, bar, sides=48)
    return lever


def gear(name, parent, teeth, pitch, phase, finish, z, sector=None):
    """Pitch-matched, illustrative tooth profiles with an open input sector."""
    increment = TAU / teeth
    module = 2 * pitch / teeth
    first, last = sector or (0, teeth)
    profile = []
    for tooth in range(first, last):
        angle = phase + increment * tooth
        for fraction, radius in ((-.5,pitch-.78*module),(-.31,pitch-.78*module),
                                 (-.20,pitch+.70*module),(.20,pitch+.70*module),
                                 (.31,pitch-.78*module)):
            profile.append(polar(radius, angle + fraction*increment))
    if sector:
        profile.extend([polar(pitch-.30, phase + increment * (last-.55)),
                        polar(pitch-.30, phase + increment * (first-.5))])
    vertices = [(x,y,z+dz) for dz in (-.045,.045) for x,y,_ in profile]
    n = len(profile)
    faces = [tuple(reversed(range(n))), tuple(range(n,n*2))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return studio.bevel(surface(name, vertices, faces, finish, parent), .009)


def teaching(root, colors, *, show_shell, highlight):
    steel, gold, base, accent, amber, mint = colors
    cylinder('Teaching base', 1.94, .13, .60, base, root)
    ring('Raised base seam', ((1.81,.66),(1.94,.66),(1.94,.74),(1.87,.76)),
         steel, root)
    shell = dome('Section of dome', root, steel, full=False)
    shell.hide_render = not show_shell
    input_axis = group('Input pivot', INPUT, root)
    idler = group('Compound gear axis', IDLER, root)
    rotor = group('Carrier axis', parent=root)
    mesh_heading = math.atan2(IDLER.y-INPUT.y, IDLER.x-INPUT.x)
    output_heading = math.atan2(-IDLER.y, -IDLER.x)
    gear('Input gear sector', input_axis, 30, INPUT_PITCH, mesh_heading, gold, .765, (-6,3))
    gear('First driven pinion', idler, 12, IDLER_PITCH, mesh_heading+math.pi+TAU/24, steel, .765)
    gear('Second driving gear', idler, 24, LOWER_PITCH, output_heading, steel, .89)
    gear('Spindle pinion', rotor, 12, ROTOR_PITCH, output_heading+math.pi+TAU/24, accent, .89)
    cylinder('Lever journal', .16, .18, .75, steel, input_axis)
    cylinder('Idler fastener', .09, .12, .94, steel, idler, sides=24)
    cylinder('Carrier spindle', .127, .46, .85, steel, rotor, sides=32)
    # One formed piece links the pivot, toothed segment and thumb paddle.
    block('Sector radial web', (.41,.34,.765), (.88,.26,.09), gold, input_axis).rotation_euler.z = .70
    pipe('Lever shank', [(0,0,.77),(-.37,-.53,.77),(-.61,-1.0,.80)], .071, gold, input_axis)
    pad = block('Lever pad', (-.65,-1.08,.82), (.47,.35,.106), gold, input_axis, edge=.047)
    pad.rotation_euler.z = -.50
    carrier = group('Carrier bridge', (0,0,1.11), rotor)
    carrier.rotation_euler.z = -FIRST
    block('Bridge web', (0,0,0), (2.60,.21,.085), accent, carrier, edge=.039)
    cylinder('Carrier retaining head', .17, .081, 1.18, steel, rotor, sides=32)
    strikers = []
    for side, finish in ((1,amber),(-1,mint)):
        post = group('Striker post ' + str(side), (side*1.27,0,-.06), carrier)
        cylinder('Pin ' + str(side), .085, .19, 0, steel, post, sides=32, edge=.008)
        striker = group('Free striker ' + str(side), parent=post)
        ring('Striker washer ' + str(side), ((.144,-.06),(.29,-.06),(.29,.015),(.144,.015)),
             finish, striker, sides=48)
        strikers.append((side, striker))
    lug = cylinder('Dome strike lug', .16, .24, 0, steel, root, sides=64, edge=.008)
    lug.location = CONTACT
    lug.hide_render = not show_shell
    fixed = (0.00,-1.62,.795)
    moving = (.35,-.45,.795)
    for name, coord, parent in (('Fixed spring anchor',fixed,root),('Moving spring anchor',moving,input_axis)):
        anchor = cylinder(name, .085, .11, coord[2], steel, parent, sides=24, edge=.008)
        anchor.location.x, anchor.location.y = coord[:2]
    spring = pipe('Extension spring', [fixed] * 85, .025,
                  mint if highlight == 'spring' else steel, root)
    ripple = group('Impact wave', CONTACT, root)
    for radius in (.17,.29,.41):
        ring('Impact halo', ((radius-.012,0),(radius+.012,0),
                            (radius+.012,.014),(radius-.012,.014)), amber, ripple, sides=40)

    def pose(out, time_since_contact):
        input_axis.rotation_euler.z = out / 5
        idler.rotation_euler.z = -out / 2
        rotor.rotation_euler.z = out
        for side, striker in strikers:
            angle = out - FIRST + (math.pi if side == -1 else 0)
            distance = abs(math.remainder(angle, TAU))
            # Model the bore clearance and a small impact rebound.
            striker.location.x = side * (.05 - .089 * math.exp(-((distance-.13)/.066)**2))
        angle = out / 5
        moving_world = INPUT + Vector((moving[0]*math.cos(angle)-moving[1]*math.sin(angle),
                                       moving[0]*math.sin(angle)+moving[1]*math.cos(angle),moving[2]))
        axis = moving_world - Vector(fixed)
        across = Vector((-axis.y,axis.x,0)).normalized()
        points = spring.data.splines[0].points
        for index, point in enumerate(points):
            fraction = index / (len(points)-1)
            radius = .087 if 2 <= index < len(points)-2 else 0
            turn = fraction * 8 * TAU
            xyz = Vector(fixed) + fraction * axis
            xyz += radius * (across * math.cos(turn) + Vector((0,0,math.sin(turn))))
            point.co = (*xyz,1)
        ripple.scale = (1 + 3.5 * max(0,time_since_contact),) * 3
        studio.show_tree(ripple, 0 <= time_since_contact <= .16)
    return pose


def hammer(root, brass, steel, dark):
    dome('Direct-strike brass dome', root, brass)
    cylinder('Hammer bell base', 1.7, .12, .57, dark, root)
    pivot = group('External hammer pivot', (2.27,-.62,.88), root)
    cylinder('Hammer pivot head', .13, .1, .04, steel, pivot, sides=32)
    pipe('External hammer arm', [(0,0,0),(-.36,.4,0),(-.34,.62,0)], .072, steel, pivot)
    bead('External hammer tip', (-.26,.62,0), .12, steel, pivot)
    block('External thumb tab', (.11,-.21,.035), (.29,.24,.10), dark, pivot)
    block('Hammer pivot mount', (1.78,-.55,.62), (1.10,.27,.16), dark, root)
    return pivot


STROKES = {
    0: [(0.23,.48,.72,.83), (4.1,4.43,4.84,5.04)],
    2: [(4.8,5.92,8.82,9.62), (10.58,11.14,12.10,12.43)],
    3: [(5.35,6.24,8.26,8.82), (10.5,10.79,11.20,11.35)],
    4: [(3.72,4.03,4.66,4.94)],
    5: [(2.37,2.70,3.10,3.23), (8.75,9.10,9.50,9.65)],
    6: [(7.42,7.69,7.99,8.15), (12.20,12.43,12.73,12.87)],
    7: [(2.62,3.10,3.50,3.65), (8.18,8.52,8.90,9.05)],
}


def stroke_at(t, strokes, shot):
    angle = 0
    last_contact = -99
    for start, first, second, stop in strokes:
        release = 6.11 if shot == 4 else stop + (.98 if shot == 3 else .38)
        settled = release + (.92 if shot == 4 else .34)
        for hit in (first, second):
            if t >= hit:
                last_contact = max(last_contact, hit)
        if start <= t < settled:
            if t < first:
                angle = FIRST * studio.ease(t,start,first)
            elif t < second:
                angle = FIRST + (SECOND-FIRST) * studio.ease(t,first,second)
            elif t < stop:
                angle = SECOND + (END-SECOND) * studio.ease(t,second,stop)
            else:
                # Reverse motion reaches the same lugs on the return. The
                # drawing highlights the press-side contacts in the slow views.
                angle = END * (1-studio.ease(t,release,settled))
    return angle, t-last_contact


def waveform(root, finish, grid, amber):
    points = [(x / 100,0,0) for x in range(221)]
    trace = pipe('Ring-down trace', points, .023, finish, root)
    pipe('Zero vibration', [(0,0,0),(2.2,0,0)], .009, grid, root)
    for x in (.38,.86,1.34,1.82,2.2):
        pipe('Timing reference', [(x,-.52,0),(x,.52,0)], .006, grid, root)
    dots = [cylinder('Impulse', .052, .038, 0, amber, root, sides=20) for _ in range(2)]

    def pose(t):
        start = 2.38 if t < 8.75 else 8.78
        hits = [(hit-start)*1.2 for hit in ((2.70,3.10) if t < 8.75 else (9.10,9.50))]
        head = min(2.2, max(0, (t-start)*1.2))
        for dot, hit in zip(dots, hits, strict=True):
            dot.location.x = hit
            dot.hide_render = head < hit
        for index, point in enumerate(trace.data.splines[0].points):
            x = index / 220 * head
            y = sum(.46 * math.sin(48*(x-hit)) * math.exp(-3.5*(x-hit))
                    for hit in hits if x >= hit)
            point.co = (x, y, .03, 1)
        trace.hide_render = head < .01
    return pose


def build(shot):
    scene, cam = studio.setup(shot)
    scene.eevee.taa_render_samples = 6
    scene.eevee.shadow_ray_count = 1
    brass = material('Polished yellow brass', (.80,.50,.164), .77, .22)
    steel = material('Brushed steel', (.46,.59,.67), .70, .27)
    dark = material('Graphite', (.024,.043,.056), .05, .47)
    gold = material('Thumb input and sector', (.82,.34,.075), .50, .31)
    accent = material('Rotation output', (.067,.49,.68), .47, .31)
    amber = material('First striker', (.98,.45,.10), .27, .31, .14)
    mint = material('Second striker and return', (.09,.73,.59), .30, .29, .08)
    backdrop = material('Slate blue studio', (.018,.037,.057), .02, .65)
    for light in bpy.data.lights:
        light.energy *= .70
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .35
    block('Studio floor', (0,0,-1.58), (200,200,.13), backdrop, edge=0)

    outer = group('Riten exterior model', (-2.55,.25,0) if shot == 0 else (0,0,0))
    inner = group('Rotary principle model', (2.55,.0,0) if shot == 0 else (0,0,0))
    lever = None
    internal_pose = None
    if shot in (0,1,7):
        lever = exterior('Riten', outer, brass, steel, dark, compact=shot == 0)
    if shot in (0,2,3,4,5,6):
        if shot == 5:
            inner.location.x = -1.57
        elif shot == 6:
            inner.location.x = 2.35
        internal_pose = teaching(inner, (steel,gold,dark,accent,amber,mint),
                                 show_shell=shot != 2,
                                 highlight='spring' if shot == 4 else None)
    direct = hammer(group('Generic direct-strike bell', (-2.92,0,0)), brass, steel, dark) if shot == 6 else None
    if shot == 5:
        plot = group('Vibration diagram', (.85,-.55,1.20))
        chart = waveform(plot, mint, steel, amber)
    cameras = (
        ((-.33,.04,.79),(.08,-.78,1.40),11.3),
        ((-.16,.02,.58),(.55,-.95,1.50),8.3),
        ((-.53,-.08,.83),(.17,-.40,2.8),7.0),
        ((.32,-.10,.89),(.22,-.63,1.9),6.2),
        ((-.54,-.67,.80),(.06,-.77,2.45),5.7),
        ((-.15,-.10,.88),(.04,-.56,2.8),8.7),
        ((-.19,-.10,.87),(.04,-.66,2.10),11.8),
        ((-.17,.01,.60),(.41,-.82,1.64),8.4),
    )

    def pose(t):
        target, direction, scale = cameras[shot]
        studio.camera(cam,target,direction,scale)
        angle, since = stroke_at(t, STROKES.get(shot,()), shot)
        if internal_pose:
            internal_pose(angle,since)
        if lever:
            if shot == 1:
                angle, _ = stroke_at(t, [(5.05,5.29,5.62,5.73),(8.02,8.27,8.60,8.73)], shot)
            if shot == 7:
                light = studio.ease(t,.65,.87) * (1-studio.ease(t,.95,1.18))
                angle += .99 * light
            lever.rotation_euler.z = angle / 5
        if direct:
            direct.rotation_euler.z = -.53 * (
                studio.ease(t,2.93,3.31) * (1-studio.ease(t,3.51,3.77))
                + studio.ease(t,11.44,11.74) * (1-studio.ease(t,11.88,12.11)))
        if shot == 5:
            chart(t)
    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot)
    if 'check_mechanics' in globals():
        def measure(graph):
            carrier = scene.objects.get('Carrier axis')
            return {'carrier': carrier.evaluated_get(graph).rotation_euler.z}
        if check_mechanics(scene, pose, count, measure, model=lambda graph: None, substeps=3):
            return
    scene.eevee.taa_render_samples = 6
    scene.render.resolution_percentage = 40 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True)
    previous_pose = previous_file = None
    for frame in range(0,count,5 if args.preview else 1):
        path = folder / f'{frame:05}.jpg'
        t = frame / 30
        angle, since = stroke_at(t, STROKES.get(args.shot,()), args.shot)
        # Holds have the same geometry, camera, lights and sample coordinates.
        # Render one image for each consecutive static pose.
        signature = (angle, since if 0 <= since <= .16 else None)
        if args.shot in (1,5,6,7):
            moving = {1:(5,9.6),5:(2.38,10.65),6:(2.93,12.2),7:(.65,1.18)}[args.shot]
            if moving[0] <= t <= moving[1]:
                signature += (frame,)
        if not path.is_file():
            if signature == previous_pose:
                os.link(previous_file, path)
            else:
                scene.frame_set(frame)
                pose(t)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        previous_pose, previous_file = signature, path


if __name__ == '__main__':
    main()
