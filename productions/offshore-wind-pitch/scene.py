"""Original educational reconstruction of the IEA 15 MW offshore reference turbine."""
import argparse
import json
from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import area, render_settings, studio_world, surface

AXIS = Vector((0, 0, 1))
SCALE = 0.10
HEIGHT = 150 * SCALE
RADIUS = 120 * SCALE
HUB = Vector((-1.35, 0, HEIGHT))
VIEWS = {
    'farm': ((-38, -48, 12), (7, 4, 14.0), 57),
    'root': ((-8, -8.5, 18.3), (-1.34, 0, 15.72), 6.2),
    'section': ((-.6, -4.8, 10), (0, 0, 0), 8.6),
    'feather': ((-14, -19, 20), (-1.2, 0, 16.7), 17.4),
    'yaw': ((-22, -24, 32), (0, 0, 14), 24),
    'regulate': ((-21, -26, 23), (0, 0, 14), 33),
    'shutdown': ((-40, -46, 18), (6, 6, 14), 63),
    'return': ((-43, -57, 12), (6, 8, 14), 60),
}


def smooth(value):
    value = min(1., max(0., value))
    return value * value * (3 - 2 * value)


def finish(obj, name, material, parent=None):
    obj.name = name
    obj.parent = parent
    obj.data.materials.append(material)
    if obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = len(poly.vertices) <= 4
    return obj


def empty(name, point=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent, obj.location = parent, point
    return obj


def cone(name, point, bottom, top, length, material, parent=None, axis=(0, 0, 1)):
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=bottom, radius2=top, depth=length)
    obj = finish(bpy.context.object, name, material, parent)
    obj.location = point
    obj.rotation_euler = AXIS.rotation_difference(Vector(axis).normalized()).to_euler()
    return obj


def sphere(name, point, dimensions, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20)
    obj = finish(bpy.context.object, name, material, parent)
    obj.location, obj.scale = point, dimensions
    return obj


def mesh(name, rings, material, parent):
    width = len(rings[0])
    vertices = [point for ring in rings for point in ring]
    faces = [tuple(reversed(range(width)))]
    for offset in range(0, len(vertices)-width, width):
        for i in range(width):
            nxt = (i + 1) % width
            faces.append((offset+i, offset+nxt, offset+nxt+width, offset+i+width))
    faces.append(tuple(range(len(vertices)-width, len(vertices))))
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, material, parent)


def airfoil(chord, thickness, angle, height, count=32):
    result = []
    for i in range(count):
        theta = tau * i / count
        y = .5 * (1 - cos(theta))
        x = sin(theta) * thickness * (.75 + .25 * cos(theta)) + .085 * sin(pi * y)
        x, y = chord * x, chord * (y - .35)
        result.append((x*cos(angle)-y*sin(angle), x*sin(angle)+y*cos(angle), height))
    return result


def blade(material, parent):
    sections = ((.0, .62, .28, 20), (.55, .62, .26, 18), (1.3, .79, .19, 16),
                (2.25, .86, .155, 13), (3.4, .74, .14, 10), (5.5, .62, .12, 7),
                (7.7, .49, .112, 4), (9.6, .37, .108, 2), (11.2, .22, .11, 0),
                (RADIUS - .66, .07, .11, -1))
    rings = [airfoil(chord, thick, radians(angle), height)
             for height, chord, thick, angle in sections]
    rings[0] = [(.26*cos(tau*i/32), .26*sin(tau*i/32), 0) for i in range(32)]
    return mesh('Twisted tapered blade', rings, material, parent)


def arrow(name, start, end, material, parent=None, radius=.034):
    begin, tip = Vector(start), Vector(end)
    vector = tip - begin
    direction = vector.normalized()
    head = min(vector.length * .4, radius * 6.0)
    shaft = cone(name+' shaft', (begin+tip-direction*head)/2, radius, radius,
                 vector.length-head, material, parent, direction)
    cone(name+' head', tip-direction*head/2, radius*2.35, .001, head, material, parent, direction)
    return shaft


