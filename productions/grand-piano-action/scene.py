"""Original 3D reconstruction of a modern grand-piano action at teaching scale."""
import argparse
import json
from math import atan2, cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'blender')]
from cinematic import render_settings
from product_stage import product_stage

geometry = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, group, pipe, shell, material, camera = (
    geometry[name] for name in ('block', 'cylinder', 'group', 'pipe', 'surface', 'material', 'camera')
)

from story import VIEWS

MECHANISM_Z = 4.42
HAMMER = (2.1, 2.18)
HEAD = (-2.88, .28)
KNUCKLE = (-.96, -.14)
HAMMER_TOP = .232
STRIKE_ANGLE = .23
STRING_HEIGHT = HAMMER[1] + HEAD[1]*cos(STRIKE_ANGLE) + -HEAD[0]*sin(STRIKE_ANGLE) + HAMMER_TOP
STRING_RADIUS = .019


def move(t, start, end):
    x = min(1., max(0., (t - start) / (end - start)))
    return x*x*(3.-2.*x)


def segment(t, points):
    for (left, first), (right, last) in zip(points, points[1:]):
        if t <= right:
            return first + (last - first)*move(t, left, right)
    return points[-1][1]


def rotate(point, angle):
    x, z = point
    return x*cos(angle)+z*sin(angle), -x*sin(angle)+z*cos(angle)


def shifted(point, origin):
    return tuple(a+b for a, b in zip(point, origin, strict=True))


def pin(name, x, z, width, radius, finish, root, y=0):
    obj = cylinder(name, radius, width, 0, finish, root, sides=24, edge=.008)
    obj.location = (x, y, z)
    obj.rotation_euler.x = pi/2
    return obj


