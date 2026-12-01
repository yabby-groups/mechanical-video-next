"""Product installation, linkage observation and a moving fixed-axis comparison."""

import argparse
import cmath
import json
from math import pi
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'blender')]
from cinematic import area, finish, render_bevel, studio_world
from kinematics import DOOR_EDGE, FIXED_AXIS, FIXED_INNER, FIXED_OUTER, positions
from product_visuals import loft, observe

geo = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, ease, group, ring = (
    geo[name] for name in ('block', 'cylinder', 'ease', 'group', 'ring')
)
PHOTO = 'Blum 71B453U installation photo, approximate exterior shape'


def point(p, height):
    return p.real, p.imag, height


def board(name, center, dimensions, material, *, parent=None, bevel=.045):
    part = block(name, center, dimensions, material, parent, edge=0)
    render_bevel(part, bevel)
    return part


def screw(name, x, y, z, metal, dark, parent):
    cylinder(name, .115, .052, z, metal, parent, sides=32, edge=.012).location.xy = (x, y)
    for angle in (0, pi / 2):
        cut = block(name + ' drive impression', (x, y, z + .030),
                    (.136, .033, .005), dark, parent, edge=0)
        cut.rotation_euler.z = angle


def installation(palette, *, partial, educational, offset=0):
    wood, edge, metal, dark = (palette[key] for key in ('wood', 'edge', 'steel', 'dark'))
    root = group('Installation datum', (offset, 0, 0))
    door = group('Door carrier', parent=root)
    door_extent = 2.0 if partial else 8.0
    if partial:
        board('Door reference', (door_extent / 2 + .1, -.34, 2.10), (door_extent, .54, .96), wood,
              parent=door)
        board('Cabinet front reference', (-.29, 1.50, 2.10), (.58, 3, 1.20), edge, parent=root)
    else:
        board('Oak door', (door_extent / 2 + .1, -.34, 3.0), (door_extent, .54, 6), wood, parent=door)
        for x in (-.29, 7.79):
            board('Cabinet gable', (x, 1.85, 3.02), (.58, 3.66, 6.02), edge, parent=root)
        for z in (.22, 5.78):
            board('Cabinet shelf', (3.73, 1.88, z), (7.50, 3.60, .42), edge, parent=root)
        board('Cabinet back', (3.73, 3.63, 3), (7.50, .22, 5.32), edge, parent=root)
        rail = cylinder('Door handle', .075, 1.57, 3.02, metal, door, sides=32, edge=.025)
        rail.location.xy = (7.22, -.93)
        for z in (2.44, 3.6):
            board('Handle stand-off', (7.22, -.77, z), (.12, .32, .12), metal, parent=door, bevel=.027)

    rows = []
    for height in ((2.1,) if partial else (1.18, 4.88)):
        board('Cabinet mounting plate', (.12, 1.68, height), (.28, 1.17, .74),
                      metal, parent=root, bevel=.045)
        loft('Stamped cabinet arm', [
            (.10, 1.67, height, .50, .34, .34), (.15, 1.68, height, .51, .36, .35),
            (.40, 1.64, height, .44, .31, .31), (.51, 1.61, height, .31, .26, .26),
            (.56, 1.59, height, .12, .13, .13),
        ], metal, parent=root, source=PHOTO)

        cup = group('Door cup flange', (1.40, -.030, height), door)
        bowl = ring('Drawn cup rim', ((.44, -.18), (.57, -.18), (.65, -.04), (.66, .035),
                                      (.54, .045), (.44, -.03)), metal, cup, sides=64)
        bowl.rotation_euler.x = pi / 2
        for x in (-.77, .77):
            board('Cup mounting ear', (x, -.016, 0), (.38, .12, .44), metal, parent=cup)
            pin = cylinder('Cup fastener', .123, .043, 0, dark, cup, sides=24, edge=.012)
            pin.location = x, .057, 0
            pin.rotation_euler.x = pi / 2
        board('Door-side joint carrier', (1.69, -.018, height), (.69, .30, .42),
                          metal, parent=door)
        link_rows = []
        for n, material in enumerate((palette['warm'] if educational else metal,
                                      palette['cool'] if educational else metal)):
            length = abs(positions(0)[n+1] - (FIXED_INNER, FIXED_OUTER)[n])
            width = .12 if n == 0 else .15
            z = height + (.20 if n == 0 else -.17)
            link = group(f'Link {n+1}', parent=root)
            loft(f'Formed link {n+1}', [
                (-.13, 0, 0, .07, .05, .05), (-.09, 0, 0, width, .083, .083),
                (.18, 0, 0, width, .080, .082), (length*.56, 0, .025, width*.81, .073, .076),
                (length-.16, 0, 0, width, .080, .080),
                (length+.07, 0, 0, width, .077, .077), (length+.13, 0, 0, .07, .05, .05),
            ], material, parent=link, source='Four-bar teaching reconstruction, rounded link ends')
            for x in (0, length):
                screw('Joint pin', x, 0, .084, metal, dark, link)
            # Empties mark the actual common pin axes for the verifier.
            mobile = group(f'Link {n+1} moving axis', (length, 0, 0), link)
            marker = group(f'Door joint {n+1}', point(positions(0)[n+1], z), door)
            link_rows.append((link, mobile, marker, z))
        rows.append(link_rows)
    return door, rows


def place(mechanism, degrees):
    door, rows = mechanism
    rotation, inner, outer, origin = positions(degrees)
    door.location = point(origin, 0)
    door.rotation_euler.z = cmath.phase(rotation)
    for row in rows:
        for fixed, moving, (link, _, _, height) in zip(
                (FIXED_INNER, FIXED_OUTER), (inner, outer), row, strict=True):
            link.location = point(fixed, height)
            link.rotation_euler.z = cmath.phase(moving - fixed)
    return origin + DOOR_EDGE * rotation


