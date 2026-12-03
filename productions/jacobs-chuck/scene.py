"""Original keyed three-jaw drill chuck and seven observation views."""
import argparse
import json
from math import atan, cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'blender')]
from cinematic import area, finish, render_settings, studio_world
from motion import GEAR_RATIO, JAW_ANGLES, LEAD, OPEN_RADIUS, SLOPE, THICK_RADIUS
from motion import ease, ridge, rotation, shaft_pose, travel
from product_visuals import observe
from story import CUES, SHOTS

primitives = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet' / 'scene.py'))
bevel, block, cylinder, group, pipe, ring, surface = (
    primitives[name] for name in ('bevel', 'block', 'cylinder', 'group', 'pipe', 'ring', 'surface')
)
ROOT = 1.67
THREAD_DEPTH = .144
KEY_AZIMUTH = -pi / 3
NUT_BOTTOM, NUT_TOP = -.51, .61
CAMERA_SIDE = (4.7, -7.2, 4.05)
SECTION = (-.30, 3.65)
NUT_SECTION = (-.37, 3.62)


def wrap(name, vertices, num_levels, sides, finish_material, parent, closed=True):
    stride = sides if closed else sides + 1
    faces = []
    for level in range(num_levels - 1):
        for index in range(sides):
            a = level * stride + index
            b = level * stride + (index + 1) % stride
            faces.append((a, b, b + stride, a + stride))
    part = surface(name, vertices, faces, finish_material, parent)
    return part


def radial_point(radius, angle, height):
    return radius * cos(angle), radius * sin(angle), height


def chuck_body(parent, material, sectional):
    limits = SECTION if sectional else (0, tau)
    profile = ((.54, -2.02), (1.39, -2.02), (1.72, -1.86), (1.75, -.70),
               (1.51, -.52), (1.00, -.46), (1.00, .58), (1.60, .62),
               (1.57, 1.05), (1.16, 1.57), (.68, 1.57), (.50, 1.35), (.50, -1.9))
    part = ring('Spindle body with three inclined bores', profile, material, parent,
                start=limits[0], end=limits[1], sides=96)
    for angle in JAW_ANGLES:
        tool = group('Inclined bore cutter', parent=parent)
        tool.rotation_euler.z = angle
        cutter = block('Bore void', (1.31, 0, 0.), (.72, .63, 4.8), None, tool, edge=0)
        cutter.rotation_euler.y = -atan(SLOPE)
        bpy.context.view_layer.update()
        boolean_cut(part, cutter)
        bpy.data.objects.remove(tool, do_unlink=True)
    if not sectional:
        for angle in (KEY_AZIMUTH, KEY_AZIMUTH + tau / 3, KEY_AZIMUTH - tau / 3):
            holder = group('Key seat cutter', parent=parent)
            holder.rotation_euler.z = angle
            cutter = cylinder('Key seat void', .185, 1.1, 0., None, holder, sides=32, edge=0)
            cutter.rotation_euler.y = pi / 2
            cutter.location = (1.64, 0, 1.17)
            bpy.context.view_layer.update()
            boolean_cut(part, cutter)
            bpy.data.objects.remove(holder, do_unlink=True)
    bevel(part, .019)
    return part


def boolean_cut(part, cutter):
    modifier = part.modifiers.new('Drilled relief', 'BOOLEAN')
    modifier.object = cutter
    modifier.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = part
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def jaw(parent, index, angle, material):
    holder = group(f'Jaw {index + 1}', parent=parent)
    holder.rotation_euler.z = angle
    profile = [(max(1.05 - SLOPE*z, OPEN_RADIUS), z) for z in
               (-1.62, -1.22, -.72, -.22, .29, .79, 1.24, 1.38, 1.74)]
    # The plain nose and threaded back are cut from the same sliding bar.
    exterior = []
    for index_z in range(231):
        z = -1.62 + 3.36 * index_z / 230
        phase = z / LEAD + angle / tau
        threaded = -.51 - .91 < z < .63
        outer = ROOT - SLOPE*z
        if threaded:
            outer -= THREAD_DEPTH * ridge(phase)
        exterior.append((max(outer, OPEN_RADIUS + .065), z))
    contour = profile + list(reversed(exterior))
    count = len(contour)
    vertices = []
    for y in (-.275, -.13, 0., .13, .275):
        vertices.extend((radius - (.58*y*y if i >= len(profile) else 0.), y, z)
                        for i, (radius, z) in enumerate(contour))
    faces = [tuple(reversed(range(count))), tuple(range(4*count, 5*count))]
    for band in range(4):
        faces.extend((band*count+i, band*count+(i+1)%count,
                      (band+1)*count+(i+1)%count, (band+1)*count+i)
                     for i in range(count))
    part = surface(f'Jaw {index + 1} steel and threads', vertices, faces, material, holder)
    bevel(part, .011)
    return holder


