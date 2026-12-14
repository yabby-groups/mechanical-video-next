"""Original 3D road demonstrations for the differential episode."""
import sys
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

output = Path(sys.argv[sys.argv.index('--') + 1])
output.mkdir(parents=True, exist_ok=True)
FPS = 15


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    return mat


def attach(obj, mat, parent):
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def block(name, loc, size, mat, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.location, obj.scale = name, loc, size
    bevel = obj.modifiers.new('Rounded edges', 'BEVEL')
    bevel.width, bevel.segments = .08, 2
    return attach(obj, mat, parent)


def cylinder(name, loc, radius, width, mat, parent):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=radius, depth=width)
    obj = bpy.context.object
    obj.name, obj.location, obj.rotation_euler.y = name, loc, pi / 2
    return attach(obj, mat, parent)


def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def arc(radius, mat, width, height):
    curve = bpy.data.curves.new('Wheel trace', 'CURVE')
    curve.dimensions, curve.bevel_depth = '3D', width
    curve.bevel_resolution = 2
    path = curve.splines.new('POLY')
    path.points.add(64)
    for i, p in enumerate(path.points):
        a = 1.57 * i / 64
        p.co = (radius * cos(a), radius * sin(a), height, 1)
    obj = bpy.data.objects.new('Wheel trace', curve)
    bpy.context.collection.objects.link(obj)
    curve.materials.append(mat)
    return curve


def animate(obj, name, frame):
    obj.keyframe_insert(data_path=name, frame=frame)


