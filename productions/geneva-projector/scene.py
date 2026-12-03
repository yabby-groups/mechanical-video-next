"""Original sectional visualisation of a projector intermittent movement."""
import argparse
import json
from math import asin, cos, pi, sin, sqrt, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'blender')]
from cinematic import area, finish, studio_world
from motion import CENTER, LOCK_RADIUS, PIN_ORBIT, PIN_RADIUS, PITCH, SPROCKET_RADIUS, input_angle, state
from product_visuals import observe

geo = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet' / 'scene.py'))
block, cylinder, group, ring, surface, ease = (
    geo[name] for name in ('block', 'cylinder', 'group', 'ring', 'surface', 'ease')
)


def slab(name, outline, bottom, top, material, parent):
    count = len(outline)
    vertices = [(x, y, z) for z in (bottom, top) for x, y in outline]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    faces.extend((i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count))
    part = surface(name, vertices, faces, material, parent)
    edge = part.modifiers.new('Machined edges', 'BEVEL')
    edge.width, edge.segments = .025, 3
    normals = part.modifiers.new('Flat faces', 'WEIGHTED_NORMAL')
    normals.keep_sharp = True
    return part


def polar(radius, angle):
    return radius * cos(angle), radius * sin(angle)


def wheel_outline():
    # Each concave face uses the drive axis as its centre during the locked phase.
    outer, half, inner = 2.46, PIN_RADIUS + .015, .73
    edge_angle = asin(half / outer)
    slot_rim = sqrt(outer ** 2 - half ** 2)
    contour = []
    for quadrant in range(4):
        baseline = quadrant * pi / 2
        contour.extend([
            polar((inner ** 2 + half ** 2) ** .5, baseline - asin(half / sqrt(inner ** 2 + half ** 2))),
            polar((inner ** 2 + half ** 2) ** .5, baseline + asin(half / sqrt(inner ** 2 + half ** 2))),
            polar(outer, baseline + edge_angle),
        ])
        for step in range(1, 53):
            local = edge_angle + (pi / 2 - 2 * edge_angle) * step / 53
            delta = local - pi / 4
            width = LOCK_RADIUS + .025
            limit = outer
            if abs(CENTER * sin(delta)) < width:
                limit = min(outer, CENTER * cos(delta) - sqrt(width ** 2 - (CENTER * sin(delta)) ** 2))
            contour.append(polar(limit, baseline + local))
        contour.append(polar(sqrt(slot_rim ** 2 + half ** 2), baseline + pi / 2 - edge_angle))
    return contour


def cam_outline():
    # Circular holding surface with a relieved sector on the phasing-pin side.
    cut = 1.51
    return [(0, 0)] + [polar(LOCK_RADIUS, cut + (tau - 2 * cut) * n / 106) for n in range(107)]


def sprocket(output, materials):
    metal, ink = materials['steel'], materials['ink']
    cylinder('Intermittent shaft', .255, 2.75, 1.50, metal, output, edge=.023)
    cylinder('Film sprocket hub', SPROCKET_RADIUS - .06, .78, 2.84, metal, output, edge=.018)
    for level in (2.435, 3.245):
        cylinder('Perforation shoulder', SPROCKET_RADIUS - .035, .065, level, metal, output, edge=.01)
        for tooth in range(16):
            angle = tooth * tau / 16
            x, y = polar(SPROCKET_RADIUS - .014, angle)
            lug = block('Perforation tooth', (x, y, level), (.17, .115, .078),
                        metal, output, edge=.018)
            lug.rotation_euler.z = angle
    cylinder('Sprocket hub inset', .43, .065, 3.26, ink, output)
    block('Output index', (.42, 0, 3.31), (.29, .09, .034), materials['ivory'], output, edge=.012)


