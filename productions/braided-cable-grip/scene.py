"""Original 3D demonstration of a finger trap and a cable pulling grip."""
import argparse
import json
from math import cos, pi, sin, sqrt
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, render_settings, studio_world, surface

TURNS = .82
LENGTH = 3.0
RADIUS = .62
STRAND = .031
CONTACT = .46
WEAVE = .034
JACKET = CONTACT - STRAND - WEAVE
SPAN = sqrt(LENGTH**2 + (2*pi*TURNS*RADIUS)**2)


def ease(value):
    value = min(1, max(0, value))
    return value**2 * (3 - 2*value)


def axis_length(radius):
    return sqrt(SPAN**2 - (2*pi*TURNS*radius)**2)


def line(name, points, radius, material):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth, curve.bevel_resolution = radius, 2
    spline = curve.splines.new('POLY')
    spline.points.add(len(points) - 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    curve.materials.append(material)
    move_line(obj, points)
    return obj


def move_line(obj, points):
    for node, point in zip(obj.data.splines[0].points, points, strict=True):
        node.co = (*point, 1)


def orb(name, center, dimensions, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=center)
    obj = bpy.context.object
    obj.name, obj.scale = name, dimensions
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def cylinder(name, length, radius, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=length,
                                        rotation=(0, pi/2, 0))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
    return obj


def build(index, frames):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 4)
    studio_world(scene, (.18, .29, .38), .55)
    floor = surface('Blue enamel bench', (.032,.076,.112), .08, .75)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.70))
    bpy.context.object.data.materials.append(floor)
    area(scene, 'Softbox', (-3,-4,7), (0,0,0), 1450, (5,5), (1,.91,.76))
    area(scene, 'Cross light', (3,2,5), (0,0,0), 1650, (5,5), (.68,.84,1))
    area(scene, 'Front fill', (4,-4,2), (0,0,0), 380, (4,4))
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.type = 'ORTHO'
    flat = index == 2
    cable = index in (4,5,6)
    fingers = index in (0,1)
    camera.location = (.0,-.01,10) if flat else (1.2,-8,5.4)
    camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale = (8.8,8.8,6.4,6.0,9.4,9.4,9.4)[index]
    gold = surface('Honey dyed fibre', (.85,.34,.06), .16, .48)
    cream = surface('Pale dyed fibre', (.86,.66,.26), .12, .46)
    silver = surface('Braided steel', (.55,.68,.78), .62, .29)
    blue = surface('Cable insulation', (.023,.045,.068), .04, .39)
    skin = surface('Schematic warm clay fingers', (.63,.31,.22), 0, .49)
    nail = surface('Schematic nail', (.87,.56,.47), 0, .43)
    dot = surface('Orange witness beads', (1,.21,.032), .22, .33)

    blank = [(0,0,0)] * 81
    if flat:
        mesh_edges = [line(f'Cell edge {i}', [(0,0,0)]*2, .053, (gold,cream)[i%2]) for i in range(4)]
        beads = [orb(f'Cell vertex {i}', (0,0,0), (.105,.105,.105), dot) for i in range(4)]
    else:
        strands = [line(f'{hand:+d} strand {lane}', blank, STRAND, silver if cable else (gold if hand > 0 else cream))
                   for hand in (1,-1) for lane in range(8)]
    if fingers:
        fingertips = [orb(f'Finger {side}', (0,0,0), (1.12,JACKET,JACKET), skin) for side in (-1,1)]
        nails = [orb(f'Nail {side}', (0,0,0), (.31,.20,.046), nail) for side in (-1,1)]
    if cable:
        jacket = cylinder('Cable jacket', 5.5, JACKET, blue)
        inner = cylinder('Cable end', .025, .32, cream)
        eye = line('Pulling eye', [(0,0,0)]*73, .054, silver)
        joins = [line(f'Eye junction {i}', [(0,0,0)]*2, .046, silver) for i in range(4)]

    def pose(seconds):
        progress = seconds * 30 / max(1, frames - 1)
        pull = (ease((progress-.31)/.50), 1-ease((progress-.16)/.65),
                ease((progress-.35)/.54), ease((progress-.30)/.56),
                .0, ease((progress-.05)/.50), 1)[index]
        shift = (.0 if index != 5 else .62 * ease((progress-.55)/.40))
        if index == 6:
            shift = .62
        radius = RADIUS + (CONTACT-RADIUS)*pull
        length = axis_length(radius)
        if flat:
            half_height = .88 + .65*pull
            half_width = sqrt(1.78**2 - half_height**2)
            points = [(0,half_height,0),(half_width,0,0),(0,-half_height,0),(-half_width,0,0)]
            for i,(edge,bead) in enumerate(zip(mesh_edges,beads,strict=True)):
                move_line(edge,[points[i],points[(i+1)%4]])
                bead.location = points[i]
            return
        for number,strand in enumerate(strands):
            hand = 1 if number < 8 else -1
            lane = number % 8
            points = []
            for sample in range(81):
                t = sample / 80
                angle = 2*pi*(hand*TURNS*t + lane/8)
                clearance = WEAVE * hand * cos(16*pi*TURNS*t)
                r = radius + clearance
                points.append((shift + length*(t-.5),r*cos(angle),r*sin(angle)))
            move_line(strand,points)
        if fingers:
            extra = 1.02 * ease((progress-.78)/.20) if index == 1 else .0
            for side,finger,tip in zip((-1,1),fingertips,nails,strict=True):
                finger.location.x = side*(length*.5 + .19*(1-pull) + extra)
                tip.location = (finger.location.x-side*.62,-.14,.35)
        if cable:
            feed = -.88*(1-ease((progress-.14)/.65)) if index == 4 else 0
            tip_x = .98 + shift + feed
            jacket.location.x = tip_x - 2.75
            inner.location.x = tip_x
            edge = shift + length*.5
            offset = edge+.93
            move_line(eye,[(offset+.45*cos(2*pi*i/72), 0, .27*sin(2*pi*i/72)) for i in range(73)])
            for i, junction in enumerate(joins):
                angle = i*pi/2
                move_line(junction,[(edge,radius*cos(angle),radius*sin(angle)),(edge+.48,0,0)])
    return scene, pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    opts = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(opts.timing.read_text())[opts.shot]
    scene, pose = build(opts.shot, count)
    if checker := globals().get('check_mechanics'):
        verify = runpy.run_path(str(Path(__file__).with_name('mechanics_review.py')))
        measure = None

        def model(graph):
            nonlocal measure
            measure = verify['RELATIONS']['grip'](scene, graph)

        if checker(scene, pose, count, lambda graph: measure(graph), model=model):
            return
    scene.render.resolution_percentage = 45 if opts.preview else 100
    directory = opts.directory / f'shot-{opts.shot}'
    directory.mkdir(parents=True, exist_ok=True)
    motion_ranges = ((.31,.81),(.16,.98),(.35,.89),(.30,.86),(.14,.79),(.05,.95),(0,0))
    low, high = motion_ranges[opts.shot]
    first, last = int(low*(count-1)), min(count-1, 1+int(high*(count-1)))
    rendered = {}
    for frame in range(0, count, 4 if opts.preview else 1):
        target = directory / f'{frame:05d}.jpg'
        source = min(last, max(first, frame))
        if not target.exists():
            if source in rendered:
                target.hardlink_to(rendered[source])
            else:
                pose(source/30)
                scene.render.filepath = str(target)
                bpy.ops.render.render(write_still=True)
        rendered[source] = target


if __name__ == '__main__':
    main()
