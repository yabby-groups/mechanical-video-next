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
from cinematic import area, finish, render_bevel, render_settings, studio_world, surface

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
    for polygon in mesh.polygons[2 * len(top):]:
        polygon.use_smooth = True
    for edge in mesh.edges:
        a, b = edge.vertices
        edge.use_edge_sharp = (a < count) == (b < count)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    if bevel:
        render_bevel(obj, bevel)
    return obj


def solid(name, kind, location, size, material, bevel=.035):
    if kind == 'disk':
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, location=location)
    else:
        bpy.ops.mesh.primitive_cube_add(size=2, location=location)
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if kind == 'disk':
        for polygon in obj.data.polygons:
            polygon.use_smooth = abs(polygon.normal.z) < .5
    if bevel:
        edges = obj.modifiers.new('Machined edges', 'BEVEL')
        edges.width, edges.segments, edges.limit_method = bevel, 3, 'ANGLE'
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def ring(name, center, outer, inner, height, material, bore=None, *, bevel=0):
    bore = center if bore is None else bore
    z = center[2]
    scale_data = [(center[:2], outer), (bore[:2], inner)]
    sides = 144
    vertices = [(origin[0] + radius*cos(i*tau/sides), origin[1] + radius*sin(i*tau/sides), zz)
                for zz in (z-height/2, z+height/2) for origin, radius in scale_data for i in range(sides)]
    faces = []
    for i in range(sides):
        j = (i+1) % sides
        faces.extend(((j,i,i+sides,j+sides), (i+2*sides,j+2*sides,j+3*sides,i+3*sides),
                      (i,j,j+2*sides,i+2*sides), (j+sides,i+sides,i+3*sides,j+3*sides)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = polygon.index % 4 >= 2
    for edge in mesh.edges:
        a, b = edge.vertices
        edge.use_edge_sharp = a // sides == b // sides
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    if bevel:
        render_bevel(obj, bevel)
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
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 32)
    studio_world(scene, (.065,.094,.13), .55)
    steel = finish('Fixed scroll, cool machined finish', 'aluminium', color=(.47,.59,.68),
                   roughness=.36, grain_mm=(4.5,.70,3.6), mm_per_unit=40,
                   bump_mm=.002, illustrative=True)
    brass = finish('Orbiting scroll, warm machined finish', 'brass', color=(.68,.36,.13),
                   roughness=.42, grain_mm=(4.5,.70,3.6), mm_per_unit=40,
                   bump_mm=.0025, illustrative=True)
    dark = surface('Dark machined housing', (.052,.079,.105), .32, .50)
    bench = surface('Studio cyclorama', (.048,.073,.10), 0, .84)
    enamel = finish('Outdoor case enamel', 'coated_metal', color=(.59,.65,.68),
                    roughness=.35, illustrative=True)
    mint = surface('Traced refrigerant pocket', (.018,.51,.30), 0, .54)
    blue = surface('Other pockets', (.028,.16,.31), 0, .62)
    orange = surface('Discharge marker', (.83,.18,.035), .06, .42)
    mark = surface('Direction marks', (.87,.91,.57), 0, .56)
    guide = surface('Satin teal Oldham ring', (.025,.39,.31), .32, .39)
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.type = 'ORTHO'
    product = index in (0, 6)
    if index != 3:
        solid('Studio surface', 'box', (0,0,-2.76), (200,200,.1), bench, 0)
    area(scene, 'Key strip', (-3,-4,6), (0,0,0), 1270, (5,2.8), (1,.94,.86))
    area(scene, 'Cool rim', (4,3,5), (0,0,0), 1070, (3,5), (.70,.85,1))
    area(scene, 'Visible contact fill', (1,-6,2), (0,0,-.5), 720, (6,4), (.88,.95,1))
    case_x = -5.92
    if product:
        area(scene, 'Outdoor case softbox', (-7,-2,5), (case_x,0,0), 560, (3,4))

    focus = Vector((0,0,0))
    cameras = ((.0,-1.4,11), (.0,-.8,11), (4,-9,1.25), (6,-9,-1.55),
               (.0,-.72,11), (1,-1.5,11), (.0,-1.4,11))
    scales = (13.8,13.4,9.6,9.6,12.5,12.4,13.8)
    moving = anchor('Orbit translates without spin')
    fixed = prism('Fixed wrap', GEOMETRY['wrap'], 0, .62, steel, .022)
    moving_wall = prism('Orbiting wrap', GEOMETRY['wrap'], 0, .62, brass, .022)
    moving_wall.rotation_euler.z, moving_wall.parent = pi, moving
    port = GEOMETRY['port']
    plate = ring('Section background and port projection', (0,0,-.10), 3.72, .15, .2, dark, port, bevel=.027)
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
        outside_root.location = (case_x,0,0)
        outside_root.scale = (.37,.37,.37)
        outside_root.rotation_euler.z = .18
        outside_root.rotation_euler.x = -1.12
        focus.x = -1.82
    if index == 5:
        ring('Discharge aperture overlay', (*port,.462), .187,.158,.017, mark)
        exhaust = solid('Refrigerant flow in the central port', 'disk', (*port,.48),
                        (.105,.105,.14), orange)
        inlet = arrow('Refrigerant supply at the outer edge', mint)
    if index in (1,4,5):
        focus.y = -.11
    if index == 1:
        path = ring('Circular center path', (0,0,.65), RADIUS+.013,RADIUS-.013,.013, mint)
        stationary_mark = arrow('Reference pointing right', mark)
        stationary_mark.location = (-3.03,-1.95,0)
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
        back = ring('Orbiting plate back and pin receiver', (0,0,-.29), 3.38,.17,.40, brass, bevel=.042)
        back.parent = moving
        if index == 3:
            area(scene, 'Light under the orbiting plate', (3,-6,.2), (0,0,-.65),
                 660, (4,3), (.86,.95,1))
            slider = anchor('Oldham ring slides on housing X')
            slider_ring = ring('Oldham ring', (0,0,-.70),2.18,1.92,.24, guide, bevel=.024)
            slider_ring.parent = slider
            for sign in (-1,1):
                lower = solid('Housing key, X slide', 'box', (sign*2.05,0,-.90),
                              (.24,.14,.17), guide)
                upper = solid('Orbiting key, Y slide', 'box', (0,sign*2.05,-.50),
                              (.14,.24,.17), guide)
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
            camera.location.x = case_x + (focus.x - case_x) * reveal
            camera.rotation_euler = (Vector((camera.location.x,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
            camera.data.ortho_scale = 4.02 + (scales[index] - 4.02) * reveal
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
