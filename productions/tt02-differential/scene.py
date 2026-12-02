"""TT-02 layout and a sectional, qualitative bevel-differential reconstruction."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parents[1] / 'blender')]
from cinematic import area, finish, studio_world
from product_visuals import loft, observe
from production_asset import append_parts

geo = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet' / 'scene.py'))
block, cylinder, ease, group, ring, surface = (
    geo[name] for name in ('block', 'cylinder', 'ease', 'group', 'ring', 'surface'))


def tube(name, profile, material, parent, *, axis='x', location=(0, 0, 0), section=False):
    part = ring(name, profile, material, parent, start=.49*pi if section else 0,
                end=1.55*pi if section else tau, sides=64)
    part.location = location
    if axis == 'x':
        part.rotation_euler.y = pi / 2
    if axis == 'y':
        part.rotation_euler.x = -pi / 2
    return part


def axle(name, radius, length, material, parent, x=0, *, axis='x'):
    part = cylinder(name, radius, length, 0, material, parent, sides=36, edge=.025)
    part.location.x = x
    if axis == 'x':
        part.rotation_euler.y = pi / 2
    if axis == 'y':
        part.rotation_euler.x = -pi / 2
    return part


def gear(name, parent, count, radius, thick, material, *, taper=.69):
    # Rounded root and a narrowed tooth tip along each conical tooth section.
    teeth = ((-.50,.81),(-.32,.81),(-.24,.91),(-.17,1),(.17,1),(.24,.91),(.32,.81),(.48,.81))
    profile = [((tooth + phase) * tau / count, r * radius)
               for tooth in range(count) for phase, r in teeth]
    levels = [(0, 1), (thick*.18, .975), (thick, taper)]
    n = len(profile)
    vertices = [(r*scale*cos(a), r*scale*sin(a), z) for z, scale in levels for a, r in profile]
    faces = [tuple(reversed(range(n))), tuple(range(2*n, 3*n))]
    faces.extend((i+j*n, (i+1)%n+j*n, (i+1)%n+(j+1)*n, i+(j+1)*n)
                 for j in range(2) for i in range(n))
    return surface(name, vertices, faces, material, parent)


def wheel(parent, x, palette, side):
    tire, hub, bright = (palette[key] for key in ('rubber', 'wheel', 'white'))
    tube('Rally block tire', ((1.63,-.58),(2.01,-.64),(2.20,-.54),(2.28,-.36),
                             (2.28,.36),(2.20,.54),(2.01,.64),(1.63,.58)), tire, parent,
         location=(x,0,0))
    tube('Molded wheel rim', ((1.48,-.56),(1.64,-.56),(1.67,-.50),(1.67,.50),
                              (1.64,.56),(1.48,.56)), hub, parent, location=(x,0,0))
    axle('Wheel hub', .56, 1.1, hub, parent, x)
    for i in range(12):
        angle = i*tau/12
        spoke = block('Rim spoke', (x+side*.43, sin(angle), cos(angle)), (.20,.20,1.17),
                      hub, parent, edge=.045)
        spoke.rotation_euler.x = -angle
    tread = block('Molded tread block', (x-.32,0,2.285), (.53,.29,.105), tire, parent, edge=.025)
    for i in range(44):
        angle = i*tau/22 + (i//22)*.14
        tile = tread if i == 0 else tread.copy()
        if i:
            bpy.context.collection.objects.link(tile)
        tile.location = (x + (-.32 if i < 22 else .32), 2.286*sin(angle), 2.286*cos(angle))
        tile.rotation_euler.x = -angle
    block('White rotation marker', (x+side*.64,0,1.91), (.07,.31,.32), bright, parent, edge=.020)
    block('Tread rotation marker', (x,0,2.353), (.46,.40,.065), bright, parent, edge=.020)


def differential(root, palette, *, wheels, section):
    steel, resin, plastic, white, amber = (palette[k] for k in ('steel','ivory','black','white','amber'))
    carrier = group('Carrier motion', parent=root)
    housing = group('Gear case and ring gear', parent=carrier)
    tube('Carrier half with formed shoulder', ((.58,-1.32),(.81,-1.32),(.88,-.98),
         (1.48,-.72),(1.53,-.57),(1.53,.60),(1.46,.75),(.83,1.04),(.81,1.29),
         (.57,1.29),(.57,.88),(1.25,.57),(1.25,-.55),(.57,-.89)), plastic, housing, section=section)
    drive = group('Ring tooth datum', (-.72,0,0), housing)
    drive.rotation_euler.y = pi/2
    if not section:
        gear('Input transfer ring', drive, 38, 1.80, .30, resin, taper=.93)
    else:
        tube('Sectioned ring flange', ((1.23,-.84),(1.73,-.84),(1.80,-.80),
              (1.74,-.57),(1.23,-.54)), resin, housing, section=True)
    block('Carrier white datum', (-.77,-.03,1.409), (.35,.21,.12), amber, housing, edge=.021)
    shafts = []
    for side, name in ((-1,'Left output'),(1,'Right output')):
        output = group(name, parent=root)
        gear_group = group(name + ' bevel', (side*.91,0,0), output)
        gear_group.rotation_euler.y = -side*pi/2
        gear(name + ' side gear', gear_group, 16, 1.040, .47, resin)
        axle(name + ' collar', .40, .37, steel, output, side*1.24)
        axle(name + ' shaft', .165, 3.25 if wheels else 2.10, steel, output, side*(2.95 if wheels else 2.34))
        axle(name + ' stepped outdrive', .31, .51, steel, output, side*1.63)
        block(name + ' contrast datum', (side*2.85,0,.18), (.28,.21,.13),
                     palette['blue'] if side < 0 else palette['amber'], output, edge=.025)
        if wheels:
            wheel(output, side*5.52, palette, side)
        shafts.append(output)
    axle('Steel spider crosspin', .11, 2.48, steel, carrier, axis='z')
    spiders = []
    for side in (-1, 1):
        bearing = group('Spider pin seat ' + str(side), (0,0,side*.96), carrier)
        if side > 0:
            bearing.rotation_euler.x = pi
        spider = group('Spider relative rotation ' + str(side), parent=bearing)
        gear('Resin spider bevel', spider, 10, .785, .46, palette['gold'])
        axle('Crosspin visible cap', .135, .098, steel, spider, axis='z')
        block('Spider clock mark', (.44,0,-.012), (.22,.15,.037), white, spider, edge=.008)
        spiders.append(spider)
    return carrier, housing, shafts, spiders


def chassis(root, palette):
    dark, alloy, black = (palette[k] for k in ('black','steel','rubber'))
    block('Molded bathtub bottom', (0,0,-.82), (7.3,16.0,.32), dark, root, edge=.17)
    for side in (-1,1):
        rail = group('Rounded molded side rail', parent=root)
        rail.rotation_euler.z = pi/2
        loft('Bathtub molded side rail', [
            (-7.4,-side*2.35,-.48,.15,.23,.22), (-6,-side*3.12,-.35,.17,.40,.29),
            (0,-side*3.45,-.33,.17,.48,.36), (5.4,-side*3.12,-.32,.19,.41,.34),
            (7.4,-side*2.35,-.48,.14,.23,.22),
        ], dark, parent=rail, source='TT-02 bathtub layout, visual proportions')
        for y in (-4.4, -.8, 2.8, 5.1):
            block('Inner reinforcement rib', (side*3.19,y,-.48), (.59,.24,.62), dark, root, edge=.05)
    axle('Longitudinal prop shaft', .16, 12.9, alloy, root, axis='y').location.z = .21
    for y in (-7.60, 7.60):
        block('Gearbox molding', (0,y,-.53), (3.5,2.52,.70), dark, root, edge=.15)
        for side in (-1,1):
            block('Lower suspension arm', (side*3.65,y,-.57), (2.65,1.38,.22), dark, root, edge=.11)
            axle('Suspension shock body', .27, 1.63, alloy, root, side*4.4, axis='z').location.y = y
            axle('Suspension friction sleeve', .33, .42, black, root, side*4.4, axis='z').location.y = y
    can = axle('540 motor can', 1.18, 2.67, alloy, root, 1.54, axis='y')
    can.location.y = 5.09
    block('Battery pack', (-1.70,-.2,.22), (2.35,9.35,1.65), black, root, edge=.20)


def build(shot):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.fps = 30
    studio_world(scene, (.15,.17,.24), .51)
    area(scene, 'Long overhead', (2,-7,12), (0,0,0), 3000, (10,7), (.84,.91,1))
    area(scene, 'Warm rear strip', (-5,6,8), (0,0,0), 2000, (4,10), (1,.82,.64))
    area(scene, 'Front detail', (1,-6,3), (0,0,0), 650, (4,3))
    palette = {key: finish(key, family, color=color, roughness=rough) for key, family, color, rough in (
        ('black','abs',(.035,.046,.056),.35), ('rubber','hard_rubber',(.024,.029,.039),.57),
        ('ivory','nylon',(.74,.69,.54),.32), ('gold','nylon',(.77,.50,.17),.34),
        ('wheel','coated_metal',(.45,.26,.065),.33), ('steel','steel',(.55,.60,.68),.25),
        ('white','abs',(.94,.95,1),.35), ('blue','abs',(.039,.39,.71),.36),
        ('amber','abs',(.93,.25,.052),.36), ('floor','abs',(.097,.123,.158),.65),
    )}
    floor = block('Workshop background', (0,0,-2.51), (120,120,.25), palette['floor'], edge=0)
    camera = bpy.data.objects.new('Observation lens', bpy.data.cameras.new('Observation lens'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    if shot == 2:
        movement = group('Steering demonstration pivot')
        steering = append_parts(HERE / 'steering.asset.json')['steering_bellcrank']
        steering.parent = movement
        steering.scale *= 180
        steering.data.materials.clear()
        steering.data.materials.append(palette['ivory'])
        axle('Stationary bench datum', .43, .81, palette['steel'], None, axis='z')
        floor.location.z = -.54

        def pose(t):
            movement.rotation_euler.z = .26 * sin(t*.85)
            observe(camera, (.40,0,.20), (1,-4,7), 14.6, 51, screen=(.50,.54))

        return scene, pose, lambda graph: {}

    whole = shot in (0,1,8)
    show_wheels = whole or shot in (6,7)
    if whole:
        chassis_root = group('TT-02 reference layout')
        chassis(chassis_root, palette)
        front_root = group('Front axle installed position', (0,-7.60,0), chassis_root)
        rear_root = group('Rear axle installed position', (0,7.60,0), chassis_root)
        front = differential(front_root, palette, wheels=True, section=shot == 1)
    else:
        rear_root = group('Differential datum')
    rear = differential(rear_root, palette, wheels=show_wheels, section=shot != 0)
    if shot == 7:
        block('Low adhesion demonstration surface', (-5.45,0,-2.335), (2.5,8,.10), palette['blue'], edge=.05)
        block('High adhesion demonstration surface', (5.45,0,-2.335), (2.5,8,.10), palette['rubber'], edge=.05)
    if shot == 6:
        for side in (-1,1):
            block('Static 12 o’clock index', (side*5.52,.14,2.55), (.72,.14,.055),
                  palette['blue'] if side < 0 else palette['amber'], edge=.025)

    def place(parts, theta, divergence, separation=0):
        carrier, housing, shafts, spiders = parts
        carrier.rotation_euler.x = theta
        housing.location.x = -2.65 * separation
        for i, side in enumerate((-1,1)):
            shafts[i].rotation_euler.x = theta + side*divergence
            shafts[i].location.x = side * (2.2 if side > 0 else 1.5) * separation
            spiders[i].rotation_euler.z = side * divergence * 16/10

    def pose(t):
        theta = divergence = separation = 0.
        if shot == 0:
            theta = .60*t
            divergence = .26*t
            observe(camera, (0,4.8,0), (1, -1.8, 2.6), 28 - .48*t, 44, screen=(.51,.56))
        elif shot == 1:
            theta = .35*t
            move = ease(t, 2., 11.)
            observe(camera, (0, 2+5.5*move, .15), (1., -1.4, 2.5), 28-15*move, 47, screen=(.51,.56))
        elif shot == 3:
            separation = ease(t, .6, 6.2) * (1-ease(t, 10.4, 13.6))
            observe(camera, (0,0,.15), (1.,-4.,3.6), 12.8+1.15*separation, 47, screen=(.51,.57))
        elif shot in (4,5):
            theta = .48*t
            divergence = .35 * max(0,t-3.) if shot == 5 else 0
            closer = ease(t, 5.2, 12.0) if shot == 5 else 0.
            observe(camera, (0,0,.10), (1.,-4.,3.6), 12.8-4.1*closer, 47, screen=(.51,.57))
        elif shot == 6:
            theta = tau * ease(t, 1.5, 9.2)
            divergence = theta
            observe(camera, (0,0,.12), (.08,-2.,4.), 21., 45, screen=(.51,.61))
        elif shot == 7:
            theta = .55*t
            divergence = -.49*t
            observe(camera, (0,0,.12), (.38,-2.,3.7), 22., 48, screen=(.51,.56))
        else:
            theta = .4*t
            divergence = .13*t
            move = ease(t, 2.4, 11.)
            observe(camera, (0,7.5-6.*move,.15), (1.,-1.4,2.5), 13+14*move, 47, screen=(.51,.56))
        place(rear, theta, divergence, separation)
        if whole:
            place(front, theta, divergence)

    def measure(graph):
        return {'case_angle': rear[0].evaluated_get(graph).rotation_euler.x}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene, pose, measure = build(args.shot)
    count = json.loads(args.timing.read_text())[args.shot]
    pose(0)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True)
    for frame in range(0, count, 5 if args.preview else 1):
        target = folder / f'{frame:05d}.jpg'
        if not target.is_file():
            pose(frame/30)
            scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