def turbine(prefix, xy, materials, *, detail=False):
    white, metal, amber = (materials[key] for key in ('white', 'metal', 'amber'))
    base = empty(prefix + ' foundation', (*xy, 0))
    cone(prefix + ' monopile', (0, 0, .43), .58, .53, 1.13, amber, base)
    cone(prefix + ' tapered tower', (0, 0, 7.8), .51, .30, 14.45, white, base)
    yaw = empty(prefix + ' yaw', (0, 0, HEIGHT), base)
    cone(prefix + ' yaw bearing', (0, 0, -.22), .31, .34, .20, metal, yaw)
    sphere(prefix + ' nacelle', (.35, 0, .02), (1.2, .51, .48), white, yaw)
    cone(prefix + ' shaft flange', (-.82, 0, 0), .46, .46, .55, metal, yaw, (1, 0, 0))
    rotor = empty(prefix + ' rotor', (HUB.x, 0, 0), yaw)
    sphere(prefix + ' spinner', (-.08, 0, 0), (.66, .62, .62), white, rotor)
    pivots = []
    for number in range(3):
        arm = empty(f'{prefix} spoke {number}', parent=rotor)
        arm.rotation_euler.x = tau * number / 3
        cone(f'{prefix} static bearing {number}', (0, 0, .59), .35, .35, .21,
             metal if detail else white, arm)
        pivot = empty(f'{prefix} pitch {number}', (0, 0, .66), arm)
        cone(f'{prefix} blade flange {number}', (0, 0, .074), .298, .28, .15,
             amber if detail else white, pivot)
        blade(white, pivot)
        if detail:
            arrow(f'{prefix} pitch witness {number}', (.07, -.05, .2), (.41, -.05, .2), amber, pivot, .018)
        pivots.append(pivot)
    return yaw, rotor, pivots


def ocean(materials):
    sea = materials['sea']
    nodes, links = sea.node_tree.nodes, sea.node_tree.links
    shader = nodes.get('Principled BSDF')
    position = nodes.new('ShaderNodeTexCoord')
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (.43, 1.75, .6)
    links.new(position.outputs['Object'], stretch.inputs[0])
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = .7
    noise.inputs['Detail'].default_value = 3.
    links.new(stretch.outputs[0], noise.inputs['Vector'])
    tint = nodes.new('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].position, tint.color_ramp.elements[0].color = .19, (.014, .047, .071, 1)
    tint.color_ramp.elements[1].position, tint.color_ramp.elements[1].color = .81, (.076, .25, .32, 1)
    links.new(noise.outputs['Fac'], tint.inputs[0])
    links.new(tint.outputs['Color'], shader.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .32
    bump.inputs['Distance'].default_value = .17
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=1800)
    finish(bpy.context.object, 'Open sea', sea)


def setup():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 8)
    scene.render.image_settings.quality = 91
    studio_world(scene, (.38, .57, .73), .7)
    sun = bpy.data.lights.new('Low afternoon sun', 'SUN')
    sun.energy, sun.angle, sun.color = 2.2, .18, (1.0, .87, .70)
    lamp = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(lamp)
    lamp.rotation_euler = (radians(28), radians(-38), radians(-38))
    area(scene, 'Soft sky', (0, -20, 31), (0, 0, 13), 3600, (32, 32), (.67, .81, 1.))
    materials = {
        'white': surface('Light gray protective finish', (.67, .73, .76), .25, .37),
        'metal': surface('Brushed bearing metal', (.14, .22, .27), .64, .30),
        'amber': surface('Service yellow', (.95, .40, .047), .26, .40),
        'sea': surface('Ocean', (.018, .08, .13), .34, .30),
        'teal': surface('Relative airflow', (.017, .58, .78), .13, .29),
        'dark': surface('Diagram background', (.031, .057, .084), .04, .58),
    }
    for key in ('teal', 'amber'):
        shader = materials[key].node_tree.nodes.get('Principled BSDF')
        shader.inputs['Emission Color'].default_value = materials[key].diffuse_color
        shader.inputs['Emission Strength'].default_value = .35
    return scene, materials


