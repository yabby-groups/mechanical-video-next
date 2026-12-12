"""Original sectional animation of a non-rotating orbiting scroll."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from cinematic import area, render_settings, studio_world, surface

GEOMETRY = json.loads((HERE / 'geometry.json').read_text())
RADIUS = GEOMETRY['radius']


def prism(name, path, base, height, material, bevel=0):
    count = len(path)
    vertices = [(x, y, z) for z in (base, base + height) for x, y in path]
    outline = [Vector((x, y, base)) for x, y in path]
    indices = {tuple(point): index for index, point in enumerate(outline)}
    top = [[point if isinstance(point, int) else indices[tuple(point)] for point in triangle]
           for triangle in tessellate_polygon([outline])]
    faces = [tuple(reversed(face)) for face in top]
    faces.extend(tuple(i + count for i in face) for face in top)
    faces.extend((i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    if bevel:
        modifier = obj.modifiers.new('Machined edges', 'BEVEL')
        modifier.width, modifier.segments = bevel, 2
        modifier.limit_method = 'ANGLE'
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def solid(name, kind, location, size, material, bevel=.035):
    if kind == 'disk':
        bpy.ops.mesh.primitive_cylinder_add(vertices=72, location=location)
    else:
        bpy.ops.mesh.primitive_cube_add(size=2, location=location)
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        edges = obj.modifiers.new('Machined edges', 'BEVEL')
        edges.width, edges.segments, edges.limit_method = bevel, 3, 'ANGLE'
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def ring(name, center, outer, inner, height, material, bore=None):
    bore = center if bore is None else bore
    z = center[2]
    scale_data = [(center[:2], outer), (bore[:2], inner)]
    vertices = [(origin[0] + radius*cos(i*tau/96), origin[1] + radius*sin(i*tau/96), zz)
                for zz in (z-height/2, z+height/2) for origin, radius in scale_data for i in range(96)]
    faces = []
    for i in range(96):
        j = (i+1) % 96
        faces.extend(((j, i, i+96, j+96), (i+192,j+192,j+288,i+288),
                      (i,j,j+192,i+192), (j+96,i+96,i+288,j+288)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def anchor(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    return obj


def arrow(name, material, *, z=.69):
    return prism(name, [(-.48,-.085), (.18,-.085), (.18,-.22), (.52,0),
                        (.18,.22), (.18,.085), (-.48,.085)], z, .045, material, .013)


def eased(value):
    value = max(0, min(1, value))
    return value * value * (3 - 2*value)


def outdoor_unit(materials):
    enamel, dark, steel, brass = materials
    solid('Powder coated outdoor case', 'box', (0,0,0), (3.43,1.12,1.86), enamel, .14)
    bezel = solid('Fan aperture', 'disk', (-.95,-1.17,0), (1.49,1.49,.10), dark)
    bezel.rotation_euler.x = pi/2
    fan = anchor('Outdoor fan')
    fan.location = (-.95,-1.29,0)
    hub = solid('Fan hub', 'disk', (0,0,0), (.29,.29,.07), steel)
    hub.rotation_euler.x = pi/2
    hub.parent = fan
    blade = [(.2,-.11),(.76,-.34),(1.22,-.17),(1.28,.10),(1.03,.33),(.57,.38),(.22,.13)]
    for index in range(5):
        part = prism('Fan blade', blade, 0, .07, steel, .025)
        part.rotation_euler = (pi/2, -index*tau/5, 0)
        part.parent = fan
    for i in range(1, 8):
        grille = ring('Concentric fan guard', (-.95,0,0), i*.20+.025, i*.20, .04, enamel)
        grille.rotation_euler.x = pi/2
        grille.location.y = -1.40
    for i in range(4):
        part = solid('Fan guard brace', 'box', (-.95,-1.43,0), (1.46,.028,.025), dark, .012)
        part.rotation_euler.y = i*pi/4
    for i in range(9):
        solid('Service panel vent', 'box', (1.99,-1.15,1.15-i*.24), (.73,.055,.036), dark)
    for side in (-1, 1):
        solid('Mounting foot', 'box', (side*2.24,0,-1.94), (.43,1.42,.08), dark)
    for z in (-.86, -1.22):
        line = solid('Refrigerant service connection', 'disk', (3.56,.02,z), (.14,.14,.29), brass)
        line.rotation_euler.y = pi/2
    return fan


def build(index, frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 4)
    studio_world(scene, (.20,.29,.39), .52)
    steel = surface('Fixed scroll, satin nickel', (.36,.54,.66), .63, .37)
    brass = surface('Orbiting scroll, warm machining finish', (.64,.30,.09), .57, .36)
    dark = surface('Blue-black engineering bench', (.024,.054,.085), .18, .65)
    enamel = surface('Outdoor case enamel', (.65,.77,.81), .16, .31)
    mint = surface('Traced refrigerant pocket', (.02,.69,.51), .18, .30)
    blue = surface('Other pockets', (.035,.24,.55), .18, .38)
    orange = surface('Discharge marker', (.92,.24,.045), .13, .32)
    mark = surface('Direction marks', (.92,.93,.55), .06, .33)
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.type = 'ORTHO'
    product = index in (0, 6)
    if index != 3:
        solid('Studio surface', 'box', (0,0,-2.76), (200,200,.1), dark, 0)
    area(scene, 'Key', (-3,-4,7), (0,0,0), 1550, (7,5), (1,.89,.73))
    area(scene, 'Rim', (3,3,6), (0,0,0), 1750, (5,6), (.61,.82,1))
    area(scene, 'Soft fill', (1,-5,4), (0,0,0), 520, (6,6), (.86,.94,1))

    focus = Vector((0,0,0))
    cameras = ((.0,-1.4,11), (.0,-.04,11), (4,-9,1.25), (6,-9,-1.55),
               (.0,-.03,11), (1,-2.2,11), (.0,-1.4,11))
    scales = (12.1,9.2,10.0,9.6,9.0,8.4,12.1)
    moving = anchor('Orbit translates without spin')
    fixed = prism('Fixed wrap', GEOMETRY['wrap'], 0, .62, steel, .022)
    moving_wall = prism('Orbiting wrap', GEOMETRY['wrap'], 0, .62, brass, .022)
    moving_wall.rotation_euler.z, moving_wall.parent = pi, moving
    port = GEOMETRY['port']
    plate = ring('Section background and port projection', (0,0,-.10), 3.72, .15, .2, dark, port)
    mouth = ring('Central discharge lip', (*port,.006), .182,.15,.01, orange)
    scroll = (fixed, moving_wall, plate, mouth)
    if product:
        fan = outdoor_unit((enamel, dark, steel, brass))
        outside = [obj for obj in scene.objects if obj not in scroll and obj != moving
                   and obj.type not in ('CAMERA', 'LIGHT') and obj.name != 'Studio surface']
        outside_root = anchor('Air conditioner location')
        for obj in outside:
            if obj.parent is None:
                obj.parent = outside_root
        outside_root.location = (-5.25,0,0)
        outside_root.scale = (.37,.37,.37)
        outside_root.rotation_euler.z = .18
        outside_root.rotation_euler.x = -1.12
        focus.x = -1.60
    if index == 5:
        ring('Discharge aperture overlay', (*port,.462), .187,.158,.017, mark)
        exhaust = solid('Refrigerant flow in the central port', 'disk', (*port,.48),
                        (.105,.105,.14), orange)
        inlet = arrow('Refrigerant supply at the outer edge', mint)
    if index == 1:
        path = ring('Circular center path', (0,0,.65), RADIUS+.013,RADIUS-.013,.013, mint)
        stationary_mark = arrow('Reference pointing right', mark)
        stationary_mark.location = (-3.03,-2.3,0)
        moving_mark = arrow('Witness on the orbiting disk', mark)
        moving_mark.parent = moving
        moving_mark.location = (0,-1.95,0)
        witness = solid('Orbiting center witness', 'disk', (0,0,.76), (.075,.075,.05), mint)
        witness.parent = moving
    if index in (2,3):
        focus.z = -.65
        plate.hide_render = True
        mouth.hide_render = True
        fixed.hide_render = True
        crank = anchor('Rotating axis')
        solid('Main shaft through the motor rotor', 'disk', (0,0,-1.93), (.33,.33,.68), steel)
        rotor = solid('Motor rotor', 'disk', (0,0,-2.12), (.98,.98,.34), dark)
        offset_disk = solid('Crank web', 'disk', (0,0,-1.48), (.94,.94,.18), steel)
        offset_disk.parent = crank
        pin = solid('Offset driving pin', 'disk', (0,RADIUS,-1.09), (.15,.15,.30), orange)
        pin.parent = crank
        back = ring('Orbiting plate back and pin receiver', (0,0,-.29), 3.38,.17,.40, brass)
        back.parent = moving
        if index == 3:
            area(scene, 'Light under the orbiting plate', (3,-6,.2), (0,0,-.65),
                 950, (4,3), (.78,.93,1))
            slider = anchor('Oldham ring slides on housing X')
            slider_ring = ring('Oldham ring', (0,0,-.70),2.18,1.92,.24, mint)
            slider_ring.parent = slider
            for sign in (-1,1):
                lower = solid('Housing key, X slide', 'box', (sign*2.05,0,-.90),
                              (.24,.14,.17), mint)
                upper = solid('Orbiting key, Y slide', 'box', (0,sign*2.05,-.50),
                              (.14,.24,.17), mint)
                lower.parent = upper.parent = slider
                for border in (-1,1):
                    solid('Fixed X guide face', 'box', (sign*2.05,border*.25,-.98),
                          (.86,.09,.17), steel)
                    rail = solid('Orbiting Y guide face', 'box', (border*.25,sign*2.05,-.52),
                                 (.09,.83,.16), brass)
                    rail.parent = moving

    gas_objects = []
    cached_gas = None

    def pose(seconds):
        nonlocal cached_gas
        progress = min(1, max(0, seconds * 30 / max(1, frames - 1)))
        camera_position = Vector(cameras[index]) + focus
        camera_position.x += .12 * (progress-.5)
        camera.location = camera_position
        camera.rotation_euler = (focus-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale = scales[index] * (1-.045*eased(progress))
        if product:
            fan.rotation_euler.y = -tau*progress*1.5
            reveal = eased((seconds-.75)/2.1)
            if index == 6:
                reveal = 1 - eased((seconds-7)/3.5)
            camera.location.x = -5.25 + 3.65 * reveal
            camera.rotation_euler = (Vector((camera.location.x,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
            camera.data.ortho_scale = 3.85 + 8.25 * reveal
        phase = (
            144 - 24*eased((progress-.18)/.59),
            120 - 240*eased((progress-.02)/.96),
            120 - 240*eased((progress-.04)/.91),
            120 - 240*eased((progress-.01)/.98),
            135 - 80*eased((progress-.07)/.9),
            55 - 8*eased(progress/.28),
            113 - 48*eased(progress/.75),
        )[index]
        if index in (0,4,5,6):
            step = round(phase) % len(GEOMETRY['phases'])
            phase = step
        angle = phase*tau/len(GEOMETRY['phases'])
        x, y = -RADIUS*sin(angle), RADIUS*cos(angle)
        moving.location = (x,y,0)
        if index in (2,3):
            crank.rotation_euler.z = angle
        if index == 3:
            slider.location.x = x
        if index == 5:
            exhaust.hide_render = step > 51
            exhaust.location.z = .53 + .68*((progress*5) % 1)
            inlet.hide_render = progress < .51
            inlet.location = (2.80 - .38*((progress*4) % 1), -1.12, 0)
            inlet.rotation_euler.z = 2.7
        if index in (0,4,5,6) and step != cached_gas:
            for obj in gas_objects:
                mesh = obj.data
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.meshes.remove(mesh)
            gas_objects.clear()
            face_data = GEOMETRY['phases'][step]
            # The teaching geometry joins the pockets here. Show the exit and
            # outer intake as localized cues, without shading the joined region.
            pocket_paths = [] if index == 5 and step <= 51 else face_data['pockets']
            for number, path in enumerate(pocket_paths):
                highlighted = number == face_data['tracked']
                material = mint if highlighted else blue
                if index == 4 and not highlighted:
                    continue
                gas_objects.append(prism('Section through refrigerant pocket', path, .055, .39, material))
            cached_gas = step
        return phase
    return scene, pose


def measure_pose(scene, graph):
    import math
    from episode_mechanics import position, require_range

    moving = scene.objects.get('Orbit translates without spin')
    if moving is None:
        fan = scene.objects['Outdoor fan']
        rotation = fan.evaluated_get(graph).matrix_world.to_euler()
        return dict(fan_pitch=rotation.y)
    center = position(moving, graph)
    heading = moving.evaluated_get(graph).matrix_world.to_quaternion().angle
    require_range('Orbit radius', center.length, RADIUS - 1e-6, RADIUS + 1e-6)
    require_range('Orbiting scroll does not spin', heading, 0, 1e-6)
    result = dict(orbit_x=center.x, orbit_y=center.y, heading=heading)
    if pin := scene.objects.get('Offset driving pin'):
        offset = position(pin, graph) - center
        require_range('Pin and scroll are coaxial', math.hypot(offset.x, offset.y), 0, 1e-6)
        result['pin_x'] = position(pin, graph).x
    if slider := scene.objects.get('Oldham ring slides on housing X'):
        travel = position(slider, graph)
        require_range('Housing keys move along X', abs(travel.y), 0, 1e-6)
        require_range('Moving keys slide relative to the scroll along Y',
                      abs(travel.x - center.x), 0, 1e-6)
        result.update(slide_x=travel.x, relative_y=travel.y - center.y)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot, count)
    if checker := globals().get('check_mechanics'):
        if checker(scene, pose, count, lambda graph: measure_pose(scene, graph),
                   model=lambda graph: measure_pose(scene, graph), substeps=2):
            return
    scene.render.resolution_percentage = 45 if args.preview else 100
    directory = args.directory / f'shot-{args.shot}'
    directory.mkdir(parents=True, exist_ok=True)
    for frame in range(0, count, 4 if args.preview else 1):
        target = directory / f'{frame:05d}.jpg'
        if not target.is_file():
            pose(frame/30)
            scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