def prism(name, outline, levels, finish, root):
    """Extrude the authored outline through the two given vertical elevations."""
    n = len(outline)
    vertices = [(x, y, z) for z in levels for x,y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces.extend((i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n))
    return shell(name, vertices, faces, finish, root)


def surfaces():
    colors = {
        'black': ((.026,.023,.029), .16, .24),
        'wood': ((.55,.30,.128), .03, .46),
        'key': ((.87,.80,.64), 0, .29),
        'felt': ((.83,.79,.70), 0, .85),
        'red': ((.57,.037,.065), .03, .72),
        'green': ((.135,.31,.135), .03, .75),
        'bronze': ((.65,.37,.12), .72, .34),
        'steel': ((.54,.61,.68), .75, .26),
        'mark': ((.095,.58,.78), .08, .35),
    }
    return {name: material(name, *values) for name, values in colors.items()}


def create_action(name, location, f):
    root = group(name, location)
    key = group('Key pivot', (-1.16, 0, .45), root)
    block('Wood key lever', (-.10,0,0), (5.78,.31,.21), f['wood'], key)
    block('White key face', (-2.27,0,.125), (1.47,.36,.15), f['key'], key)
    pin('Balance pin', -1.16, .45, .48, .078, f['steel'], root)
    block('Balance rail', (-1.16,0,.22), (.30,.57,.25), f['wood'], root)
    block('Keybed section', (-1.13,.065,.032), (6.05,.68,.14), f['wood'], root)
    pin('Capstan', 1.49, .16, .22, .081, f['bronze'], key)
    catch = group('Backcheck pivot', (.55,0,.1), key)
    pipe('Backcheck wire', [(0,0,0),(.12,0,1.44)], .037, f['steel'], catch)
    catch_felt = block('Backcheck felt', (.14,0,1.51), (.25,.35,.16), f['green'], catch)
    catch_felt.rotation_euler.y = .22

    hammer = group('Hammer flange pivot', (HAMMER[0],0,HAMMER[1]), root)
    block('Hammer rail section', (2.24,.12,2.02), (.52,.45,.21), f['wood'], root)
    pin('Hammer center pin', HAMMER[0], HAMMER[1], .39, .066, f['steel'], root)
    pipe('Hammer shank', [(0,0,0),(HEAD[0],0,HEAD[1])], .053, f['wood'], hammer)
    pin('Leather knuckle', *KNUCKLE, .27, .119, f['red'], hammer)
    head = group('Hammer head center', (HEAD[0],0,HEAD[1]), hammer)
    block('Hammer crown felt', (0,0,.075), (.29,.41,.314), f['felt'], head, edge=.095)
    block('Hammer molding and tail', (.04,0,-.19), (.166,.27,.58), f['wood'], head)
    group('Hammer tail witness', (.04,0,-.46), head)

    wippen_origin = (1.85, .83)
    wippen = group('Wippen pivot', (wippen_origin[0],0,wippen_origin[1]), root)
    pin('Wippen center pin', *wippen_origin, .39, .048, f['steel'], root)
    pipe('Wippen beam', [(0,.04,0),(-.54,.04,-.13),(-1.38,.04,.055)], .095, f['wood'], wippen)
    block('Wippen heel felt', (-1.40,.04,-.123), (.29,.28,.114), f['red'], wippen, edge=.024)
    jack_pivot = (-1.03,.11)
    jack = group('Jack pivot', (jack_pivot[0],-.026,jack_pivot[1]), wippen)
    jack_profile = [(-.55,0,.016),(0,0,0),(0,0,1.02)]
    pipe('Jack and toe', jack_profile, .064, f['black'], jack)
    group('Jack tip', (0,0,1.02), jack)
    group('Jack toe witness', (-.55,0,.016), jack)
    repetition = group('Repetition lever fork', (-.18,0,.99), wippen)
    pipe('Repetition post', [(0,.17,0),(-.18,.17,.99)], .052, f['wood'], wippen)
    for y in (-.113, .113):
        pipe('Repetition fork tine', [(0,y,0),(-.38,y,.052),(-.66,y,.126)], .035, f['wood'], repetition)
        block('Repetition support pad', (-.66,y,.127), (.20,.080,.080), f['wood'], repetition)
    spring = [(-.26 + k*.016, -.185 + .042*cos(k*tau/9), .28 + k*.022 + .042*sin(k*tau/9))
              for k in range(25)]
    pipe('Repetition spring', spring, .014, f['bronze'], wippen)
    pipe('Let-off button wire', [(.44,.16,1.65),(.44,-.055,1.35)], .025, f['steel'], root)
    block('Let-off button', (.44,-.055,1.31), (.24,.183,.084), f['red'], root)
    block('Regulating rail section', (.44,.25,1.63), (.32,.19,.17), f['wood'], root)

    damper = group('Damper', (-1.49,0,STRING_HEIGHT+.095), root)
    block('Damper head', (0,0,.056), (.38,.48,.112), f['black'], damper)
    block('Damper felt', (0,0,-.041), (.35,.43,.108), f['felt'], damper, edge=.018)
    pipe('Damper wire', [(-.04,.25,.04),(-.04,.28,-2.41)], .023, f['steel'], damper)
    block('Damper underlever', (.02,.24,-2.30), (.46,.15,.126), f['wood'], damper)
    strings = [pipe('Unison piano string', [(x,y,STRING_HEIGHT) for x in (-3.64, -.78, 3.2)],
               STRING_RADIUS, f['steel'], root) for y in (-.115,0,.115)]
    for x in (-3.70,3.23):
        block('String fixed reference', (x,0,STRING_HEIGHT-.085), (.13,.47,.17), f['bronze'], root)
    pulse = pipe('Strike contact marker', [(-.78+.195*cos(i*tau/40), -.27, STRING_HEIGHT+.195*sin(i*tau/40))
                                         for i in range(41)], .015, f['mark'], root)
    trace = pipe('Exaggerated string motion trace',
                 [(-3.64+i*.228, -.215, STRING_HEIGHT) for i in range(31)],
                 .018, f['mark'], root)
    return dict(root=root, key=key, hammer=hammer, head=head, wippen=wippen, jack=jack,
                jack_pivot=jack_pivot, wippen_origin=wippen_origin, repetition=repetition,
                damper=damper, strings=strings, trace=trace, pulse=pulse)


def piano_body(f, *, cutaway):
    root = group('Yamaha C3X exterior proportions')
    z = MECHANISM_Z
    outline = [(-3.05,-4.15), (-2.70,-4.15), (-2.60,-3.82), (.75,-3.57), (2.6,-2.75),
               (3.68,-1.45), (4.08,.22), (3.94,1.82), (3.10,3.32), (1.93,3.97), (-3.05,4.08)]
    if cutaway:
        outline = [(-3.05,-1.27), (-2.62,-1.27), (-2.62,-3.82), *outline[3:]]
    inside = [(x*.945, y*.944) for x,y in outline]
    n = len(outline)
    rim_lists = [outline, inside, outline, inside]
    rim_levels = [z-.22, z-.22, z+.21, z+.21]
    rim_vertices = [(x,y,h) for ring,h in zip(rim_lists,rim_levels,strict=True) for x,y in ring]
    rim_faces = []
    for i in range(n):
        j = (i+1)%n
        rim_faces.extend(((i,j,j+2*n,i+2*n), (i+n,i+3*n,j+3*n,j+n),
                          (i+2*n,j+2*n,j+3*n,i+3*n), (i,i+n,j+n,j)))
    shell('Grand piano cabinet rim', rim_vertices, rim_faces, f['black'], root)
    prism('Soundboard', inside, (z-.21,z-.142), f['wood'], root)
    block('Fallboard and key back rail',(-2.91,0,z+.12),(.28,7.88,.34),f['black'],root)
    if not cutaway:
        for i in range(27):
            y = -2.24 + i*.204
            rear = 3.18 if y > -.4 else 2.08 - abs(y)*.35
            pipe('String field', [(-2.62,y,z+.04),(rear,y*.68,z+.04)], .010, f['bronze'],root)
    block('Keybed', (-3.70,0,z-.23),(1.20,8.32,.21),f['black'],root)
    for x,y in ((-3.55,-3.66),(-3.55,3.65),(3.02,.85)):
        pipe('Tapered piano leg', [(x,y,.25),(x,y,z-.25)], .21, f['black'], root)
        pin('Brass caster', x,.20,.25,.19,f['bronze'],root,y)
    for index in range(-25,27):
        y = index*.151
        if index:
            block('White key', (-3.65,y,z+.06), (1.10,.143,.12), f['key'], root, edge=.014)
        if index % 7 in (0,1,3,4,5):
            block('Raised black key', (-3.34,y+.075,z+.17),(.59,.099,.17),f['black'],root,edge=.014)
    active = block('Repeated white key',(-3.65,0,z+.06),(1.10,.142,.12),f['key'],root,edge=.012)
    if not cutaway:
        lid = group('Raised lid hinge', (0,3.96,z+.24), root)
        prism('Raised grand piano lid',[(x,y-3.96) for x,y in outline[2:]+[(-2.44,4.08),(-2.66,-3.73)]],
              (0,.07),f['black'],lid)
        lid.rotation_euler.x = -.43
        pipe('Lid prop',[(.84,-2.56,z+.21),(.89,-2.12,z+2.95)],.068,f['wood'],root)
    else:
        for index in range(17):
            y = .32 + index*.186
            pipe('Neighboring string', [(-2.53,y,z+.11),(3.16,y*.62,z+.11)],.011,f['steel'],root)
    block('Pedal lyre foot',(-2.95,0,.24),(.40,1.54,.25),f['black'],root)
    for y in (-.61,.61):
        pipe('Pedal lyre post',[(-2.94,y,.31),(-2.98,y,z-.36)],.092,f['black'],root)
    pedals = []
    for y in (-.38,0,.38):
        pedal = group('Pedal pivot', (-2.99, y, .22), root)
        block('Brass pedal',(-.30,0,0),(.73,.16,.068),f['bronze'],pedal,edge=.033)
        pedals.append(pedal)
    rod = pipe('Right-pedal pushrod',[(-2.91,-.38,.29),(-2.91,-.38,z-.19)],.042,f['bronze'],root)
    return active, pedals[0], rod


def state(beat, t, supported=True):
    strike = STRIKE_ANGLE
    if beat == 'opening':
        key = segment(t, ((0,0),(.45,0),(.81,1),(1.11,.40),(1.45,1),(2.05,0),
                          (3.42,0),(3.83,1),(4.51,.38),(4.93,1),(5.58,0)))
        return key, key*.16, 0., 0., 0.
    if beat == 'strike':
        key = segment(t, ((0,0),(1.12,0),(3.63,.44),(4.24,.44),(7.34,.76),(8.1,.76)))
        return key, key*.243, 0., 0., 0.
    if beat == 'escape':
        key = segment(t, ((0,.46),(2.78,.46),(3.84,.74),(4.31,.74),(5.68,.92),(6.66,.92),(7.52,1)))
        hammer = segment(t, ((0,.111),(2.78,.111),(3.84,.180),(5.68,.192),(6.70,.192),
                              (7.15,strike),(7.26,strike),(7.76,.10),(9.40,.083)))
        release = move(t, 3.83, 5.58)
        return key, hammer, release, 0., move(t,7.15,7.30)
    if beat == 'catch':
        hammer = segment(t, ((0,strike),(.6,strike),(3.28,.088),(6.5,.088)))
        return 1., hammer, 1., 0., move(t,.6,.77)*.85
    if beat == 'reset':
        key = segment(t, ((0,1),(1.63,1),(3.21,.51),(10.6,.51)))
        hammer = segment(t, ((0,.088),(1.62,.088),(3.21,.100),(5.32,.100),(6.56,.141),(10.6,.141)))
        return key, hammer, 1-move(t,7.14,8.62), move(t,4.28,6.59), .65
    if beat == 'compare':
        key = segment(t, ((0,0),(.85,0),(1.62,1),(2.65,1),(3.36,.51),(5.26,.51),(6.13,1),(8.2,1),(9.1,.2)))
        hammer = segment(t, ((0,0),(.85,0),(1.62,strike),(1.73,strike),(2.32,.088),
                              (3.36,.141 if supported else .065),(5.26,.141 if supported else .065),
                              (6.13,strike if supported else .086),(6.26,strike if supported else .086),
                              (6.80,.088),(9.1,.055)))
        withdrawn = segment(t, ((0,0),(1.30,0),(1.61,1),(3.40,1),(4.16,0 if supported else 1),
                                (5.78,0 if supported else 1),(6.12,1),(9.1,1)))
        vibration = .93*move(t,1.62,1.75)*(1-.4*move(t,1.8,5.4))
        if supported:
            vibration = max(vibration, move(t,6.13,6.26))
        return key, hammer, withdrawn, float(supported)*move(t,3.3,3.8), vibration
    struck = beat == 'pedal'
    key = 1-move(t,4.02,5.06)
    pedal = move(t,.48,1.60) if struck else 0.
    damping = max(pedal,key)
    vibration = (.85 if not struck else .72) * damping
    return key,.088*key,1.,pedal,vibration


def pose_action(p, beat, t, *, supported=True):
    key, angle, withdrawn, spring, amplitude = state(beat, t, supported)
    p['key'].rotation_euler.y = -.204*key
    p['hammer'].rotation_euler.y = angle
    p['head'].rotation_euler.y = -angle
    p['wippen'].rotation_euler.y = .253*key
    roll_x, roll_z = shifted(rotate(KNUCKLE, angle), HAMMER)
    jack_x, jack_z = shifted(rotate(p['jack_pivot'], .253*key), p['wippen_origin'])
    # When freed by the regulating button, the jack tip swings away from the roller.
    align = atan2(roll_x-jack_x, roll_z-.168-jack_z)
    p['jack'].rotation_euler.y = align - .253*key + .46*withdrawn
    p['repetition'].rotation_euler.y = -.25*key + .084*spring
    p['damper'].location.z = STRING_HEIGHT+.113+.31*max(key, spring if beat == 'pedal' else 0.)
    for string in p['strings']:
        center = string.data.splines[0].points[1]
        center.co.z = STRING_HEIGHT + .039*amplitude*sin(t*41)
    pulse_time = (beat == 'escape' and 7.14 <= t < 7.57 or
                  beat == 'compare' and (1.60 <= t < 2.00 or supported and 6.11 <= t < 6.55))
    p['pulse'].hide_render = not (pulse_time and angle >= .16)
    trace = p['trace']
    trace.hide_render = amplitude < .034
    for i, point in enumerate(trace.data.splines[0].points):
        f = i/30
        point.co.z = STRING_HEIGHT + .17*amplitude*sin(f*pi)*sin(f*3*tau-t*38)


def build(index):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 16)
    scene.render.fps = 30
    beat, offset, center, direction, distance, stage = VIEWS[index]
    stage_props = beat in ('opening','pedal') and index != 13
    if stage_props:
        ivory, pedal, rod = piano_body(surfaces(), cutaway=index == 12)
    f = surfaces() if not stage_props else None
    if stage_props:
        parts = []
    elif beat == 'compare':
        parts = [create_action('Primary action', (0,0,2.34), f),
                 create_action('Support-disabled action', (0,0,-1.68), f)]
    else:
        parts = [create_action('Primary action', (0,0,0), f)]
    product_stage(scene, stage, center, max(distance/4, 1.), floor=0 if stage_props else -2.03)
    cam = bpy.data.objects.new('Observation', bpy.data.cameras.new('Observation'))
    scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    scene.camera = cam
    camera(cam, center, direction, distance)

    def pose(time):
        t = time+offset
        if stage_props:
            key, _, _, pedal_travel, _ = state(beat,t)
            ivory.location.z = MECHANISM_Z+.06-.096*key
            pedal.rotation_euler.y = -.205*pedal_travel
            rod.location.z = .062*pedal_travel
        for i, part in enumerate(parts):
            pose_action(part, beat, t, supported=i == 0)

    def measure(graph):
        if stage_props:
            return {'key_height': ivory.evaluated_get(graph).matrix_world.translation.z}
        return {'hammer_height': parts[0]['head'].evaluated_get(graph).matrix_world.translation.z}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True, parents=True)
    for frame in range(0, count, 5 if args.preview else 1):
        destination = folder / f'{frame:05}.jpg'
        if destination.exists():
            continue
        pose(frame / 30.)
        scene.render.filepath = str(destination)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
