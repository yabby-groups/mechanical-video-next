"""Original Blender reconstruction and controlled comparison of a screw scissor jack."""
import argparse
import json
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import area, render_settings, studio_world, surface

LENGTH = 2.05
LEAD = .15
GROUND_PIN = .28
LOW = 1.02
HIGH = 2.40
AXIS = Vector((0, 0, 1))
LOOK_AT = {
    'use': ((-.90, 0, 1.48), (1.55, -9, 3.0), 8.6),
    'drive': ((.35, 0, 1.19), (.58, -9, 1.7), 5.86),
    'compare': ((0, 0, 1.52), (0, -9, 1.52), 11.4),
    'work': ((0, 0, 1.59), (0, -9, 1.59), 11.4),
    'stow': ((-.10, 0, .91), (.97, -9, 2.0), 7.9),
    'support': ((-.02, 0, 1.41), (1.6, -9, 3.1), 7.4),
}


def half_span(height):
    return sqrt(LENGTH ** 2 - (height / 2) ** 2)


def project_height(span):
    return 2 * sqrt(LENGTH ** 2 - span ** 2)


def smooth(time, start, stop):
    t = min(1., max(0., (time - start) / (stop - start)))
    return t * t * (3 - 2 * t)


def apply_finish(obj, name, mat, bevel=0):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new('Rounded formed edge', 'BEVEL')
        mod.width, mod.segments = bevel, 2
        obj.modifiers.new('Weighted face normals', 'WEIGHTED_NORMAL')
    return obj


