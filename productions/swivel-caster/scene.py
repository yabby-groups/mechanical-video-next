"""Reference-driven steel caster and planar rolling kinematics."""

import argparse
import json
from math import atan, cos, exp, log, pi, sin, tan
from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import finish, render_settings
from observation_path import observation_path
from product_stage import product_stage
from product_visuals import loft

geometry = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, ease, group, ring, bead, pipe = (
    geometry[name] for name in ('block', 'cylinder', 'ease', 'group', 'ring', 'bead', 'pipe'))
RADIUS, LEAD, PLATE_Z = 1., .83, 2.67


def rolling(distance, lead, initial):
    """Solution of the no-lateral-slip constraint for a straight pivot path."""
    angle = 2 * atan(tan(initial / 2) * exp(-distance / lead))
    rotation = lead / RADIUS * log(sin(initial) / sin(angle))
    return angle, rotation


def make_caster(materials, name, *, base=(0., 0., 0.), lead=LEAD):
    zinc, metal, rubber, hub = (materials[key] for key in ('zinc', 'steel', 'tread', 'hub'))
    following = group(name, base)
    swivel = group(name + ' swivel axis', parent=following)
    wheel = group(name + ' wheel axle', (-lead, 0, RADIUS), swivel)
    plate = block(name + ' mounting plate', (0, 0, PLATE_Z), (2.15, 1.72, .14), zinc, following, edge=.09)
    head = cylinder(name + ' upper race', .72, .16, 2.51, zinc, following, edge=.045)
    race = cylinder(name + ' fork race', .76, .16, 2.34, zinc, swivel, edge=.06)
    shoulders = ((-lead - .44, 0, .99, .053, .18, .28),
                 (-lead - .36, 0, 1.27, .064, .24, .50),
                 (-lead - .10, 0, 1.61, .081, .61, .61),
                 (-lead + .19, 0, 1.75, .081, .66, .52),
                 (-.18, 0, 1.97, .077, .52, .38),
                 (.20, 0, 2.13, .067, .25, .23),
                 (.44, 0, 2.19, .058, .12, .17))
    for side in (-1, 1):
        # Two formed side cheeks. The flare and stamped radii are visual reconstruction.
        sections = [(x, side * width, z, thickness, lower, upper)
                    for (x, _, z, thickness, lower, upper), width in
                    zip(shoulders, (.43, .44, .46, .49, .49, .45, .32), strict=True)]
        loft(name + f' pressed fork {side}', sections, zinc, parent=swivel, sides=24,
             source='Blickle LE pressed steel bracket exterior')
    tyre = ring(name + ' rounded tread',
                ((.70,-.28),(.94,-.28),(.985,-.225),(1.,-.15),(1.,.15),
                 (.985,.225),(.94,.28),(.70,.28)), rubber, wheel, sides=64)
    tyre.rotation_euler.x = pi/2
    wheel_core = ring(name + ' moulded core',
                      ((.14,-.33),(.41,-.33),(.45,-.273),(.72,-.248),(.74,-.18),
                       (.74,.18),(.72,.248),(.45,.273),(.41,.33),(.14,.33)), hub, wheel, sides=56)
    wheel_core.rotation_euler.x = pi/2
    axle = cylinder(name + ' axle', .122, 1.17, 0, metal, swivel, sides=32, edge=.018)
    axle.location = (-lead,0,RADIUS)
    axle.rotation_euler.x = pi/2
    nut = cylinder(name + ' hexagonal axle nut', .235, .13, 0, zinc, swivel, sides=6, edge=.013)
    nut.location = (-lead, -.585, RADIUS)
    nut.rotation_euler.x = pi/2
    return following, swivel, wheel, plate, head, race


