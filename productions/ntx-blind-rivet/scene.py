"""NTX appearance and qualitative blind-rivet setting, on one source clock."""

import argparse
import json
import os
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

BLENDER = Path(__file__).resolve().parents[2] / 'blender'
sys.path.insert(0, str(BLENDER))
from cinematic import area, finish, render_bevel, studio_world
from episode_quality import configure

geo = runpy.run_path(str(Path(__file__).parents[1] / 'quarter-turn-faucet/scene.py'))
block, cylinder, ease, group, pipe, ring, surface = (
    geo[name] for name in ('block', 'cylinder', 'ease', 'group', 'pipe', 'ring', 'surface')
)
FPS = 30
CAMERA_CUT = 11
SECTION = {'start': 0, 'end': pi, 'sides': 40}


def profile(name, points, half_width, material, parent=None):
    vertices = [(x, y, z) for y in (-half_width, half_width) for x, z in points]
    n = len(points)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces += [(i, i + n, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return surface(name, vertices, faces, material, parent)


def tool(palette, cut):
    housing, handle, grip, steel = (palette[key] for key in ('paint', 'handle', 'grip', 'steel'))
    root = group('NTX installed axis', (0, 0, .55))
    section = SECTION if cut else {}
    plate_y = .49 if cut else 0
    side = profile('Cast aluminium side frame', [
        (-.52, .27), (-.32, 2.03), (.06, 2.25), (2.05, 1.6),
        (4.02, 1.17), (4.35, .92), (4.26, .53), (.45, .42),
    ], .12 if cut else .47, housing, root)
    side.location.y = plate_y
    render_bevel(side, .095)
    barrel = ring('Tapered cast head', ((.29, .08), (.45, .08), (.56, .42), (.59, 2.21),
                                      (.40, 2.21), (.38, .46)), housing, root, **section)
    render_bevel(barrel, .026)
    ring('Hex nosepiece', ((.13, 0), (.28, 0), (.34, .16), (.29, .31), (.13, .31)),
         steel, root, sides=6)
    fixed = profile('Fixed grip', [(3.85, .45), (4.26, .38), (4.56, .19), (4.78, .42),
                                   (5.23, .36), (5.6, .48), (6.04, .40), (7.35, .58),
                                   (7.64, .78), (7.58, 1.14), (4.08, 1.03)],
                    .35, grip, root)
    render_bevel(fixed, .11)
    pin = group('Handle pivot', (2.13, 0, 1.52), root)
    arm = profile('Forged upper handle', [(-.25, -.13), (.02, .40), (.82, .48),
                                          (2.12, .39), (2.99, .52), (3.15, .14),
                                          (2.07, -.02), (.51, .05)], .26, handle, pin)
    moving = profile('Moving grip', [(2.50, .07), (2.59, .48), (2.85, .68), (3.25, .52),
                                     (4.02, .47), (5.49, .63), (5.64, .48), (5.60, .18),
                                     (5.23, .10), (4.03, .09), (3.03, .10)], .37, grip, pin)
    render_bevel(arm, .075)
    render_bevel(moving, .105)
    for position in ((1.11, 0, 1.45), (2.13, 0, 1.52)):
        axis = cylinder('Steel cross pin', .115, 1.22, 0, steel, root, sides=24, edge=0)
        axis.location = position
        axis.rotation_euler.x = pi / 2
    cartridge = group('Jaw carrier', (0, 0, .40), root)
    ring('Jaw housing', ((.25, 0), (.37, 0), (.39, .89), (.34, 1.08), (.25, 1.08)),
         steel, cartridge, **(SECTION if cut else {}))
    jaws = []
    for side in (-1, 1):
        points = [(.12 * side, .22), (.24 * side, .22), (.25 * side, .78),
                  (.16 * side, .83), (.12 * side, .58)]
        jaw = profile(f'Jaw {side:+}', points if side > 0 else points[::-1], .12, palette['jaw'], cartridge)
        jaws.append(jaw)
        for tooth in range(6):
            block('Grip serration', (.117 * side, -.02, .29 + .054 * tooth),
                  (.035, .20, .018), palette['jaw'], jaw, edge=0)
    spring = pipe('Jaw preload spring',
                  [(.20 * cos(tau * n / 12), .20 * sin(tau * n / 12), 1.08 + .58 * n / 80)
                   for n in range(81)], .026, steel, cartridge)
    cylinder('Cartridge cap', .30, .13, 1.72, steel, cartridge, sides=24, edge=0)
    rocker = profile('Intermediate lever', [(.31, .08), (.78, .11), (1.84, .32), (2.34, .35),
                                            (2.45, .12), (1.59, -.16), (.46, -.18)],
                     .15, handle, root)
    rocker.location.z = 1.12
    return root, pin, cartridge, jaws, spring, rocker


def workpiece(palette, cut, *, position=0, third_sheet=False, width=2.88):
    section = SECTION if cut else {}
    root = group('Blind rivet axis', (position, 0, 0))
    sheets = [('Near sheet', .34, palette['sheet']), ('Blind-side sheet', .10, palette['lower'])]
    if third_sheet:
        sheets.append(('Additional sheet', -.10, palette['sheet']))
    for label, z, material in sheets:
        plate = ring(label, ((.20, z - .10), (1, z - .10), (1, z + .10), (.20, z + .10)),
                     material, root, **section)
        for vertex in plate.data.vertices:
            if vertex.co.xy.length > .9:
                x, y = vertex.co.x, vertex.co.y
                denominator = max(abs(x), abs(y))
                vertex.co.x, vertex.co.y = width * x / denominator, 1.2 * y / denominator
        for face in plate.data.polygons:
            face.use_smooth = False
        render_bevel(plate, .017, segments=2)
    blank = ((.124, -.41), (.174, -.41), (.179, .39), (.31, .44), (.31, .55), (.124, .55))
    upset = ((.124, -.18), (.24, -.18), (.30, -.045), (.31, .44), (.31, .55), (.124, .55))
    # Add a corresponding ring between the flange and the upset to keep the
    # shaft inside the drilled hole throughout the illustrated deformation.
    blank = blank[:2] + ((.174, -.13),) + blank[2:]
    upset = upset[:2] + ((.27, -.09), (.178, 0)) + upset[3:]
    body = ring('Aluminium rivet sleeve', blank, palette['aluminium'], root, **section)
    shape = ring('Upset target', upset, None, root, **section)
    body.shape_key_add(name='Loaded')
    deformed = body.shape_key_add(name='Blind head formed')
    for point, target in zip(deformed.data, shape.data.vertices, strict=True):
        point.co = target.co
    bpy.data.objects.remove(shape, do_unlink=True)
    tip = cylinder('Mandrel head retained', .18, .13, 0, palette['zinc'], root, sides=48, edge=0)
    cylinder('Mandrel neck', .083, .18, .071, palette['zinc'], tip, sides=28, edge=0)
    stem = ring('Pull stem with break neck', ((.001, -.32), (.078, -.32), (.104, -.24),
                                            (.108, 2.68), (.001, 2.68)),
                palette['zinc'], root, sides=40)
    return root, tip, stem, deformed


def camera(scene, name, position, target, lens):
    optics = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, optics)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    optics.lens = lens
    scene.camera = obj
    return obj


def build(shot):
    # The factory scene is initialized by Blender before the quality launcher.
    # Clear the default objects while keeping Blender's current runtime context.
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.fps = FPS
    scene.render.image_settings.file_format = 'JPEG'
    scene.eevee.shadow_ray_count = 2
    scene.view_settings.view_transform = 'AgX'
    studio_world(scene, (.30, .34, .40), .35)
    area(scene, 'Workshop softbox', (1, -7, 8), (1, 0, 1), 1550, (7.5, 4.0), (1, .94, .84))
    area(scene, 'Thin side reflection', (-5, 2, 4), (0, 0, 1), 1150, (2.1, 5.8), (.78, .88, 1))
    area(scene, 'Fill under the board', (1.5, -3.5, -.75), (.2, 0, .11), 185, (3.5, 1.8), (1, .97, .9))
    palette = {
        'paint': finish('NTX blue coating', 'coated_metal', color=(.026, .104, .32)),
        'handle': finish('Blue forged handle', 'coated_metal', color=(.023, .085, .25)),
        'grip': finish('Non-slip grip, illustrative', 'hard_rubber', illustrative=True),
        'steel': finish('Nosepiece and fasteners, illustrative', 'polished_steel', illustrative=True),
        'jaw': finish('Jaw material, illustrative', 'steel', roughness=.40, illustrative=True),
        'aluminium': finish('Rivet sleeve', 'aluminium', roughness=.43),
        'zinc': finish('Zinc plated mandrel', 'zinc'),
        'sheet': finish('Near sheet, illustrative', 'aluminium', color=(.32, .38, .43), illustrative=True),
        'lower': finish('Blind-side sheet, illustrative', 'aluminium', color=(.22, .27, .32), illustrative=True),
    }
    floor = finish('Workshop surface', 'coated_metal', color=(.044, .050, .058), roughness=.58)
    block('Workshop sweep', (0, 0, -1.53), (60, 55, .10), floor, edge=0)
    cut = shot != 0
    tool_root, pin, carrier, jaws, spring, rocker = tool(palette, cut)
    _, tip, stem, deformation = workpiece(palette, cut, position=-1.75 if shot == 4 else 0,
                                          width=1.46 if shot == 4 else 2.88)
    if shot == 4:
        workpiece(palette, cut, position=1.75, third_sheet=True, width=1.46)
    if shot == 0:
        wide = camera(scene, 'Installed tool', (8.7, -17, 6.3), (3.38, 0, 1.21), 54)
    elif shot == 1:
        wide = camera(scene, 'Nose assembly', (4.1, -10.5, 5), (1.6, 0, 1.54), 61)
    elif shot == 2:
        wide = camera(scene, 'Handle and pull', (5.2, -12, 4.4), (2.9, 0, 1.11), 54)
        macro = camera(scene, 'Blind-side macro', (1.25, -5.4, .94), (.13, 0, .58), 53)
    elif shot == 3:
        wide = camera(scene, 'Underside after setting', (2.12, -5.4, -1.17), (.34, 0, .28), 56)
    else:
        wide = camera(scene, 'Sleeve projection', (.15, -8.7, 1.6), (0, 0, .30), 42)

    def pose(time):
        scene.camera = macro if shot == 2 and time >= CAMERA_CUT else wide
        pull = ease(time, 7.9, 14.4) if shot == 2 else float(shot == 3)
        broken = shot == 3 or (shot == 2 and time >= 15.7)
        travel = .23 * pull
        squeeze = ease(time, 5.4, 13.5) if shot == 2 else float(shot >= 3)
        release = ease(time, 17.1, 19.7) if shot == 2 else float(shot >= 3)
        pin.rotation_euler.y = -.18 + .22 * (squeeze - release)
        rocker.rotation_euler.y = .1 * (squeeze - release)
        carrier.location.z = .4 + travel * (1 - release)
        grip = ease(time, 5.4, 7.9) * (1 - release) if shot == 2 else 0
        for jaw, sign in zip(jaws, (-1, 1), strict=True):
            jaw.location.x = .045 * sign * (1 - grip)
        spring.scale.z = 1 - .12 * grip
        tip.location.z = -.475 + travel
        stem.location.z = travel + (.75 * ease(time, 15.65, 17.2) if broken else 0)
        stem.hide_render = shot == 3
        deformation.value = pull
        lift = (1 - ease(time, 2.4, 6.0)) * 1.14 if shot == 0 else 0
        if shot == 1:
            carrier.location.z += 1.6 * ease(time, .5, 3.75) * (1 - ease(time, 6.15, 9.0))
        tool_root.location.z = .55 + lift + (2.9 * ease(time, 17.5, 20.4) if shot == 2 else 3.6 * (shot >= 3))
        if shot == 3:
            progress = ease(time, .15, 3.25)
            wide.location.z = .65 - 1.82 * progress
            wide.rotation_euler = (Vector((.34, 0, .28)) - wide.location).to_track_quat('-Z', 'Y').to_euler()
        if shot == 4:
            for component in tool_root.children_recursive:
                component.hide_render = True

    def measure(graph):
        return {
            'blind_head_position': tip.evaluated_get(graph).matrix_world.translation.z,
            'stem_position': stem.evaluated_get(graph).matrix_world.translation.z,
            'carrier_position': carrier.evaluated_get(graph).matrix_world.translation.z,
            'upset': deformation.value,
        }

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
    if 'check_mechanics' in globals() and check_mechanics(
            scene, pose, count, measure, model=lambda graph: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    configure(scene)
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True)
    motion = {0: ((2.4, 6.0),), 1: ((.5, 3.75), (6.15, 9.0)),
              2: ((5.4, 20.4),), 3: ((.15, 3.25),), 4: ()}
    previous = None
    previous_path = None
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f'{frame:05}.jpg'
        time = frame / FPS
        active = motion[args.shot]
        if not any(start < time < end for start, end in active):
            time = max((end for _, end in active if end <= time), default=0)
        if not path.exists():
            if time == previous:
                os.link(previous_path, path)
            else:
                scene.frame_set(frame)
                pose(time)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        previous, previous_path = time, path


if __name__ == '__main__':
    main()