def film_strip(scene_root, materials):
    belt = group('Film frame datum', parent=scene_root)
    belt['pitch'] = PITCH

    for frame in range(-7, 8):
        y = frame * 4 * PITCH
        block('Film image', (0, y, 0), (.598, 1.07, .021),
              materials['pictures'][frame % 4], belt, edge=0)
        glyph = block('Image frame subject', (0, y + .042, .015), (.23, .21, .015),
                      materials['ivory'], belt, edge=.026)
        glyph.rotation_euler.z = frame * .72

    # Continuous rails with spaced crossbars leave actual rectangular holes.
    for side in (-1, 1):
        for x, width in ((.335, .064), (.480, .068)):
            block('Film edge rail', (side * x, 0, -.007), (width, 17.68, .024),
                  materials['brown'], belt, edge=.007)
        for idx in range(-30, 31):
            block('Perforation bridge', (side * .405, idx * PITCH + PITCH / 2, -.006),
                  (.156, .132, .020), materials['brown'], belt, edge=.007)
    # Local strip coordinates (width, travel, thickness) become (axial, tangent, radial).
    belt.rotation_euler.y = -pi / 2
    belt.location = (CENTER + SPROCKET_RADIUS + .01, 0, 2.84)
    return belt


def build(shot):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.fps = 30
    studio_world(scene, (.17, .22, .26), .60)
    area(scene, 'Broad cool reflection', (-3, -5, 9), (1, 0, 1), 1950, (8, 6), (.75, .88, 1))
    area(scene, 'Warm edge reflection', (7, 2, 7), (2, 0, 1), 1650, (5, 4), (1, .69, .44))
    area(scene, 'Top soft box', (1, 5, 9), (1, 0, 1), 1650, (7, 5))
    materials = {
        'steel': finish('Brushed steel', 'steel', color=(.34, .39, .46), roughness=.28),
        'brass': finish('Bronze drive plate', 'steel', color=(.68, .31, .105), roughness=.29),
        'teal': finish('Blue steel slot wheel', 'steel', color=(.043, .31, .39), roughness=.26),
        'ink': finish('Black oxide', 'coated_metal', color=(.030, .050, .062), roughness=.55),
        'ivory': finish('Polished pin and indexes', 'coated_metal', color=(.91, .92, .79)),
        'amber': finish('Optical amber', 'coated_metal', color=(.89, .50, .11)),
        'brown': finish('Developed film edges', 'coated_metal', color=(.34, .12, .042)),
        'pictures': [finish('Film image ' + str(i), 'coated_metal', color=color)
                     for i, color in enumerate(((.31, .13, .085), (.37, .23, .09), (.11, .25, .28), (.24, .14, .24)))],
    }
    root = group('Intermittent projector cutaway')
    drive = group('Input shaft', parent=root)
    output = group('Geneva wheel', (CENTER, 0, 0), root)
    cylinder('Drive crank plate', 2.64, .15, .70, materials['brass'], drive, edge=.032)
    cam = slab('Holding cam and relief', cam_outline(), .80, 1.19, materials['brass'], drive)
    pin = cylinder('Drive roller pin', PIN_RADIUS, .48, 1.065, materials['ivory'], drive, edge=.015)
    pin.location.x = PIN_ORBIT
    block('Input contrast datum', (1.72, 0, .80), (.5, .07, .034), materials['ivory'], drive, edge=.012)
    wheel = slab('Four milled radial slots', wheel_outline(), .83, 1.18, materials['teal'], output)
    cylinder('Star wheel collar', .57, .10, 1.22, materials['steel'], output, edge=.018)
    block('Geneva angular datum', (.0, .48, 1.28), (.12, .19, .027), materials['ivory'], output, edge=.014)
    cylinder('Drive shaft collar', .37, .12, 1.24, materials['steel'], drive, edge=.018)

    stage = materials['ink']
    block('Textured table', (0, 0, -.30), (200, 200, .32), stage, edge=.04)
    block('Cast base of intermittent housing', (1.68, 0, .31), (10.1, 6.05, .39), stage, edge=.19)
    for point in ((-2.67,-2.55), (-2.67,2.55), (6.24,-2.55), (6.24,2.55)):
        bolt = cylinder('Housing fastener', .133, .09, .565, materials['steel'], root, sides=6, edge=.013)
        bolt.location.xy = point

    strip = None
    if shot in (0, 4, 5):
        sprocket(output, materials)
        strip = film_strip(root, materials)
        for side in (-1, 1):
            block('Gate guide rail', (CENTER + SPROCKET_RADIUS + .09, 1.9, 2.84 + side * .55),
                  (.16, 2.92, .105), materials['steel'], root, edge=.033)
        # Fixed visual reference marks the active frame above the pull-down point.
        for side in (-1, 1):
            block('Stationary frame reference', (CENTER + SPROCKET_RADIUS + .13, 1.82, 2.84 + side*.58),
                  (.1, .25, .055), materials['amber'], root, edge=.015)
        barrel = group('Projection lens barrel', (5.30, 1.93, 2.84), root)
        barrel.rotation_euler.y = pi / 2
        ring('Lens body', ((.53,0),(.69,0),(.72,.13),(.62,.22),(.62,.88),(.72,1.04),
                           (.70,1.12),(.52,1.12),(.50,.80),(.50,.15)),
             materials['ink'], barrel, sides=48)
        cylinder('Lens front glass', .54, .055, 1.06, materials['teal'], barrel, edge=.045)
        for index in range(12):
            ring('Lens focus grip', ((.62,.27+index*.051),(.65,.27+index*.051),
                                    (.65,.29+index*.051),(.62,.29+index*.051)),
                 materials['steel'], barrel, sides=42)
    camera = bpy.data.objects.new('Observation lens', bpy.data.cameras.new('Observation lens'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    if shot == 1:
        layout = ((cam, .86), (wheel, .35))

    def pose(seconds):
        angle = input_angle(shot, seconds)
        _, index = state(angle)
        drive.rotation_euler.z = angle
        output.rotation_euler.z = index
        if strip:
            # The shaft moves four perforations for every ninety degrees.
            strip.location.y = index * SPROCKET_RADIUS
        if shot == 1:
            split = ease(seconds, 1.05, 4.) * (1 - ease(seconds, 8.25, 10.75))
            drive.location.x = -1.22 * split
            for part, height in layout:
                part.location.z = height * split
            observe(camera, (1.64 - .56*split, -.14, 1.05 + split*.26), (1.0, -2.5, 3.4),
                    13.2 + 1.35*split, 48, screen=(.51, .57))
        elif shot == 2:
            zoom = ease(seconds, 0, 4.1)
            observe(camera, (1.62 + .15*zoom, -.18, .98), (.05, -.28, 3.),
                    12.5 - 2.85*zoom, 53, screen=(.51, .56))
        elif shot == 3:
            observe(camera, (1.64, .0, 1.), (-.23, -.74, 3.4), 9.4, 49, screen=(.51, .56))
        elif shot == 4:
            zoom = ease(seconds, 0, 4.4)
            observe(camera, (2.1+1.49*zoom, .7, 1.4+.85*zoom), (2.20, -1.80, 3.75),
                    14.6 - 3.85*zoom, 44, screen=(.52, .54))
        else:
            sweep = ease(seconds, 0, 7.0)
            distance = 13.9 if shot == 0 else 14.6 + .65 * sweep
            observe(camera, (1.90,.45, 1.48), (2.4 + .32*sweep, -1.98, 4.42),
                    distance, 43, screen=(.51, .55))

    def measure(graph):
        return {'drive_angle': drive.evaluated_get(graph).rotation_euler.z,
                'wheel_angle': output.evaluated_get(graph).rotation_euler.z}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    arguments = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    count = json.loads(arguments.timing.read_text())[arguments.shot]
    scene, pose, measure = build(arguments.shot)
    pose(0)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if arguments.preview else 100
    folder = arguments.directory / f'shot-{arguments.shot}'
    folder.mkdir(exist_ok=True)
    for frame in range(0, count, 5 if arguments.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        if path.exists():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