def nut_mesh(parent, low, high, material):
    levels, columns = 85, 93
    samples = [(low + (high - low) * i / (columns - 1),
                NUT_BOTTOM + (NUT_TOP - NUT_BOTTOM) * j / (levels - 1))
               for j in range(levels) for i in range(columns)]
    count = len(samples)
    vertices = [radial_point(ROOT - SLOPE*z, angle, z) for angle, z in samples]
    vertices.extend(radial_point(1.995, angle, z) for angle, z in samples)
    faces = []
    for row in range(levels - 1):
        for col in range(columns - 1):
            i = row * columns + col
            faces.append((i + 1, i, i + columns, i + columns + 1))
            faces.append((i + count, i + count + 1, i + count + columns + 1, i + count + columns))
    for row in (0, levels - 1):
        for col in range(columns - 1):
            i = row * columns + col
            faces.append((i, i + 1, i + 1 + count, i + count))
    for col in (0, columns - 1):
        for row in range(levels - 1):
            i = row * columns + col
            faces.append((i, i + columns, i + columns + count, i + count))
    mesh = surface('Split nut helical flanks', vertices, faces, material, parent)
    for face in list(mesh.data.polygons)[:2*(levels-1)*(columns-1)]:
        face.use_smooth = True
    mesh['thread_lead'] = LEAD
    native = [(cos(angle), sin(angle), z, z / LEAD + angle / tau) for angle, z in samples]

    def set_flanks(advance):
        for vertex, (x, y, z, phase) in zip(mesh.data.vertices, native):
            radius = ROOT - SLOPE*z - THREAD_DEPTH*ridge(phase - advance/LEAD) + .005
            vertex.co = (radius*x, radius*y, z)
        mesh.data.update()

    return mesh, set_flanks


def shell(parent, materials):
    body = ring('Knurled steel sleeve', ((2.34, -1.88), (2.47, -1.88), (2.49, -1.54), (2.43, -.93),
               (2.26, -.21), (2.20, .27), (2.16, .42), (2.12, .58), (1.98, .58),
               (1.98, -.46), (2.25, -1.13), (2.35, -1.59)),
               materials['sleeve'], parent)
    bevel(body, .03)
    teeth = []
    grip = []
    for index in range(72):
        angle = index*tau/72
        r = 2.408
        size = (.037, .053, .86)
        part = block('Grip flute', radial_point(r, angle, -.97), size, materials['sleeve'], parent, edge=.007)
        part.rotation_euler = (0, -.22, angle)
        grip.append(part)
    for index in range(36):
        angle = index*tau/36
        part = block('Bevel ring gear tooth', radial_point(2.01, angle, .562), (.32,.108,.142),
                     materials['teeth'], parent, edge=.018)
        part.rotation_euler = (0,.26,angle)
        teeth.append(part)
    return body, grip, teeth


def make_key(parent, materials):
    station = group('Key bearing datum', radial_point(1.87, KEY_AZIMUTH, 1.17), parent)
    station.rotation_euler = (0, pi/2, KEY_AZIMUTH)
    shaft = group('Key shaft', parent=station)
    cylinder('Pilot tip', .147, .52, -.15, materials['steel'], shaft, edge=.017)
    cylinder('Pinion core', .57, .245, .31, materials['sleeve'], shaft, edge=.029)
    for i in range(12):
        angle = tau*i/12
        part = block('Key bevel gear tooth', radial_point(.633, angle, .274),
                     (.18,.122,.217), materials['teeth'], shaft, edge=.018)
        part.rotation_euler = (0,.26,angle)
    cylinder('Key stem', .113, 1.30, 1.02, materials['steel'], shaft, edge=.021)
    bar = cylinder('Sliding crossbar', .103, 2.02, 0, materials['sleeve'], shaft, edge=.042)
    bar.location.z = 1.56
    bar.rotation_euler.y = pi/2
    return station, shaft


