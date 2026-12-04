"""Original Blender illustrations of vacuum flasks and heat transfer."""
import argparse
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

geometry = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, group, pipe, ring, bead, camera, setup, ease = (
    geometry[name] for name in ('block', 'cylinder', 'group', 'pipe', 'ring', 'bead',
                                'camera', 'setup', 'ease')
)
FPS = 30


def finish():
    values = {
        'green': ((.045, .25, .22), .42, .28),
        'steel': ((.64, .76, .8), .86, .25),
        'dark': ((.025, .041, .05), .1, .42),
        'wood': ((.30, .135, .067), .0, .49),
        'floor': ((.10, .15, .19), .2, .48),
        'glass': ((.20, .60, .64), .52, .22),
        'bronze': ((.46, .23, .08), .72, .34),
        'cold': ((.035, .48, .77), .27, .32),
        'hot': ((.83, .22, .036), .31, .28),
        'ice': ((.39, .82, .91), .12, .15),
        'steam': ((.68, .85, .92), .05, .55),
    }
    materials = {name: surface(name, *value) for name, value in values.items()}
    orange = materials['hot'].node_tree.nodes.get('Principled BSDF')
    orange.inputs['Emission Color'].default_value = (1, .19, .024, 1)
    orange.inputs['Emission Strength'].default_value = .45
    return materials


def bottle(name, x, f, *, section=False, old=False, silvered=False):
    root = group(name, (x, 0, 0))
    outer = f['glass'] if old else f['green']
    liner = f['glass'] if old and not silvered else f['steel']
    end = pi if section else tau
    profile = [(.03, .12), (.84, .12), (.90, .22), (.90, 3.02),
               (.83, 3.28), (.49, 3.63), (.49, 3.82),
               (.43, 3.82), (.43, 3.65), (.77, 3.24), (.83, 3.0),
               (.83, .25), (.03, .23)]
    inner = [(.015, .40), (.65, .40), (.72, .52), (.72, 2.94),
             (.66, 3.18), (.40, 3.62), (.40, 3.82),
             (.35, 3.82), (.35, 3.65), (.60, 3.16), (.66, 2.93),
             (.66, .54), (.015, .48)]
    if old and not silvered:
        profile[4:6] = [(.90, 3.67), (.90, 3.73)]
        profile[10] = (.83, 3.65)
        inner[4:6] = [(.69, 3.41), (.40, 3.73)]
        ring('historical collar', [(.49, 3.62), (.94, 3.62), (.94, 3.82), (.49, 3.82)],
             f['bronze'], root, end=end, sides=72)
    ring('outer wall', profile, outer, root, end=end, sides=72)
    ring('inner wall', inner, liner, root, end=end, sides=72)
    ring('neck bridge', [(.399, 3.77), (.434, 3.77), (.434, 3.82), (.399, 3.82)],
         liner, root, end=end, sides=72)
    if old:
        return root, None, None
    plug = group('stopper travel', parent=root)
    cylinder('stopper seat', .49, .14, 3.89, f['dark'], plug, sides=48, edge=.025)
    cylinder('stopper insert', .341, .18, 3.76, f['dark'], plug, sides=48, edge=.012)
    cup = group('outer cup travel', parent=root)
    ring('outer cup', [(.03, 4.53), (.71, 4.53), (.75, 4.47), (.77, 3.62),
                       (.69, 3.62), (.67, 4.42), (.03, 4.42)],
         f['green'], cup, end=end, sides=64)
    return root, plug, cup


def mug(name, x, f, *, cool=False):
    cup = group(name, (x, -.40, 0))
    color = f['cold' if cool else 'hot']
    ring('ceramic cup', [(.03, .08), (.51, .08), (.58, .14), (.71, 1.03),
                         (.64, 1.03), (.50, .20), (.03, .18)], f['steel'], cup, sides=48)
    cylinder('beverage surface', .59, .07, .79, color, cup, sides=48, edge=.01)
    if cool:
        for i, (px, py) in enumerate(((-.24, -.08), (.08, .13), (.25, -.22))):
            ice = block('ice cube', (px, py, .86), (.28, .26, .20), f['ice'], cup, edge=.055)
            ice.rotation_euler.z = i * .42
    return cup


def tracers(name, path, material, count=5, radius=.066):
    dots = [bead(name, (0, 0, 0), radius, material) for _ in range(count)]
    points = [Vector(p) for p in path]

    def update(t, gain=1):
        for i, dot in enumerate(dots):
            step = ((t + i/count) % 1) * (len(points)-1)
            idx = int(step)
            dot.location = points[idx].lerp(points[idx+1], step-idx)
            dot.scale = (gain, gain, gain)
    return update


