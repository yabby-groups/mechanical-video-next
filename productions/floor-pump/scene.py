"""Original 3D pump and qualitative, open-sided pneumatic models."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
BLENDER = HERE.parents[1] / 'blender'
sys.path.insert(0, str(BLENDER))
from cinematic import area, studio_world

geometry = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, group, pipe, ring = (geometry[name] for name in ('block', 'cylinder', 'group', 'pipe', 'ring'))

UP, DOWN, BASE, BORE = 6.4, 1.15, .82, .49


def ease(time, start, end):
    x = max(0., min(1., (time - start) / (end - start)))
    return x*x*(3 - 2*x)


def material(name, color, metal=0):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*color, 1.)
    result.use_nodes = True
    surface = result.node_tree.nodes.get('Principled BSDF')
    surface.inputs['Base Color'].default_value = result.diffuse_color
    surface.inputs['Metallic'].default_value = metal
    surface.inputs['Roughness'].default_value = .41
    return result


def donut(name, center, major, minor, finish, parent=None, *, vertical=False):
    shape = ring(name, [(major + minor*cos(i*tau/12), minor*sin(i*tau/12)) for i in range(12)],
                 finish, parent, sides=56)
    shape.location = center
    if vertical:
        shape.rotation_euler.x = pi/2
    return shape


def points_along(path, t):
    points = [Vector(p) for p in path]
    lengths = [(b-a).length for a, b in zip(points, points[1:])]
    length = min(max(t, 0.), 1.) * sum(lengths)
    for index, span in enumerate(lengths[:-1]):
        if length <= span:
            return points[index].lerp(points[index+1], length/span)
        length -= span
    return points[-2].lerp(points[-1], length/lengths[-1])


def pump(name, x, finish, *, section, downstream=False):
    root = group(name, (x, 0, 0))
    blue, dark, silver, orange, air, pale = (finish[k] for k in ('blue', 'dark', 'silver', 'orange', 'air', 'pale'))
    upper = group('moving handle', parent=root)
    block('T handle', (0, 0, 12.35), (2.45, .45, .31), dark, upper, edge=.10)
    cylinder('rod', .099, 12.24 - UP, (12.24 + UP)/2, silver, upper, sides=24)
    piston = cylinder('piston', .455, .19, 0, silver, upper, sides=40, edge=.015)
    piston.location.z = UP
    o_ring = donut('piston gasket', (0, 0, UP-.07), .444, .046, orange, upper)
    profile = [(BORE, BASE), (.58, BASE), (.58, 6.85), (BORE, 6.85)]
    shell = ring('barrel', profile, blue, root, end=pi if section else tau, sides=48)
    ring('head guide', ((.101,6.77), (.60,6.77), (.60,6.95), (.101,6.95)), dark, root, sides=48)
    block('foot platform', (0, 0, .29), (2.80, 1.48, .32), dark, root, edge=.12)
    cylinder('pump manifold', .59, .43, .63, dark, root, sides=44)
    if section:
        # This branch indicates the intake function at the chamber boundary.
        # Its position and the outlet seat are schematic.
        outlet = ((0, 0, 1.05), (0, 0, BASE+.03), (.59, 0, BASE+.03),
                  (1.29, 0, BASE+.03), (2.08, 0, BASE+.03))
        intake = ((-1.72, 0, 1.06), (-.67, 0, 1.06), (-.27, 0, 1.06), (0, 0, 1.20))
        # Open troughs keep both the seat and the directional tracer visible.
        pipe('outlet passage', [(a,.12,c-.11) for a,b,c in outlet], .091, silver, root)
        pipe('intake passage', [(a,.12,c-.11) for a,b,c in intake], .091, silver, root)
        for height in (.68, 1.02):
            block('seat throat rim', (.76, .02, height), (.09,.28,.12), silver, root, edge=.015)
        valve = cylinder('outlet check disk', .12, .09, 0, orange, root, sides=32)
        valve.rotation_euler.y = pi/2
        valve.location = (.84, 0, BASE+.03)
        inlet = block('intake shutter', (-.76, 0, 1.06), (.10,.24,.23), orange, root, edge=.02)
        tracer = [cylinder('chamber air marker', .043, .085, 0, air, root, sides=12, edge=.015)
                  for _ in range(20)]
        flow = [cylinder('flow marker', .076, .15, 0, air, root, sides=12, edge=.02)
                for _ in range(6)]
        if downstream:
            block('downstream reservoir section', (1.91,.20,1.06), (.95,.11,1.13), blue, root, edge=.08)
            for i in range(4):
                marker = cylinder('downstream air', .043, .085, 0, pale, root, sides=12, edge=.015)
                marker.location = (1.61 + .18*(i%2), -.015, 1.15+.23*(i//2))
    else:
        gauge = cylinder('analogue gauge bezel', .65, .23, .52, silver, root)
        gauge.location.y = -.78
        face = cylinder('analogue gauge face', .59, .025, .651, pale, root, sides=48, edge=0)
        face.location.y = -.78
        dial = group('gauge needle pivot', (0, -.78, .69), root)
        for i in range(11):
            angle = (-.7 + 1.4*i/10)*pi
            tick = block('gauge tick', (.48*sin(angle), -.78+.48*cos(angle), .674), (.02,.105,.013), dark, root, edge=0)
            tick.rotation_euler.z = -angle
        block('gauge needle', (0, .20, 0), (.036,.45,.022), orange, dial, edge=.006)
        hose = ((.38,.42,.56), (1.12,.45,.23), (2.25,.35,.23), (3.24,.24,.40), (3.64,.18,.68))
        pipe('hose to bicycle valve', hose, .075, dark, root, bezier=True)
        wheel = group('bicycle wheel', (3.67,.20,2.23), root)
        donut('rubber tyre', (0,0,0), 1.94,.18,dark,wheel,vertical=True)
        donut('aluminium rim', (0,0,0), 1.75,.085,silver,wheel,vertical=True)
        for i in range(16):
            angle = i*tau/16
            pipe('spoke', [(0,0,0), (1.74*cos(angle),0,1.74*sin(angle))], .018, silver, wheel)
        hub = cylinder('hub', .23,.43,0,silver,wheel,sides=28)
        hub.rotation_euler.x = pi/2
        cylinder('valve stem', .077,.30,-1.56,silver,wheel,sides=20)
        block('locking nozzle', (3.66,.20,.59), (.30,.33,.30), blue, root, edge=.045)

    def pose(height, gate=0., fill=0., route=None, phase=0., gauge=0., removed=0.):
        upper.location.z = height - UP
        if not section:
            dial.rotation_euler.z = .95 - gauge * 1.2
            return
        valve.location.x = .84 + .29*gate
        valve.location.z = BASE+.03 + .54*removed
        valve.rotation_euler.y = pi/2 + removed*.75
        inlet.location.z = 1.06 + fill*.26
        for idx, marker in enumerate(tracer):
            row, col = divmod(idx, 4)
            fraction = (.50 + row + .12*sin(idx + phase*tau))/5
            marker.location = ((col-1.5)*.157 + .024*sin(idx+phase*tau), -.064,
                               BASE+.05 + (height-BASE-.18)*fraction)
        for idx, marker in enumerate(flow):
            marker.hide_render = route is None
            if route is not None:
                marker.location = points_along(route, (phase + idx/len(flow)) % 1.)
                marker.location.y -= .16

    return pose, {'piston': piston, 'gasket': o_ring, 'shell': shell, **(
        dict(outlet=outlet, intake=intake, valve=valve, fill=inlet) if section else {})}


def build(shot):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 91
    scene.render.fps = 30
    scene.view_settings.view_transform = 'AgX'
    mats = {key: material(key, color, metal) for key, color, metal in (
        ('blue', (.045,.32,.66), .15), ('dark', (.047,.063,.073), .0),
        ('silver', (.65,.72,.78), .52), ('orange', (.97,.23,.035), .05),
        ('air', (.015,.95,.98), .0), ('pale', (.75,.93,.93), .0),
        ('stage', (.085,.125,.155), .0))}
    block('work surface', (0,0,.02), (200,200,.16), mats['stage'], edge=0)
    studio_world(scene, (.22,.31,.43), .41)
    area(scene, 'key', (-4,-7,12), (0,0,3.5), 1850, (8, 8))
    area(scene, 'fill', (5,-3,8), (0,0,3), 950, (7, 7))
    area(scene, 'rim', (-3,6,9), (0,0,4), 1400, (7, 7))
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.type = 'ORTHO'
    comparison = shot in (4, 5)
    exterior = shot in (0, 6)
    primary, main = pump('Pump', -2.55 if comparison else -.75 if exterior else -.45,
                         mats, section=not exterior, downstream=shot >= 2)
    if comparison:
        secondary, other = pump('Comparison', 2.45, mats, section=True, downstream=True)
    def frame(time):
        focus, view, scale = ((1.1, 0, 6.05), (4,-17,4), 24.0) if exterior else (
            (.10, 0, 3.32), (1.6,-18,2.15), 15.0 if comparison or shot == 1 else 12.2)
        if shot in (2, 3, 4, 5, 6):
            station, angle, width, begin, finish = {
                2: ((.56,0,2.05), (1.6,-18,2.15), 7.5, 1.35, 3.65),
                3: ((.28,0,2.05), (1.6,-18,2.15), 7.7, -1.1, 0),
                4: ((.23,0,1.84), (1.6,-18,2.15), 10.4, .75, 3.0),
                5: ((.23,0,1.92), (1.6,-18,2.15), 10.4, 1.65, 4.25),
                6: ((.82,0,1.95), (1.8,-12,13), 9.0, 1.75, 3.9),
            }[shot]
            amount = ease(time, begin, finish)
            focus = Vector(focus).lerp(Vector(station), amount)
            view = Vector(view).lerp(Vector(angle), amount)
            scale += (width-scale)*amount
        aim = Vector(focus)
        camera.location = aim + Vector(view)
        camera.rotation_euler = (aim-camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera.data.ortho_scale = scale

    def pose(time):
        frame(time)
        if exterior:
            strokes = ease(time, .75, 2.7) - ease(time, 3.8, 5.9)
            if shot == 6:
                strokes += ease(time, 5.95, 7.3)
            gauge = .23 + .30*ease(time, 1.75, 2.7) + (.26*ease(time, 6.7, 7.25) if shot == 6 else 0.)
            primary(UP-(UP-DOWN)*strokes, gauge=gauge)
            return
        if shot == 1:
            primary(UP-3.55*ease(time, 2.05, 6.7), phase=time*.24)
            return
        if shot in (2, 5):
            stroke = ease(time, .60, 7.8)
            height = UP-(UP-DOWN)*stroke
            low_gate = ease(stroke, .49, .57)
            high_gate = ease(stroke, .80, .88)
            primary(height, gate=low_gate, route=main['outlet'] if low_gate > .75 else None, phase=time*.93)
            if comparison:
                secondary(height, gate=high_gate, route=other['outlet'] if high_gate > .75 else None, phase=time*.93)
            return
        stroke = ease(time, 1.45 if shot == 3 else 2.25, 7.50)
        height = DOWN + (UP-DOWN)*stroke
        gate = 1-ease(time, .05, 1.25)
        intake = ease(stroke, .12, .29)
        primary(height, gate=gate, fill=intake, route=main['intake'] if intake > .75 else None, phase=time*.73)
        if comparison:
            removed = ease(time, .35, 2.10)
            secondary(height, removed=removed, route=other['outlet'][::-1] if stroke > .06 else None, phase=time*.73)

    return scene, pose, lambda graph: {'piston_height': main['piston'].evaluated_get(graph).matrix_world.translation.z}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True, parents=True)
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        if path.exists():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