def build(shot):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 32)
    scene.render.fps = 30
    material = {
        'zinc': finish('Clean blue-passivated zinc', 'zinc', roughness=.33,
                       grain_mm=(.16,.17,.16), bump_mm=.006, mm_per_unit=40),
        'steel': finish('Bearing steel', 'polished_steel'),
        'tread': finish('Grey demonstration tread', 'hard_rubber', color=(.14,.145,.15),
                        grain_mm=(.21,.21,.20), bump_mm=.006, mm_per_unit=40, illustrative=True),
        'hub': finish('Dark moulded core', 'pp', color=(.035,.041,.045), illustrative=True),
        'cart': finish('Workshop cart powder coat', 'coated_metal', color=(.044,.239,.188), roughness=.32),
        'trace': finish('Illustrative projection', 'coated_metal', color=(.90,.44,.08)),
    }
    style = 'workbench' if shot in (0, 6) else 'experiment' if shot in (4, 5) else 'inspection'
    product_stage(scene, style, (1, 0, 1.4), 2.3, floor=-.025)
    root, swivel, wheel, plate, head, race = make_caster(material, 'Caster')
    alternate = None
    if shot == 5:
        alternate = make_caster(material, 'Long lead', base=(0, 3.0, 0), lead=1.35)
    if shot in (0, 6):
        block('Powder-coated cart corner', (.7, .88, 3.01), (5.2, 3.9, .57), material['cart'], root, edge=.20)
        block('Cargo tray', (.8, 1.02, 3.41), (4.8, 3.52, .22), material['cart'], root, edge=.10)
        pipe('Tubular frame', [(2.67,2.6,3.1),(2.67,2.6,5.8),(2.67,-.8,5.8)],
             .13, material['cart'], root)
        if shot == 6:
            _, fixed_fork, fixed_wheel, *_ = make_caster(material, 'Fixed caster', base=(2.35, 2.4, 0))
            fixed_fork.parent.parent = root
            # A fixed fork attaches directly to the cart. Display only the lower assembly.
            for obj in fixed_fork.parent.children:
                if obj != fixed_fork:
                    obj.hide_render = True
    bearing_layers = []
    if shot == 2:
        for layer, z in enumerate((2.43, 2.58)):
            balls = group('Schematic rolling row ' + str(layer), (0, 0, z), root)
            for index in range(12):
                angle = index * pi / 6
                bead('Illustrative ball', (.55*cos(angle),.55*sin(angle),0), .084, material['steel'], balls)
            bearing_layers.append((balls,z))
    if shot in (3, 4, 5):
        for name, owner, x in [('Pivot projection',root,0),('Wheel reference',swivel,-LEAD)]:
            cylinder(name,.085,.035,.004,material['trace'],owner,sides=32,edge=.008)
        block('Offset projection',(-LEAD / 2,0,.008),(LEAD,.050,.018),material['trace'],swivel,edge=0)
    camera = bpy.data.objects.new('Caster camera', bpy.data.cameras.new('Product optics'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.clip_start = .05
    views = (
        ((0, (0,0,1.2),(-.4,-1,.42),7.2,51), (7.5,(2.6,0,1.6),(-.19,-1,.53),7.8,55)),
        ((0, (-.2,0,1.45),(-.6,-1,.59),6.4,57), (7.5,(-.34,0,1.71),(.1,-1,.56),5.5,56)),
        ((0, (0,0,1.96),(-.35,-1,.42),6.6,59), (5.1,(0,0,2.72),(-.28,-1,.51),6.8,59),
         (8.5,(0,0,2.79),(-.16,-1,.28),5.7,58)),
        ((0,(-.35,0,.72),(.24,-1,.22),4.8,59), (7.2,(1.1,0,.90),(-.3,-1,.44),5.5,58)),
        ((0,(2,0,1.07),(-.07,-.65,1),7.3,52), (8.0,(.7,0,1.02),(.13,-.32,1),6.4,51)),
        ((0,(.8,1.5,1),(.05,-.25,1),11.1,46),(8.0,(1.77,1.5,1),(.05,-.18,1),9.9,46)),
        ((0,(.9,.9,1.1),(-.4,-1,.35),9.5,50),(8.0,(3.2,.9,1.22),(-.29,-1,.52),10,50)),
    )
    view = observation_path(camera, [(*row, (.51,.57)) for row in views[shot]])

    def pose(t):
        if shot in (0, 3, 5, 6):
            distance = (2.4 if shot == 3 else 3.3) * ease(t,.67,6.5)
            root.location.x = distance
            swivel.rotation_euler.z, wheel.rotation_euler.y = rolling(distance, LEAD, 1.44)
            if shot == 6:
                fixed_wheel.rotation_euler.y = distance / RADIUS
            if alternate:
                alt_root, alt_swivel, alt_wheel, *_ = alternate
                alt_root.location.x = distance
                alt_swivel.rotation_euler.z, alt_wheel.rotation_euler.y = rolling(distance,1.35,1.44)
        elif shot == 4:
            distance = 3.55 * ease(t,.55,6.75)
            root.location.x = 3.0 - distance
            angle, rotation = rolling(distance, LEAD, pi - .32)
            swivel.rotation_euler.z = pi + angle
            wheel.rotation_euler.y = rotation
        elif shot == 2:
            separation = ease(t,1.0,4.1)
            plate.location.z = PLATE_Z + 1.8 * separation
            head.location.z = 1.30 * separation
            race.location.z = .35 * separation
            for index, (row,z) in enumerate(bearing_layers):
                row.location.z = z + (.52 + .35 * index) * separation
        view(t)

    def measure(graph):
        current = swivel.evaluated_get(graph)
        return {'yaw': current.rotation_euler.z, 'roll': wheel.evaluated_get(graph).rotation_euler.y}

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
        file = folder / f'{frame:05d}.jpg'
        if not file.is_file():
            pose(frame / 30)
            scene.render.filepath = str(file)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