def drill_bit(name, radius, material, parent):
    obj = group(name, parent=parent)
    cylinder('Parallel drill shank', radius, 2.12, 2.06, material, obj, edge=.005)
    vertices = []
    levels, steps = 64, 52
    for index_z in range(levels):
        z = 3.085 + 2.52 * index_z / (levels - 1)
        shape = max(.015, min(1., (5.605 - z) / (radius * .63)))
        fade = min(1., (z - 3.085) / .31)
        for i in range(steps):
            angle = tau * i / steps
            flute = abs(sin(angle - 2.64*(z-3.085)))
            thickness = radius * shape * (1. - .48 * fade * max(0., (flute - .52) / .48)**1.5)
            vertices.append(radial_point(thickness, angle, z))
    bit = wrap('Twisted flutes', vertices, levels, steps, material, obj)
    for face in bit.data.polygons:
        face.use_smooth = True
    return obj


def drill_press(root, material):
    ring('Drill press spindle', ((.42,-3.45),(.72,-3.45),(.72,-2.02),(.42,-2.02)), material['steel'], root)
    bevel(block('Drill press cast head', (-1.50,0,-4.14), (5.6,3.85,1.65),
                material['blue'], root, edge=0), .31)
    bevel(block('Drive belt cover', (-1.76,0,-5.18), (7.8,3.89,.77),
                material['sleeve'], root, edge=0), .26)
    pipe('Feed lever', [(-2.65,1.42,-4.18),(-3.5,2.45,-3.40),(-4.18,3.15,-2.71)],
         .11, material['steel'], root)
    ring('Drill press vertical column', ((.49,-4.15),(.62,-4.15),(.62,5.4),(.49,5.4)),
         material['steel'], group('Column datum', (-4.16, .42, 0), root))
    bevel(block('Switch base', (-.15,-1.97,-4.17), (.96,.14,.82),
                material['sleeve'], root, edge=0), .08)
    block('Stop switch', (.09,-2.07,-4.17), (.25,.16,.39), material['red'], root, edge=.04)