def build(shot):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.shadow_ray_count = 2
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.fps = 30
    studio_world(scene, (.20, .19, .15), .42)
    area(scene, 'Tall window', (5, -6, 10), (2, 0, 2), 1750, (7, 10), (1, .91, .78))
    area(scene, 'Cool side bounce', (1, 6, 7), (1, .6, 2.5), 1140, (3, 5), (.78, .89, 1))
    area(scene, 'Pin rim strip', (-1.6, -2, 5.4), (.8, .6, 2.7), 410, (1.0, 3.8))
    palette = {
        'wood': finish('Honey oak bent grain', 'wood', color=(.43, .24, .10),
                       grain_mm=(1.9, 4.0, 100), bump_mm=.13, mm_per_unit=25),
        'edge': finish('Warm grey painted cabinet', 'coated_metal', color=(.22, .225, .201), roughness=.57),
        'steel': finish('Nickel finish', 'steel', color=(.66, .65, .58), roughness=.30,
                        grain_mm=(.16, 3.0, .15), mm_per_unit=25),
        'dark': finish('Recess shadow', 'hard_rubber', color=(.025, .023, .021)),
        'warm': finish('Link contrast copper', 'coated_metal', color=(.42, .125, .044)),
        'cool': finish('Link contrast teal', 'coated_metal', color=(.028, .31, .34)),
    }
    floor = finish('Studio backing', 'coated_metal', color=(.12, .129, .105), roughness=.72)
    board('Seamless stage', (0, 0, -.27), (180, 180, .20), floor)
    cam = bpy.data.objects.new('Observation lens', bpy.data.cameras.new('Observation lens'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    comparison = shot == 3
    mechanism = installation(palette, partial=shot in (2, 3), educational=shot == 2,
                             offset=1.57 if comparison else 0)
    if comparison:
        left = group('Fixed axis demonstration', (-1.87, 0, 0))
        board('Fixed axis cabinet corner', (-.29, 1.5, 2.10), (.58, 3., 1.20),
              palette['edge'], parent=left)
        fixed_door = group('Fixed-axis door carrier', parent=left)
        board('Fixed axis door', (1.1, -.34, 2.10), (2., .54, .96), palette['wood'], parent=fixed_door)
        cylinder('Fixed axis datum', .11, .20, 2.78, palette['warm'], left,
                 sides=32, edge=.02).location.xy = (FIXED_AXIS.real, FIXED_AXIS.imag)
        fixed_positions = [
            FIXED_AXIS + (DOOR_EDGE - FIXED_AXIS) * cmath.exp(-1j * angle * pi / 180)
            for angle in range(0, 61, 6)
        ]
        for i, p in enumerate(fixed_positions[1:], 1):
            cylinder(f'Fixed corner trace {i}', .035, .016, 2.75, palette['warm'], left,
                     sides=16, edge=0).location.xy = (p.real, p.imag)
        right = group('Moving edge trace', (1.57, 0, 0))
        for i, angle in enumerate(range(6, 61, 6), 1):
            rotation, _, _, origin = positions(angle)
            p = origin + DOOR_EDGE * rotation
            cylinder(f'Linked corner trace {i}', .043, .016, 2.75, palette['cool'], right,
                     sides=16, edge=0).location.xy = (p.real, p.imag)

    def pose(t):
        if shot == 0:
            progress = ease(t, .42, 4.35)
            degrees = 78 * progress
            observe(cam, (2.1, .22, 3.10), (1.10, -1, .51), 19.2, 43, screen=(.46, .53))
        elif shot == 1:
            progress = ease(t, .30, 4.96)
            degrees = 78 + 27 * ease(t, 4.82, 6.88)
            direction = Vector((1.10, -1, .51)).lerp(Vector((.92, -.71, .075)), progress)
            anchor = (2.1 - .86 * progress, .22 + .56 * progress, 3.1 + 1.76 * progress)
            observe(cam, anchor, direction, 19.2 - 14.1 * progress, 43, screen=(.46 + .03 * progress, .53))
        elif shot == 2:
            degrees = 105 - 99 * ease(t, 1.05, 6.42)
            observe(cam, (1.08, .85, 2.1), (.15, -.26, 1), 7.15, 57, screen=(.50, .53))
        elif comparison:
            opening = ease(t, .62, 4.05)
            returning = ease(t, 4.7, 6.0)
            second_pass = ease(t, 6.4, 8.75)
            progress = opening * (1 - returning) + second_pass
            degrees = 60 * progress
            fixed_rotation = cmath.exp(-1j * (degrees * pi / 180))
            fixed_origin = FIXED_AXIS * (1 - fixed_rotation)
            fixed_door.location = point(fixed_origin, 0)
            fixed_door.rotation_euler.z = cmath.phase(fixed_rotation)
            for i in range(1, 11):
                for label in ('Fixed', 'Linked'):
                    bpy.data.objects[f'{label} corner trace {i}'].hide_render = degrees < i * 6 - .001
            observe(cam, (.63, .74, 2.2), (0, -.20, 1), 11.9, 52, screen=(.51, .54))
        else:
            degrees = 71 + 39 * ease(t, .95, 5.6)
            observe(cam, (1.93, .34, 3.2), (.91, -.76, .36), 13.1, 45, screen=(.53, .52))
        place(mechanism, degrees)

    def measure(graph):
        door = mechanism[0].evaluated_get(graph)
        return {'door_yaw': door.rotation_euler.z, 'door_slide': door.location.y}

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
        if not path.exists():
            pose(frame / 30)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
