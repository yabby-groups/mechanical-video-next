"""Original sectional reconstruction of a spring-loaded click wrench."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
BLENDER = HERE.parents[1] / 'blender'
sys.path.insert(0, str(BLENDER))
from cinematic import area, finish, studio_world
from observation_path import observation_path

geo = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, ease, group, pipe, ring = (
    geo[name] for name in ('block', 'cylinder', 'ease', 'group', 'pipe', 'ring'))

PIVOT = -4.10
TIP = 3.39
DEFLECTION = .110
CHAMBER = .53
TAIL_HALF = .144


def axial(name, profile, material, parent, *, half=None):
    bounds = {} if half is None else {'start': half * pi, 'end': (half + 1) * pi}
    obj = ring(name, profile, material, parent, sides=64, **bounds)
    obj.rotation_euler.y = pi / 2
    return obj


def make_wrench(root, materials, sectional, suffix=''):
    steel, chrome, blue, rubber, dark, brass = (materials[key] for key in
        ('steel', 'chrome', 'blue', 'rubber', 'dark', 'brass'))
    tube = group('Wrench body' + suffix, parent=root)
    swing = group('Head relative to torque tube' + suffix, (PIVOT, 0, 0), tube)
    cylinder('Round ratchet head', .69, .40, 0, chrome, swing, edge=.10).location.x = -1.05
    cylinder('Ratchet backing plate', .53, .075, .226, dark, swing,
             edge=.03).location.x = -1.05
    block('Ratchet direction selector', (-1.05,.04,.292), (.38,.20,.12), steel, swing, edge=.055)
    block('Square 3/8 drive', (-1.05,0,-.36), (.34,.34,.34), steel, swing)
    collar = cylinder('Socket', .43,.67,-.73,steel,swing,edge=.035)
    collar.location.x = -1.05
    for i in range(6):
        mark = block('Socket flank', (-1.05,0,-.89), (.43,.58,.22), steel,swing,edge=.025)
        mark.rotation_euler.z = i*pi/3
    block('Head lever and stop flank', (1.74,0,0), (3.55,TAIL_HALF*2,.32), steel,swing,edge=.045)
    cylinder('Transverse pivot pin', .164, 1.04, 0, chrome, tube, edge=.022).location.x = PIVOT
    case_profile = ((.56,-4.64),(.61,-4.49),(.61,4.62),(.58,4.78),
                    (CHAMBER,4.70),(CHAMBER,-4.55))
    lower = axial('Honed steel tube lower section', case_profile, chrome, tube, half=0)
    cover = axial('Honed steel tube upper section', case_profile, chrome, tube, half=1)
    cover.hide_render = sectional
    grip = group('Indexed blue handle' + suffix, parent=tube)
    body_profile = ((.65,2.90),(.72,3.03),(.82,3.21),(.90,5.32),(.86,5.77),
                    (.70,5.89),(.60,5.89),(.60,3.08))
    axial('Molded blue handle', body_profile, blue, grip, half=0 if sectional else None)
    axial('End locking ring', ((.82,5.70),(.91,5.76),(.91,6.04),(.86,6.13),
                               (.61,6.13),(.60,5.70)), dark, grip, half=0 if sectional else None)
    for i in range(7):
        x = 3.28 + i*.32
        axial('Grip rib', ((.82,x),(.88,x+.045),(.89,x+.13),(.83,x+.17)),
              rubber, grip, half=0 if sectional else None)

    setting = group('Rear spring seat' + suffix, parent=tube)
    axial('Rear spring seat machined face', ((0,0),(.42,0),
          (.42,.17),(.29,.23),(0,.23)), steel, setting)
    screw = [(4.38+i*.009,.28*cos(i*tau/32),.28*sin(i*tau/32)) for i in range(181)]
    pipe('Adjustment screw visible helix', screw, .035, steel, tube)
    piston = group('Front spring seat' + suffix, parent=tube)
    axial('Front spring seat washer', ((0,-.18),(.37,-.18),(.40,-.11),(.40,.08),(0,.08)),
          steel, piston)
    latch = block('Trip block' + suffix, (-.46,0,0), (.52,.35,.27), brass, tube, edge=.026)
    turns = 7
    count = 168
    coil = pipe('Compression spring' + suffix, [(0,0,0)]*(count+1), .052, steel, tube)
    points = coil.data.splines[0].points
    circle = [(cos(i*tau*turns/count), sin(i*tau*turns/count)) for i in range(count+1)]

    def pose(bend, preload, handle_angle, strike_drive=0., reveal=0.):
        # Counter-rotate at the head so the tested socket remains centered on the fastener.
        tube.rotation_euler.z = strike_drive - bend
        # The head axis stays fixed in world space through the two relative rotations.
        tube.location = (PIVOT * (1 - cos(bend-strike_drive)),
                         PIVOT * sin(bend-strike_drive), 0)
        swing.rotation_euler.z = bend
        cover.location.z = 1.38 * reveal
        cover.hide_render = sectional or reveal >= .995
        grip.rotation_euler.x = handle_angle if not sectional else 0
        amount = bend / DEFLECTION
        tail = PIVOT + TIP * cos(bend)
        latch.rotation_euler.z = -.72 * amount
        latch.location.x = tail + .245*cos(latch.rotation_euler.z)
        latch.location.y = TIP*sin(bend) - .245*sin(.72*amount)
        front = -.06 + .10*sin(pi*amount)
        rear = 4.02 - preload
        piston.location.x = front
        setting.location.x = rear
        for i, (point, radial) in enumerate(zip(points, circle, strict=True)):
            x = front + .13 + (rear - front - .18) * i/count
            point.co = (x, .32*radial[0], .32*radial[1], 1.)
    return pose, latch, piston


def context(root, materials, bicycle):
    start = -5.15
    if bicycle:
        teal = materials['frame']
        pipe('Seat tube', [(start,-1.5,-3.42),(start,1.65,-3.42)], .68, teal, root)
        pipe('Frame top tube', [(start,1.30,-3.41),(start+4.4,4.2,-3.40)], .49, teal, root)
        band = axial('Split seatpost collar', ((.68,-.32),(.79,-.32),(.79,.32),(.68,.32)),
                     materials['dark'], root)
        band.rotation_euler.x = pi/2
        band.rotation_euler.y = 0
        band.location = (start, 0, -2.27)
        band.rotation_euler.x = pi/2
        pipe('Seatpost', [(start,-2.75,-2.27),(start,.6,-2.27)], .61, materials['steel'], root)
        block('Seat clamp bolt ear', (start,.0,-1.53), (1.,.48,.48), materials['dark'], root)
    else:
        block('Anodized workholding fixture', (start,0,-1.68), (3.4,2.95,.63),
              materials['dark'], root, edge=.16)
    cylinder('Shank and socket fastener', .264,.48,-1.21,materials['steel'],root,
             sides=6,edge=.028).location.x = start


# Each view uses the same action clock. The second camera key may arrive at a different world target.
VIEWS = (
    ((0, (0,0,0), (-.19,-.55,1), 17, 43),
     (4, (0,0,0), (-.19,-.55,1), 17, 43),
     (10, (-3.9,0,0), (-.15,-.55,1), 8.5, 51)),
    ((0, (-3.7,0,0), (-.12,-.50,1), 8.5, 45),
     (3.6, (-3.08,0,0), (-.1,-.55,1), 7.5, 50),
     (8.8, (.27,0,0), (.18,-.39,1), 8.2, 49),
     (12, (1.1,0,0), (.15,-.36,1), 5.4, 50)),
    ((0, (-3.1,0,0),(-.15,-.35,1), 8, 47),
     (5.1, (-.77,0,.05), (.14,-.24,1), 3.3, 50),
     (8.1, (-.77,0,.05), (.14,-.24,1), 3.3, 50),
     (12.5, (-.91,.18,0), (.1,-.29,1), 2.8, 46)),
    ((0, (.24,.05,0), (.12,-.38,1), 4.8, 48),
     (5.6, (-.70,0,0), (.12,-.38,1), 3.7, 48),
     (9.9, (-3.36,0,0), (-.14,-.62,1), 8.4, 48)),
    ((0, (4.1,0,0), (.21,-.55,1), 6.4, 49),
     (4.6, (3.38,0,0), (.1,-.34,1), 5.8, 49),
     (9.6, (3.38,0,0), (.1,-.34,1), 5.8, 49),
     (14.5, (.46,0,0), (.14,-.33,1), 8.2, 47)),
    ((0, (-.9,0,0), (.01,-.15,1), 11.9, 50),
     (3.9, (-.5,0,0), (.01,-.15,1), 10.7, 49),
     (14.5, (-.5,0,0), (.01,-.15,1), 10.7, 49)),
    ((0, (-3.99,0,-.80),(-.28,-.72,1), 10.0, 46),
     (6.4, (.12,0,-.52), (-.18,-.63,1), 16.5, 44),
     (9.8, (.12,0,-.52), (-.18,-.63,1), 16.5, 44),
     (13.4, (-2,0,-.42),(-.22,-.64,1), 13.6, 46)),
)


def pulse(t, starts, stops):
    return DEFLECTION * ease(t, *starts) * (1 - ease(t, *stops))


def build(shot):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.fps = 30
    studio_world(scene, (.26,.31,.36), .56)
    area(scene, 'Long bench light',(-3,-7,9),(0,0,0),2400,(12,4),(.86,.93,1))
    area(scene, 'Soft top key',(3,5,9),(0,0,0),2700,(10,5),(1,.91,.76))
    area(scene, 'Handle edge',(7,-1,5),(2,0,0),1200,(5,3),(.62,.77,1))
    values = {
        'chrome': ('steel', (.54,.60,.65), .24),
        'steel': ('steel', (.29,.35,.41), .31),
        'blue': ('abs', (.022,.193,.365), .34),
        'rubber': ('hard_rubber', (.029,.069,.104), .56),
        'dark': ('coated_metal', (.050,.064,.077), .40),
        'brass': ('steel', (.61,.39,.151), .35),
        'frame': ('coated_metal', (.051,.24,.22), .39),
        'bench': ('coated_metal', (.19,.23,.25), .61),
    }
    materials = {key: finish(key, kind, color=color, roughness=roughness)
                 for key, (kind,color,roughness) in values.items()}
    block('Matte blue-gray bench', (0,0,-4.2),(160,160,.3),materials['bench'],edge=.0)
    root = group('Fixed work reference', (0,-1.32 if shot == 5 else 0,0))
    wrench, latch, piston = make_wrench(root, materials, shot in (2,3,5))
    right = None
    if shot == 5:
        right = make_wrench(group('Second work reference', (0,1.32,0)), materials, True, ' high')[0]
    if shot in (0, 6):
        context(root, materials, shot == 6)
    camera = bpy.data.objects.new('Observation camera', bpy.data.cameras.new('Bench optics'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    view = observation_path(camera, [(*key, (.50,.56)) for key in VIEWS[shot]])
    reveal = lambda t: ease(t,1.4,3.8) if shot == 1 else ease(t,1.55,4.35) if shot == 4 else 0.

    def pose(t):
        angle, preload, spin, output = 0., .22, 0., 0.
        if shot == 0:
            angle = pulse(t, (2.05,2.43), (8.6,10.7))
        elif shot == 2:
            angle = pulse(t, (5.64,7.08), (13.05,14.65))
        elif shot == 3:
            angle = DEFLECTION * (1-ease(t,.32,2.14)) + pulse(t,(4.29,4.56),(10.65,11.71))
            output = .083 * ease(t,7.11,9.8) * (1-ease(t,10.65,11.71))
        elif shot == 4:
            preload = .12 + .56 * ease(t,2.45,8.8)
            spin = 1.95 * ease(t,2.45,8.8)
        elif shot == 5:
            angle = pulse(t,(6.14,6.68),(15.65,16.82))
            right(pulse(t,(8.82,9.36),(15.65,16.82)), .68, 0.)
        elif shot == 6:
            angle = pulse(t, (10.13,10.44), (10.65,11.35))
            angle += pulse(t,(2.68,2.93),(3.10,3.7))
        wrench(angle, preload, spin, output, reveal(t))
        view(t)

    def measure(graph):
        return {'trip_angle': scene.objects['Head relative to torque tube'].evaluated_get(graph).rotation_euler.z,
                'plunger_x': piston.evaluated_get(graph).location.x,
                'trip_block_angle': latch.evaluated_get(graph).rotation_euler.z}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot)
    pose(0)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True)
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        if path.exists():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