def build(index):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 16)
    scene.eevee.shadow_ray_count = 2
    scene.render.fps = 30
    studio_world(scene, (.115,.16,.24), .49)
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.10,.16,.22,1)
    materials = {
        'steel': finish('Satin machined steel', 'steel', color=(.42,.49,.53), roughness=.30),
        'sleeve': finish('Black oxide steel', 'steel', color=(.11,.14,.18), roughness=.38),
        'teeth': finish('Tool steel tooth crowns', 'steel', color=(.36,.43,.49), roughness=.29),
        'blue': finish('Cast machine enamel', 'abs', color=(.037,.17,.24), roughness=.36),
        'red': finish('Stop switch', 'abs', color=(.60,.055,.035), roughness=.38),
        'amber': finish('Highlighted split nut', 'brass', color=(.65,.30,.088), roughness=.33),
        'jade': finish('Turquoise jaw', 'steel', color=(.12,.58,.59), roughness=.34),
        'silver': finish('Silver jaw', 'steel', color=(.55,.63,.69), roughness=.34),
        'orchid': finish('Violet jaw', 'steel', color=(.46,.31,.61), roughness=.34),
        'white': finish('Centre datum', 'abs', color=(.77,.9,1), roughness=.4),
    }
    for name, loc, power, size, color in [
        ('Warm overhead softbox', (0,-2.5,8), 1880, 7., (1,.91,.79)),
        ('Steel edge strip', (-4,3,6), 2140, 5., (.66,.82,1)),
        ('Broad front fill', (6,-5,2), 1160, 6.8, (.76,.86,1)),
        ('Rear rim', (0,4,-4), 1060, 5.6, (.62,.84,1)),
    ]:
        area(scene, name, loc, (0,0,0), power, (size, size*.72), color)

    # A stable spindle axis and its three guides are shared by every mechanism view.
    shot = SHOTS[index][0]
    exterior = shot in ('close', 'reveal')
    root = group('Fixed spindle axis')
    root.rotation_euler.y = pi
    housing = chuck_body(root, materials['steel'], shot not in ('close','reveal','diameters'))
    housing.hide_render = shot == 'phase'
    sleeve = group('Sleeve and bevel ring', parent=root)
    body_shell, grip, teeth = shell(sleeve, materials) if exterior else (None, [], [])
    key_station, key = make_key(root, materials) if exterior else (None, None)
    nut_datum = group('Split nut angular datum', parent=root)
    nut_parent = group('Fixed sectional window', parent=root)
    nut, set_flanks = nut_mesh(nut_parent, *NUT_SECTION, materials['amber'])
    nut_other, set_other = nut_mesh(nut_parent, NUT_SECTION[1]+.025, NUT_SECTION[0]+tau-.025,
                                    materials['amber'])
    jaws = [jaw(root, i, angle, mat) for i, (angle, mat) in
            enumerate(zip(JAW_ANGLES, (materials['jade'], materials['silver'], materials['orchid'])))]

    thick = drill_bit('Larger drill', THICK_RADIUS, materials['teeth'], root)
    thin_radius, _ = shaft_pose('answer', 0)
    thin = drill_bit('Smaller drill', thin_radius, materials['teeth'], root)
    if shot in ('close','reveal'):
        drill_press(root, materials)

    axis = None
    if shot == 'diameters':
        # The front datum is attached to the fixed spindle reference.
        axis = cylinder('Centre overlay', .036, .038, 6.1, materials['white'], root, edge=0)
    guide_lines = []
    if shot == 'guide':
        for angle in JAW_ANGLES:
            guide_lines.append(pipe('Inclined travel datum', [
                radial_point(.825 + SLOPE*(2.56-z), angle, z) for z in (1.48, 2.67)
            ], .019, materials['white'], root))

    camera = bpy.data.objects.new('Observation camera', bpy.data.cameras.new('Observation camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera

    def aim(local_anchor, local_direction, distance, focal=47, screen=(.51,.57)):
        observe(camera, (-local_anchor[0], local_anchor[1], -local_anchor[2]),
                (-local_direction[0], local_direction[1], -local_direction[2]), distance,
                focal, screen=screen)

    def pose(seconds):
        advance = travel(CUES[shot], seconds)
        angle = rotation(advance)
        sleeve.rotation_euler.z = nut_datum.rotation_euler.z = angle
        if key:
            key.rotation_euler.z = angle*GEAR_RATIO
            key_station.location = radial_point(1.87 + 2.5*ease(seconds, 4.5, 5.8)
                                                if shot == 'reveal' else 1.87, KEY_AZIMUTH, 1.17)
        width, lift = shaft_pose(shot, seconds)
        smaller = width < .4
        thick.hide_render = smaller or shot == 'phase'
        thin.hide_render = not smaller or shot == 'phase'
        thick.location.z = thin.location.z = lift
        separation = ease(seconds, 5.05, 7.2) if shot == 'reveal' else 0.
        phase_spread = .57 * ease(seconds, .25, 3.15) * (1. - ease(seconds, 9.45, 11.9)) if shot == 'phase' else 0.
        nut_parent.location.z = -2.35 * phase_spread / .57
        thin.hide_render = not smaller or (shot == 'phase' and seconds < 11.83)
        sleeve.location.z = 5.5 * separation
        sleeve.location.x = 3.7 * ease(seconds, 6.0, 7.2) if shot == 'reveal' else 0.
        for part, phase in zip(jaws, JAW_ANGLES):
            part.location = radial_point(-SLOPE*advance + phase_spread, phase, advance)
        show_nut = not exterior or separation > .04
        nut.hide_render = not show_nut
        nut_other.hide_render = not show_nut or shot not in ('reveal','phase')
        if show_nut or exterior:
            set_flanks(advance)
            if not nut_other.hide_render:
                set_other(advance)

        if shot == 'close':
            push = ease(seconds, .0, 2.9)
            aim((0, .0, .16+.88*push), (3.85, -6.8+2.0*push, 4.10+1.6*push),
                17.1-3.60*push, 47, screen=(.52,.57))
        elif shot == 'reveal':
            aim((.08+1.02*separation,0,1.04+.33*separation), (3.85,-4.8,5.7-1.80*separation),
                13.5+1.65*separation, 45)
        elif shot == 'thread':
            push = ease(seconds, .20, 3.45)
            aim((.85+.07*push,.02,.65-.29*push), (5.4,-7.6,4.25+2.0*push), 12.6-1.7*push, 50)
        elif shot == 'guide':
            turn = ease(seconds, .2, 4.6)
            aim((.18,0,1.17), (4.2,-7.1,2.8+.9*turn), 13.0-.76*turn, 50)
        elif shot == 'diameters':
            aim((0,0,2.18), (.0,-.001,1.), 11.25, 50, screen=(.52,.57))
        elif shot == 'phase':
            turn = ease(seconds, 3.2, 6.5)
            aim((0.,0.,.50-1.04*phase_spread), (5.35-.45*turn,-7.0+3.35*turn,4.3+.1*turn),
                13.1 + .92*turn, 49)
        else:
            aim((.22,0,.95), CAMERA_SIDE, 12.0, 49)
        bpy.context.view_layer.update()

    def measure(graph):
        return {'sleeve': sleeve.evaluated_get(graph).rotation_euler.z}

    pose(0)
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
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    if args.preview:
        scene.eevee.taa_render_samples = 6
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True)
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        if path.exists():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