def arrow(name, start, stop, material, parent=None):
    a, b = Vector(start), Vector(stop)
    direction = b-a
    pipe(name, [a, a + direction*.77], .030, material, parent)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=.105, depth=.28,
                                    location=a + direction*.89)
    tip = bpy.context.object
    tip.name = name + ' tip'
    tip.rotation_euler = direction.to_track_quat('Z', 'Y').to_euler()
    tip.data.materials.append(material)
    tip.parent = parent


def build(shot):
    scene, cam = setup(shot)
    scene.eevee.shadow_ray_count = 1
    scene.objects['Front fill'].data.use_shadow = False
    scene.objects['Rim strip'].data.use_shadow = False
    f = finish()
    block('Table', (0, 0, -.24), (26, 16, .46), f['wood'] if shot == 1 else f['floor'],
          edge=.09)
    move = []

    def close(t):
        pass
    if shot == 0:
        bottle('cold flask', -1.3, f)
        bottle('hot flask', 1.43, f)
        mug('ice water', -2.78, f, cool=True)
        mug('tea', 2.95, f)
        move.append((tracers('steam cue', [(2.95, -.4, .96), (3.12, -.4, 1.53),
                                           (2.97, -.4, 2.13)], f['steam'], 5, .05), .46, 1))
        paths = group('heat directions')
        arrow('heat enters', (-4.4, -.25, 2.45), (-2.30, -.25, 2.45), f['hot'], paths)
        arrow('heat leaves', (2.56, -.25, 2.45), (4.43, -.25, 2.45), f['hot'], paths)

        def close(t):
            for part in paths.children:
                part.hide_render = t < 6.55
        target, direction, scale = (0, 0, 2.18), (2, -13, 4), 10.95
    elif shot == 6:
        fillings = []
        for x, color in ((-1.63, 'cold'), (1.63, 'hot')):
            body, plug, cup = bottle(f'{color} flask', x, f, section=True)
            for part in [*plug.children, *cup.children]:
                part.hide_render = True
            fill = cylinder(f'{color} water in liner', .64, .98, .98, f[color], body,
                            sides=60, edge=.014)
            fill.scale.z = 1.2
            stream = tracers(f'{color} water through neck',
                [(x + .88, -.16, 4.95), (x + .17, -.06, 4.73), (x, -.03, 4.30),
                 (x, -.02, 3.70), (x, -.02, 3.06), (x, -.02, 1.47)],
                f[color], 7, .041)
            fillings.append((fill, stream))
        mug('iced drink', -3.11, f, cool=True)
        mug('hot drink', 3.05, f)

        def close(t):
            for fill, stream in fillings:
                wash = ease(t, 9.3, 10.1) * (1.0 - ease(t, 12.1, 13.6))
                stream(t*.85, wash)
                fill.scale.z = .72 + .58*wash + .70*ease(t, 13.3, 16.0)
                fill.location.z = .48*(1.0-fill.scale.z)

        target, direction, scale = (0, -.15, 2.47), (1.2, -12, 4.5), 9.4
    elif shot == 1:
        block('laboratory riser', (0, .07, .12), (7.1, 2.6, .22), f['bronze'], edge=.06)
        original, _, _ = bottle('Dewar section', 1.25, f, section=True, old=True)
        original.location.z = .22
        ring('single wall lab vessel', [(0, .24), (.60, .24), (.70, .38), (.69, 1.70),
                                        (.62, 2.04), (.53, 2.04), (.59, 1.69), (.61, .40),
                                        (0, .32)], f['glass'], group('open container', (-1.65, 0, 0)), sides=56)
        condensed = cylinder('condensed liquid on the bench', .55, .095, 1.52, f['cold'],
                             group('liquid reference', (-1.65, 0, 0)), sides=48)

        def close(t):
            condensed.location.z = -.50 * ease(t, 3.7, 10.0)
        move.append((tracers('evaporation cue', [(-1.65, -.10, 1.4), (-1.60, -.12, 1.95),
                                                 (-1.92, -.12, 2.55), (-1.63, -.11, 3.08)],
                             f['steam'], 9, .054), .55, 1))
        arrow('empty jacket', (2.95, -.28, 1.72), (2.09, -.15, 1.72), f['cold'])
        target, direction, scale = (.08, 0, 2.12), (.7, -12, 3.4), 8.3
    elif shot == 2:
        for x in (-1.60, 1.60):
            block('warm wall', (x-.90, .09, 2.0), (.24, 1.20, 3.3), f['hot'], edge=.06)
            block('cool wall', (x+.90, .09, 2.0), (.24, 1.20, 3.3), f['cold'], edge=.06)
        for i in range(12):
            height = .66 + (i%4)*.76
            path = [(-2.27, -.43, height), (-1.60, -.58, height+.28), (-.93, -.41, height)]
            move.append((tracers('gas molecule', path, f['steam'], 1, .066), .30+i*.03, 1))
        move.append((tracers('residual gas', [(1.10,-.42,1.28), (1.55,-.52,1.7),
                                              (2.16,-.53,1.33)], f['steam'], 2), .37, .82))
        target, direction, scale = (0, 0, 2), (2, -12, 3.1), 7.4
    elif shot == 3:
        block('oven cavity rear', (-1.9, .9, 1.94), (2.55, .27, 2.52), f['dark'])
        block('oven cavity roof', (-1.9, .17, 3.12), (2.55, 1.8, .23), f['steel'])
        for x in (-3.09, -.70):
            block('oven side jamb', (x, .18, 1.99), (.24, 1.74, 2.29), f['steel'])
        block('oven rack', (-1.9, .03, 1.18), (2.53, 1.44, .11), f['steel'])
        path = [(-2.94+ .15*i, -.33, 2.74+.16*sin(i*pi/2)) for i in range(15)]
        pipe('radiant element', path, .066, f['hot'])
        bottle('silvered flask section', 1.88, f, section=True, old=True, silvered=True)
        for i in range(3):
            wave = [(-2.70+.66*i, -.56-.039*j, 2.65-.099*j+.06*sin(j*pi/2))
                    for j in range(15)]
            move.append((tracers('radiation cue', wave, f['hot'], 4, .075), .45, 1))
        arrow('incident radiation', (3.30, -.16, 2.45), (2.66, -.04, 2.15), f['hot'])
        arrow('reflected radiation', (2.65, -.07, 2.12), (3.31, -.30, 1.74), f['hot'])
        target, direction, scale = (.11, 0, 2.05), (2, -12, 3.5), 8.30
    else:
        root, plug, cup = bottle('vacuum flask', -.35, f, section=shot == 4)
        if shot == 5:
            mug('portable tea', 3.35, f)
        if shot == 4:
            cylinder('hot liquid below the shoulder', .26, .12, 3.26, f['hot'], root, sides=40)
            move.append((tracers('solid heat route', [(.34, -.015, 2.92), (.27, -.015, 3.18), (.052, -.015, 3.68),
                                                     (.053, -.017, 3.80), (.102, -.017, 3.80),
                                                     (.151, -.017, 3.60), (.47, -.017, 3.25)], f['hot'], 5, .034), .52, 1))
            move.append((tracers('open throat vapour', [(-.35, -.06, 3.30), (-.35, -.10, 3.84),
                                                       (-.53, -.09, 4.45)], f['steam'], 5, .055), .8, 1))

        def close(t):
            opening = ease(t, 1.6, 3.1) if shot == 4 else ease(t, 6.1, 7.4)
            travel = ease(t, 3.1, 4.9) if shot == 4 else ease(t, 7.4, 9.3)
            lid = ease(t, 9.7, 11.7) if shot == 4 else 1-ease(t, 9.9, 12.0)
            cup.rotation_euler.y = pi * travel
            center = Vector((2.27*travel, 0, 4.075 + 1.05*opening - 4.62*travel
                             + 2.30*sin(pi*travel)))
            pivot = cup.rotation_euler.to_matrix() @ Vector((0, 0, 4.075))
            cup.location = center - pivot
            plug.location.z = .89*lid
            plug.rotation_euler.z = .87*lid
        target = (.53, 0, 3.23 if shot == 4 else 2.73)
        direction, scale = (1.3, -12, 3.2), 7.55 if shot == 4 else 11.1

    def pose(t):
        aim = Vector(target)
        width = scale * (1.0 - .07*ease(t, 0, 13))
        if shot == 1:
            outside = ease(t, 1.1, 4.5) - ease(t, 8.7, 10.5)
            inside = ease(t, 13.3, 16.7)
            aim.x += -1.02*outside + 1.07*inside
            aim.z += -.47*outside + .35*inside
            width -= 1.25*outside + 1.79*inside
        elif shot == 2:
            detail = ease(t, 6.5, 9.4) - ease(t, 11.5, 14.1)
            aim.x -= 1.15*detail
            width -= 1.6*detail
        elif shot == 3:
            oven = ease(t, 3.3, 5.8) - ease(t, 9.3, 11.8)
            lining = ease(t, 12.2, 15.0)
            aim.x += -1.42*oven + 1.57*lining
            aim.z += .11*oven + .27*lining
            width -= 2.60*oven + 2.0*lining
        elif shot == 4:
            neck = ease(t, 2.1, 4.8) - ease(t, 8.2, 10.1)
            aim.x += -.62*neck
            aim.z += .66*neck
            width -= 1.62*neck
        elif shot == 5:
            table = ease(t, 9.4, 12.1)
            aim.x += .83*table
            aim.z -= .45*table
            width -= .95*table
        camera(cam, aim, direction, width)
        close(t)
        for update, speed, gain in move:
            visibility = gain
            if shot == 4 and speed == .8:
                visibility *= ease(t, 10.3, 11.7)
            update(t*speed, visibility)

    return scene, pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot)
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