def build(spec):
    kind = spec['id']
    scene, mat = setup()
    point, focus, width = VIEWS[kind]
    bpy.ops.object.camera_add(location=point)
    camera = bpy.context.object
    camera.rotation_euler = (Vector(focus) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = 'ORTHO', width, 1000
    scene.camera = camera
    models = []
    section = None
    if kind == 'section':
        bpy.ops.mesh.primitive_plane_add(size=70, location=(0, 0, -.27))
        finish(bpy.context.object, 'Wind section chart', mat['dark'])
        section = empty('Section pivot')
        mesh('Airfoil cut sample', [airfoil(3.85, .13, 0, z) for z in (-.06, .23)], mat['white'], section)
        arrow('Rotating chord witness', (0, -1.35, .25), (0, 2.50, .25), mat['amber'], section, .025)
        for y in (-2.12, -1.46, -.79, -.12, .55, 1.22):
            arrow('Relative flow before the section', (-3.3, y, .12), (-1.42, y+.88, .12), mat['teal'])
    else:
        ocean(mat)
        detail = kind in {'root', 'feather'}
        positions = [(0, 0)]
        if kind in {'farm', 'shutdown', 'return'}:
            positions += [(28, 9), (54, 17), (19, 40), (48, 53)]
        models = [turbine(f'Turbine {i+1}', coords, mat, detail=detail)
                  for i, coords in enumerate(positions)]
        if kind in {'yaw', 'regulate', 'feather', 'farm'}:
            for i in range(3):
                arrow('Wind direction', (-9., (i-1)*2, 11.3), (-4.2, (i-1)*2, 11.3),
                      mat['teal'], radius=.085)
    start, stop = spec['motion']

    def pose(time):
        phase = smooth((time-start) / (stop-start))
        if section:
            section.rotation_euler.z = radians(-47 - 17 * phase)
            return
        for index, (yaw, rotor, pivots) in enumerate(models):
            slow = 2 * phase - phase * phase
            running = .52 * time
            state = {
                'farm': (.95 * slow if index == 0 else running, .18 + 1.05 * phase if index == 0 else .20, 0),
                'root': (0, .06 + 1.10 * phase, 0),
                'feather': (.50 * slow, .18 + 1.22 * phase, 0),
                'yaw': (.75 * phase, .24, -.64 * (1 - phase)),
                'regulate': (1.85 * phase, .22 + .46 * sin(pi * phase), 0),
                'shutdown': (1.33 * slow if index % 2 == 0 else running,
                             .20 + 1.22 * phase if index % 2 == 0 else .33, 0),
                'return': (running if index % 2 else 0, .28 if index % 2 else 1.40, 0),
            }[kind]
            spin, pitch, heading = state
            yaw.rotation_euler.z = heading
            rotor.rotation_euler.x = .12 * index + spin
            for pivot in pivots:
                pivot.rotation_euler.z = pitch
        camera.location = Vector(point) + Vector((.35, .73, .24)) * phase
        camera.rotation_euler = (Vector(focus) - camera.location).to_track_quat('-Z', 'Y').to_euler()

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
    # Expose every logical frame. Static holds share an identical render.
    start, stop = (round(value * 30) for value in spec['motion'])
    if spec['id'] in {'farm', 'shutdown', 'return'}:
        start, stop = 0, count - 1
    for frame in range(0, count, 4 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        source = min(max(frame, start), stop)
        if not path.exists():
            if source in rendered:
                path.hardlink_to(rendered[source])
            else:
                pose(source / 30)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        rendered[source] = path


if __name__ == '__main__':
    main()