def render(mode, duration):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    asphalt = material('Asphalt', (.09, .12, .16))
    tire = material('Rubber', (.026, .034, .047))
    ice = material('Ice', (.48, .74, .82))
    amber = material('Outer trace', (1, .58, .12))
    metal = material('Machined metal', (.58, .69, .77))
    paint = material('Body paint', (.72, .20, .065))
    glass = material('Cab glass', (.10, .26, .38))
    white = material('Tire marker', (.94, .96, 1))
    red = material('Brake', (.85, .065, .035))
    bend = mode in ('corner', 'scrub', 'exit')
    locked = mode in ('lock', 'scrub')
    brake = mode == 'brake'
    block('Road slab', (4, 3, -.27), (27, 24, .46), asphalt)
    if not bend:
        block('Frozen strip', (-1.42, .5, -.033), (1.9, 6.8, .06), ice)
        for y in range(-4, 10):
            block('Road reference stripe', (3.05, y, -.015), (.13, .50, .03), white)
    root = empty('Car')
    block('Chassis', (0, 1.12, .76), (2.36, 3.75, .22), metal, root)
    block('Cab', (0, 1.62, 1.25), (2.09, 1.52, .77), paint, root)
    block('Windshield', (0, 2.39, 1.35), (1.62, .065, .40), glass, root)
    block('Hood', (0, 2.79, .94), (2.13, .83, .43), paint, root)
    block('Rear tray', (0, -.07, .97), (2.20, 1.66, .15), paint, root)
    block('Cab roof', (0, 1.60, 1.72), (2.12, 1.58, .12), paint, root)
    block('Rear window', (0, .83, 1.36), (1.62, .06, .38), glass, root)
    for side in (-1, 1):
        block('Headlamp', (side * .74, 3.22, 1.02), (.40, .06, .15), white, root)
        block('Rear lamp', (side * .84, -.86, 1.02), (.25, .06, .20), red, root)
    cylinder('Rear drive shaft', (0, 0, .54), .10, 2.9, metal, root)
    cylinder('Differential housing', (0, 0, .54), .31, .59, metal, root)
    if locked:
        cylinder('Engaged coupling illustration', (.42, 0, .54), .22, .40, amber, root)
    hubs = []
    for y in (0, 2.51):
        for side in (-1, 1):
            steering = empty('Steering knuckle', root)
            steering.location = side * 1.40, y, .54
            if bend and y:
                steering.rotation_euler.z = __import__('math').atan2(2.51, 4.8 + side * 1.40)
            wheel = empty('Rolling wheel', steering)
            hubs.append(wheel)
            cylinder('Tire', (0, 0, 0), .54, .39, tire, wheel)
            cylinder('Wheel rim', (side * .204, 0, 0), .31, .034, metal, wheel)
            block('Tread marker', (0, 0, .505), (.38, .17, .072), white, wheel)
            if brake and side < 0 and not y:
                cylinder('Brake disc', (-.23, 0, 0), .388, .034, metal, steering)
                block('Applied brake caliper', (-.30, 0, .36), (.20, .38, .30), red, steering)
    tracks = [arc(r, col, .047, .017) for r, col in ((3.4, ice), (6.2, amber))] if bend else []
    if bend:
        for r in (2.35, 7.25):
            arc(r, metal, .019, -.008)
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.type = 'ORTHO'
    scene.render.engine = 'BLENDER_WORKBENCH'
    shade = scene.display.shading
    shade.light, shade.color_type, shade.studiolight_rotate_z = 'STUDIO', 'MATERIAL', .28
    shade.show_shadows = shade.show_cavity = shade.show_specular_highlight = True
    shade.cavity_type = 'BOTH'
    shade.background_type, shade.background_color = 'WORLD', (.026, .038, .057)
    scene.display.render_aa = '8'
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_end = duration * FPS
    scene.render.image_settings.file_format = 'PNG'
    path = output / mode
    path.mkdir(exist_ok=True)
    scene.render.filepath = str(path / 'frame-')
    for frame in range(1, scene.frame_end + 1):
        t = (frame - 1) / (FPS * (duration - 1))
        p = max(0, min(1, (t - .11) / .8))
        if bend:
            theta = 1.55 * p
            root.location = 4.8 * cos(theta), 4.8 * sin(theta), 0
            root.rotation_euler.z = theta
            for j, track in enumerate(tracks):
                track.bevel_factor_end = p * 1.55 / 1.57
                animate(track, 'bevel_factor_end', frame)
                if locked:
                    track.bevel_depth = .047 + .014 * (1 + sin(j * pi + p * 99))
                    animate(track, 'bevel_depth', frame)
            radii = [3.4, 6.2, (3.4**2 + 2.51**2)**.5, (6.2**2 + 2.51**2)**.5]
            if locked:
                radii[:2] = [4.8, 4.8]
            rotations = [r * theta / .54 for r in radii]
            target, offset, scale = Vector((3.0, 3.0, .05)), Vector((.05, -.38, 17)), 16.0
        else:
            launch = max(0, min(1, (t - .36) / .56))
            travel = 5.4 * launch**1.45 if (locked or brake) else 0
            root.location.y = travel - 1.6
            rotations = [travel/.54] * 4
            if not locked:
                rotations[0] += 19 * min(t, .42) if brake else 26*t
            target = Vector((0, travel*.74 - .48, .45))
            offset = Vector((-5 + 2*p, -7, 6) if brake else (5 - 2*p, -8, 7))
            scale = (7.4 if brake else 8.6) + .7*p
        camera.location = target + offset
        camera.rotation_euler = (-offset).to_track_quat('-Z', 'Y').to_euler()
        camera.data.ortho_scale = scale
        animate(root, 'location', frame)
        animate(root, 'rotation_euler', frame)
        animate(camera, 'location', frame)
        animate(camera, 'rotation_euler', frame)
        animate(camera.data, 'ortho_scale', frame)
        for wheel, rotation in zip(hubs, rotations):
            wheel.rotation_euler.x = -rotation
            animate(wheel, 'rotation_euler', frame)
    bpy.ops.render.render(animation=True)


for task in sys.argv[sys.argv.index('--') + 2:]:
    mode, duration = task.split(':')
    render(mode, int(duration))