def box(name, loc, dim, mat, bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.dimensions = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return apply_finish(obj, name, mat, bevel)


def cylinder(name, radius, depth, mat, axis=(0, 0, 1), bevel=.014, steps=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=steps, radius=radius, depth=depth)
    obj = bpy.context.object
    obj.rotation_euler = AXIS.rotation_difference(Vector(axis)).to_euler()
    return apply_finish(obj, name, mat, bevel)


def rod(name, begin, end, radius, mat):
    obj = cylinder(name, radius, (Vector(end) - Vector(begin)).length, mat)
    place_rod(obj, begin, end)
    return obj


def place_rod(obj, begin, end):
    start, finish = Vector(begin), Vector(end)
    obj.location = (start + finish) / 2
    obj.rotation_euler = AXIS.rotation_difference((finish - start).normalized()).to_euler()


def mesh(name, vertices, faces, mat, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return apply_finish(obj, name, mat, bevel)


def tube_curve(name, points, radius, mat):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth, curve.bevel_resolution = radius, 2
    path = curve.splines.new('POLY')
    path.points.add(len(points) - 1)
    for point, position in zip(path.points, points):
        point.co = (*position, 1.)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    curve.materials.append(mat)
    return obj


def guide_finish(name, color):
    material = surface(name, color, 0, .54)
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Emission Color'].default_value = (*color, 1.)
    shader.inputs['Emission Strength'].default_value = .85
    return material


def finish_set():
    return {
        'paint': surface('Red powder coated steel', (.61, .035, .025), .34, .31),
        'bright': surface('Lit red powder coat', (.76, .065, .035), .29, .28),
        'steel': surface('Zinc plated screw and rivets', (.45, .54, .60), .79, .25),
        'dark': surface('Dark steel fixture', (.060, .079, .10), .56, .31),
        'nut': surface('Bronze highlighted threaded trunnion', (.73, .36, .075), .61, .30),
        'rubber': surface('Tire rubber', (.018, .024, .030), .05, .53),
        'car': surface('Metallic blue body paint', (.045, .23, .40), .56, .31),
        'floor': surface('Workshop floor', (.072, .100, .135), .12, .62),
        'cyan': guide_finish('Blue displacement guides', (.004, .30, .98)),
        'amber': guide_finish('Amber height guides', (1., .38, .008)),
    }


def arm(prefix, name, y, material):
    # Local Z runs through both pivot centers. The two end positions are stable.
    shape = [(-.115, -.13), (.115, -.13), (.158, .22), (.158, LENGTH - .22),
             (.115, LENGTH + .13), (-.115, LENGTH + .13),
             (-.158, LENGTH - .22), (-.158, .22)]
    verts = [(x, offset, z) for offset in (-.071, .071) for x, z in shape]
    faces = [tuple(range(8)), tuple(range(15, 7, -1))]
    faces.extend((i, 8 + i, 8 + (i + 1) % 8, (i + 1) % 8) for i in range(8))
    obj = mesh(f'{prefix} {name}', verts, faces, material, .024)
    obj.location.y = y
    return obj


def jack(prefix, x, mat, *, handle=False, highlight=False):
    box(prefix + ' base shoe', (x, 0, .068), (1.41, 1.02, .135), mat['paint'])
    for y in (-.32, .32):
        box(prefix + ' pedestal', (x, y, .17), (.51, .13, .25), mat['paint'])
    saddle = box(prefix + ' load saddle', (x, 0, 0), (.87, .83, .16), mat['paint'])
    ears = [box(prefix + ' saddle channel lip', (x, y, 0), (.84, .098, .092), mat['dark'])
            for y in (-.35, .35)]
    names = ('Base to left', 'Left to saddle', 'Base to right', 'Right to saddle')
    lanes = (.345, .179, .179, .345)
    arms = [
        (index, side * abs(lane), arm(prefix, name + (' front' if side == 1 else ' rear'),
                                     side * abs(lane), mat['bright' if index % 2 else 'paint']))
        for side in (1, -1) for index, (lane, name) in enumerate(zip(lanes, names))
    ]
    pivots = {
        name: cylinder(prefix + ' ' + name, radius, depth,
                       mat['nut' if highlight and name == 'left' else 'steel'], (0, 1, 0))
        for name, radius, depth in (('bottom', .109, .88), ('top', .11, .88),
                                    ('left', .143, .88), ('right', .143, .88))
    }
    screw = bpy.data.objects.new(prefix + ' lead screw assembly', None)
    bpy.context.collection.objects.link(screw)
    shaft = cylinder(prefix + ' lead screw core', .061, 4.24, mat['steel'], (1, 0, 0))
    shaft.parent = screw
    shaft.location.x = -1.92
    thread = []
    for index in range(28 * 24 + 1):
        angle = tau * index / 24
        thread.append((-4.03 + LEAD * index / 24, .075 * cos(angle), .075 * sin(angle)))
    helix = tube_curve(prefix + ' screw thread', thread, .016, mat['steel'])
    helix.parent = screw
    collar = cylinder(prefix + ' thrust collar', .108, .096, mat['nut'] if highlight else mat['dark'],
                      (1, 0, 0))
    collar.parent = screw
    collar.location.x = .186
    eye = tube_curve(prefix + ' drive eye',
                     [(.30 + .124 * cos(i * tau / 40), 0, .124 * sin(i * tau / 40))
                      for i in range(41)], .039, mat['steel'])
    eye.parent = screw
    if handle:
        for name, first, last, radius, material in (
            ('crank shaft', (.30, 0, 0), (.75, 0, 0), .040, mat['steel']),
            ('crank offset', (.75, 0, 0), (.75, 0, .33), .044, mat['steel']),
            ('turning grip', (.75, 0, .33), (1.28, 0, .33), .068, mat['rubber']),
        ):
            obj = rod(prefix + ' ' + name, first, last, radius, material)
            obj.parent = screw

    def pose(start_height, turns):
        span = half_span(start_height) - turns * LEAD / 2
        h = project_height(span)
        points = ((x, GROUND_PIN), (x - span, GROUND_PIN + h / 2),
                  (x + span, GROUND_PIN + h / 2), (x, GROUND_PIN + h))
        for index, y, obj in arms:
            first, second = ((0, 1), (1, 3), (0, 2), (2, 3))[index]
            ax, az = points[first]
            bx, bz = points[second]
            obj.location = (ax, y, az)
            obj.rotation_euler = AXIS.rotation_difference(Vector((bx - ax, 0, bz - az))).to_euler()
        for name, (px, pz) in zip(('bottom', 'left', 'right', 'top'), points):
            pivots[name].location = (px, 0, pz)
        screw.location = (points[2][0], 0, points[2][1])
        screw.rotation_euler.x = -tau * turns
        saddle.location.z = GROUND_PIN + h + .13
        for ear in ears:
            ear.location.z = GROUND_PIN + h + .236
        return h

    return pose


def wheel(center_x, y, height, mat):
    wheel_parts = []
    for name, radius, depth, material, center_y in (
        ('Tire', .98, .57, mat['rubber'], y),
        ('Alloy rim', .66, .066, mat['steel'], y - .30),
        ('Inset rim', .54, .074, mat['dark'], y - .33),
        ('Center hub', .16, .10, mat['steel'], y - .39),
    ):
        obj = cylinder(name, radius, depth, material, (0, 1, 0), .045, 64)
        wheel_parts.append((obj, (center_x, center_y, height)))
    for spoke in range(5):
        angle = tau * spoke / 5
        obj = box('Alloy spoke', (0, 0, 0), (.16, .061, .43), mat['steel'], .038)
        obj.rotation_euler.y = angle
        wheel_parts.append((obj, (center_x + .32 * sin(angle), y - .397,
                                  height + .32 * cos(angle))))
    return wheel_parts


def car_profile(mat, start_height):
    # Side silhouette of a generic car, cut away at the frame edges.
    top = GROUND_PIN + start_height + .282
    outline = [(-6, .1), (-4.42, .1)]
    for index in range(17):
        theta = pi * (1 - index / 16)
        outline.append((-3.27 + 1.15 * cos(theta), -.34 + 1.15 * sin(theta)))
    outline.extend([(-2.12, .1), (2.70, .1), (3.25, .36), (3.1, 1.16), (1.92, 1.44),
                    (.55, 2.36), (-2.32, 2.42), (-3.7, 1.40), (-6, 1.09)])
    count = len(outline)
    verts = [(x, y, z + top) for y in (.30, 1.36) for x, z in outline]
    faces = [tuple(range(count)), tuple(range(2 * count - 1, count - 1, -1))]
    faces.extend((i, i + count, (i + 1) % count + count, (i + 1) % count)
                 for i in range(count))
    obj = mesh('Vehicle body cutaway', verts, faces, mat['car'], .052)
    lift_seam = box('Illustrative lift seam', (0, 0, top + .08), (1.04, .49, .16), mat['dark'])
    rail = box('Lower sill', (.41, .36, top + .22), (3.7, .13, .12), mat['steel'])
    parts = [(obj, (0, 0, 0)), (lift_seam, tuple(lift_seam.location)),
             (rail, tuple(rail.location))]
    parts.extend(wheel(-3.27, .37, .98, mat))
    return parts


def guide(name, mat):
    obj = box(name, (0, 0, 0), (1, .047, .062), mat, 0)
    return obj


def show_guide(obj, start, end):
    dx, dz = end[0] - start[0], end[1] - start[1]
    obj.hide_render = abs(dx) + abs(dz) < .001
    obj.location = ((start[0] + end[0]) / 2, -.98, (start[1] + end[1]) / 2)
    obj.rotation_euler.y = -Vector((1, 0)).angle_signed(Vector((dx, dz))) if not obj.hide_render else 0
    obj.scale.x = max(.001, sqrt(dx * dx + dz * dz))


def build(spec):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 8)
    scene.render.fps = 30
    studio_world(scene, (.28, .38, .52), .40)
    area(scene, 'Broad warm key', (-3, -5, 7), (0, 0, 1), 1750, (8, 4), (1., .91, .80))
    area(scene, 'Workshop fill', (6, -4, 3), (0, 0, 1.6), 790, (6, 4), (.64, .80, 1.))
    area(scene, 'Specular strip', (0, 4, 6), (0, 0, 1), 1500, (7, 3), (.68, .84, 1.))
    mat = finish_set()
    box('Shop floor', (0, 0, -.23), (150, 100, .46), mat['floor'], 0)
    kind = spec['id']
    target, position, scale = LOOK_AT[kind]
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = position
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type, cam.data.ortho_scale = 'ORTHO', scale
    start, stop = spec['motion']
    paired = kind in ('compare', 'work')
    x_positions = (-2.76, 2.76) if paired else (-1.15,) if kind == 'support' else (0,)
    prior_objects = set(scene.objects)
    jacks = [jack('Left' if i == 0 else 'Right', x, mat,
                 handle=kind in ('use', 'drive'), highlight=kind == 'drive')
             for i, x in enumerate(x_positions)]
    slide = None
    if kind == 'stow':
        jack_parts = set(scene.objects) - prior_objects
        slide = bpy.data.objects.new('Jack placement', None)
        scene.collection.objects.link(slide)
        for obj in jack_parts:
            if obj.parent is None:
                obj.parent = slide
    start_heights = (LOW, HIGH) if paired else (LOW,)
    vehicle = car_profile(mat, LOW) if kind in ('use',) else []
    diagrams = []
    if paired:
        for i, x in enumerate(x_positions):
            prefix = 'Left' if i == 0 else 'Right'
            if kind == 'work':
                top = box(prefix + ' equal test weight', (x, 0, 0), (1.31, .83, .49), mat['dark'])
            else:
                top = None
            guides = [guide(prefix + ' screw spacing', mat['cyan'])]
            guides.extend(guide(prefix + ' spacing tick ' + side, mat['cyan'])
                          for side in ('left', 'right'))
            guides.append(guide(prefix + ' rise', mat['amber']))
            guides.extend(guide(prefix + ' rise baseline', mat['amber']) for _ in range(2))
            diagrams.append((top, guides))
    if kind == 'stow':
        box('Low car sill cutaway', (0, .70, 1.55), (6.5, .85, .27), mat['car'])
        tire = wheel(-2.55, .8, .98, mat)
        for obj, location in tire:
            obj.location = location
    if kind == 'support':
        x = 2.1
        box('Stand base plate', (x, 0, .055), (1.31, 1.04, .11), mat['dark'])
        for dx in (-.59, .59):
            for y in (-.46, .46):
                rod('Trestle leg', (x+dx, y, .1), (x, .23*y, 1.35), .082, mat['dark'])
        box('Stand column', (x, 0, 1.19), (.28, .30, 1.11), mat['dark'])
        box('Stand saddle', (x, 0, 1.79), (.65, .50, .11), mat['amber'])
        for i in range(5):
            box('Stand ratchet profile', (x, -.16, 1.13+.105*i), (.26, .075, .05), mat['steel'])


    def pose(time):
        phase = smooth(time, start, stop) if start < stop else 0.
        if kind == 'use':
            # Establish daylight below the tire early and finish the lift on the answer.
            phase = .32 * smooth(time, start, 2.05) + .68 * smooth(time, 1.55, stop)
        turns = {'use': 2.2, 'drive': 1.65, 'compare': 1, 'work': 1,
                 'stow': -.55, 'support': 0}[kind] * phase
        for i, (animate, height0) in enumerate(zip(jacks, start_heights)):
            height = animate(height0, turns)
            for obj, original in vehicle:
                obj.location = (*original[:2], original[2] + height - LOW)
            if diagrams:
                weight, guides = diagrams[i]
                x = x_positions[i]
                if weight:
                    weight.location.z = GROUND_PIN + height + .527
                span = half_span(height)
                center_z = GROUND_PIN + height / 2 - .20
                show_guide(guides[0], (x-span, center_z), (x+span, center_z))
                for g, sign in zip(guides[1:3], (-1, 1)):
                    px = x + sign * span
                    show_guide(g, (px, center_z-.075), (px, center_z+.13))
                z0, z1 = GROUND_PIN + height0 + .13, GROUND_PIN + height + .13
                show_guide(guides[3], (x+.94, z0), (x+.94, z1))
                show_guide(guides[4], (x+.64, z0), (x+1.05, z0))
                show_guide(guides[5], (x+.64, z1), (x+1.05, z1))
                for g in guides[3:]:
                    g.hide_render |= time < start
        if slide:
            slide.location.y = -.93 * (1. - phase) + .38 * phase

    return scene, pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    spec = json.loads((HERE / 'visual-clock.json').read_text())[str(args.shot)]
    scene, pose = build(spec)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(
            scene, pose, count, lambda _: {}, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 8
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True, parents=True)
    rendered = {}
    moving_start, moving_stop = (round(t * 30) for t in spec['motion'])
    for frame in range(0, count, 4 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        ref = min(max(frame, moving_start - 1), moving_stop + 1)
        if not path.exists():
            if ref in rendered:
                path.hardlink_to(rendered[ref])
            else:
                pose(ref / 30)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        rendered[ref] = path


if __name__ == '__main__':
    main()
