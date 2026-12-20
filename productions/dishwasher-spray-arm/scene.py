"""Bosch 00744883 lower spray arm and its kinematic water explanation."""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector, Matrix

from cinematic import area, assign, render_settings, studio_world, surface

FPS = 30
RADIUS = 2.47
PIVOT = Vector((0, 0, .46))
FEED_START = 3.70
REACTION_FRAMES = 402
HANDLE_CONTACT_ANGLE = .350
# Stations are normalized to the photographed outline, not measured dimensions.
STATIONS = (
    (-2.47, .16, .113), (-2.40, .144, .16), (-2.10, .065, .185),
    (-1.75, .005, .216), (-1.35, -.038, .235), (-.88, -.058, .251),
    (-.23, -.027, .267), (.23, .027, .267), (.88, .058, .251),
    (1.35, .038, .235), (1.75, -.005, .216), (2.10, -.065, .185),
    (2.40, -.144, .16), (2.47, -.16, .113),
)
WASH_PORTS = (
    (-1.90, -.059), (-1.47, -.128), (-1.23, -.15), (-.99, -.162),
    (-.50, -.134), (.75, -.005), (1.64, -.062), (2.10, -.133),
)
# Tangential components are explanatory. This is not a measurement of spray angle.
DRIVE_PORTS = (
    ((-2.383, .265, .104), (-.12, .98, .09)),
    ((2.383, -.265, .104), (.12, -.98, .09)),
)


def smooth(start, end, t):
    u = min(1, max(0, (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


def mesh(name, points, faces, material, *, parent=None, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    assign(obj, material)
    if bevel:
        modifier = obj.modifiers.new("Soft molded edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
    return obj


def tube(name, points, radius, material, parent=None, resolution=5):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 1
    data.bevel_depth = radius
    data.bevel_resolution = resolution
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, xyz in zip(spline.points, points, strict=True):
        point.co = (*xyz, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    assign(obj, material)
    return obj


def revolved(name, profile, material, location=(0, 0, 0), parent=None, steps=48):
    vertices = [(r * math.cos(i * math.tau / steps), r * math.sin(i * math.tau / steps), z)
                for r, z in profile for i in range(steps)]
    faces = []
    for k in range(len(profile) - 1):
        for i in range(steps):
            j = (i + 1) % steps
            a, b = k * steps, (k + 1) * steps
            faces.append((a + i, a + j, b + j, b + i))
    obj = mesh(name, vertices, faces, material, parent=parent)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    obj.location = location
    return obj


def surface_of_arm(name, rings, material, parent):
    points = [(x, y + width * edge, z) for x, y, width in STATIONS for edge, z in rings]
    side_count = len(rings)
    faces = [tuple(reversed(range(side_count)))]
    for i in range(len(STATIONS) - 1):
        a = i * side_count
        b = a + side_count
        for j in range(side_count):
            k = (j + 1) % side_count
            faces.append((a + j, b + j, b + k, a + k))
    faces.append(tuple(range(len(points) - side_count, len(points))))
    return mesh(name, points, faces, material, parent=parent, bevel=.020)


def cube(name, center, dims, material, bevel=.06, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    for vertex in obj.data.vertices:
        for axis, length in enumerate(dims):
            vertex.co[axis] *= length
    modifier = obj.modifiers.new("Rounded edges", "BEVEL")
    modifier.width, modifier.segments = bevel, 4
    obj.modifiers.new("Panel normals", "WEIGHTED_NORMAL")
    obj.parent = parent
    assign(obj, material)
    return obj


def emission(name, color, strength):
    mat = surface(name, color, .13, .24)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = strength
    return mat


def perforation(name, origin, direction, radius, length, plastic, dark, arm):
    nozzle = revolved(name, [(radius * 1.40, -length), (radius * 1.35, .002),
                             (radius, .017), (radius * .74, .012), (radius * .65, -.012)],
                      plastic, origin, arm, 20)
    nozzle.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()
    bottom = revolved(name + " outlet", [(radius * .67, -.008), (.0001, -.008)],
                      dark, origin, arm, 20)
    bottom.rotation_euler = nozzle.rotation_euler
    return nozzle


def load_rack(steel, porcelain, teal, orange, cookware, is_test):
    rack = bpy.data.objects.new("Lower dish basket", None)
    bpy.context.scene.collection.objects.link(rack)
    z = 1.35
    for x in (-2.49, 2.49):
        tube("Basket side loop", [(x, -2.23, z + .42), (x, -2.30, z + .18),
                                  (x, -2.22, z), (x, 2.16, z), (x, 2.25, z + .40)],
             .034, steel, rack)
    for index in range(10):
        y = -2.19 + index * .47
        tube("Bottom crosswire", [(-2.48, y, z + .18), (-2.36, y, z),
                                  (2.36, y, z), (2.48, y, z + .18)], .025, steel, rack)
    for index in range(10):
        x = -2.30 + index * .51
        tube("Basket floor wire", [(x, -2.16, z + .019), (x, 2.10, z + .019)],
             .024, steel, rack)
    for x in (-1.91, -1.19, -.47, 1.22, 1.82):
        for y in (.14, .84, 1.54):
            tube("Plate tine", [(x, y, z), (x, y + .10, z + .49)], .026, steel, rack)
    plate_profile = ((.001, 0), (.32, 0), (.62, .02), (.78, .085), (.83, .12),
                     (.83, .139), (.78, .15), (.61, .087), (.32, .050), (.001, .050))
    for x, y, tilt in ((-1.52, .49, 1.15), (-.66, 1.08, 1.14), (.30, 1.70, 1.30)):
        plate = revolved("Ivory dinner plate", plate_profile, porcelain, (x, y, 1.93), rack)
        plate.rotation_euler = (tilt, .06, -.24)
    bowl_profile = ((.001, 0), (.29, 0), (.41, .03), (.55, .15), (.65, .34),
                    (.66, .41), (.63, .44), (.60, .40), (.59, .34),
                    (.50, .17), (.36, .075), (.001, .069))
    bowl = revolved("Celadon bowl facing the water", bowl_profile, teal, (1.05, -.56, 1.90), rack)
    bowl.rotation_euler = (math.pi - .30, .13, -.29)
    if is_test:
        pan = bpy.data.objects.new("Pan and handle test load", None)
        bpy.context.scene.collection.objects.link(pan)
        pan.parent = rack
        pan.location = (1.89, .92, 1.80)
        pan.rotation_euler = (0, 1.35, 0)
        profile = ((.001, 0), (.47, 0), (.71, .013), (.74, .10), (.74, .17),
                   (.70, .17), (.66, .064), (.45, .046), (.001, .046))
        revolved("Pan body", profile, cookware, parent=pan)
        grip = cube("Handle protruding through the dish basket", (1.08, 0, .08),
                    (.77, .17, .16), orange, .06, pan)
        return pan, grip
    return None, None


def create_scene(shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    studio_world(scene, (.24, .36, .48), .44)
    plastic = surface("Bosch gray molded spray arm", (.17, .22, .25), .07, .36)
    seam = surface("Polymer seam", (.10, .13, .16), .08, .31)
    dark = surface("Recessed inlets", (.011, .018, .025), .20, .35)
    steel = surface("Basket wire", (.29, .37, .41), .68, .26)
    tub = surface("Brushed stainless liner", (.13, .19, .24), .63, .33,
                  grain=(15, 300, 20), bump=.11, anisotropy=.42)
    core_floor = surface("Diffuse steel under the diagram", (.055, .087, .112), .15, .56)
    porcelain = surface("Warm porcelain glaze", (.85, .78, .64), .06, .24)
    teal = surface("Celadon glaze", (.065, .37, .32), .12, .26)
    orange = surface("Terracotta silicone", (.64, .17, .052), .09, .43)
    cookware = surface("Pan enamel", (.114, .17, .19), .48, .28)
    water = emission("Illuminated water threads", (.12, .65, .87), .50)
    drive = emission("Drive jets picked out in pale amber", (.95, .36, .055), 1.1)
    guide = emission("Rotation markers", (.24, .62, .76), .30)

    cube("Stainless sump floor", (0, 0, -.185), (6.10, 5.60, .26), core_floor if shot == 2 else tub, .23)
    if shot != 2:
        cube("Tub rear wall", (0, 2.76, 1.65), (6.10, .12, 3.6), tub, .10)
        cube("Tub left wall", (-3.01, .12, 1.65), (.12, 5.30, 3.6), tub, .10)
        cube("Dishwasher door lip", (0, -2.69, -.09), (6, .24, .23), steel, .08)
    filter_x, filter_y = -.79, -.83
    revolved("Sump strainer ring", [(.61, -.05), (.61, .011), (.54, .048),
                                  (.46, .048), (.44, .008), (.001, .008)],
             steel, (filter_x, filter_y, 0))
    for index in range(-8, 9):
        u = index * .054
        end = math.sqrt(.44 ** 2 - u ** 2)
        tube("Strainer grate", [(filter_x + u, filter_y - end, .031),
                                (filter_x + u, filter_y + end, .031)], .008, dark,
             resolution=1)

    mount = revolved("Fixed center supply", [(.33, -.05), (.33, .09), (.28, .16),
                                           (.24, .20), (.20, .33), (.13, .36),
                                           (.11, .31), (.11, -.05)], seam)
    arm = bpy.data.objects.new("Lower spray arm", None)
    scene.collection.objects.link(arm)
    arm.location = PIVOT
    surface_of_arm("Spray arm gray top shell", ((-1, 0), (-.92, .105), (-.70, .155),
                                               (.70, .155), (.92, .105), (1, 0)),
                   plastic, arm)
    surface_of_arm("Spray arm joined bottom shell", ((-1, .005), (-.95, -.047), (-.75, -.089),
                                                     (.75, -.089), (.95, -.047), (1, .005)),
                   seam, arm)
    revolved("Round axle boss", [(.36, -.122), (.365, .119), (.335, .159), (.30, .173),
                                (.265, .184), (.001, .184)], plastic, parent=arm)
    revolved("Hollow pivot stem", [(.193, -.09), (.184, -.185), (.139, -.227),
                                  (.103, -.227), (.103, -.08)], plastic, parent=arm)
    nozzles = []
    for x, y in WASH_PORTS:
        direction = (.08 * x, -.18 if y < -.10 else .14, 1)
        origin = (x, y, .151)
        nozzle = perforation("Upward wash nozzle", origin, direction, .032, .014, plastic, dark, arm)
        nozzles.append((nozzle, Vector(direction).normalized(), False))
    for origin, direction in DRIVE_PORTS:
        nozzle = perforation("End drive nozzle", origin, direction, .044, .029, plastic, dark, arm)
        nozzles.append((nozzle, Vector(direction).normalized(), True))

    pan, grip = load_rack(steel, porcelain, teal, orange, cookware, shot == 4) if shot in (0, 3, 4) else (None, None)
    streams = []
    for index, (nozzle, direction, is_drive) in enumerate(nozzles):
        if shot == 4:
            break
        material = drive if is_drive and shot == 2 else water
        stream = tube("Moving water jet", [(0, 0, 0)] * 14,
                      .036 if is_drive and shot == 2 else .017, material, resolution=2)
        drops = []
        for k in range(6):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
            drop = bpy.context.object
            drop.name = "Separated water drop"
            drop.scale = (.021, .021, .04)
            if is_drive and shot == 2:
                drop.scale *= 1.32
            assign(drop, material)
            drops.append(drop)
        streams.append((nozzle, direction, is_drive, stream, drops, index))

    feed = None
    if shot == 1:
        feed = tube("Center inlet, water direction schematic",
                    [(0, 0, -.008), (0, 0, .58)], .061, water)
    markers = []
    if shot in (2, 4):
        for i in range(52):
            angle = math.tau * i / 52
            r = RADIUS + .13
            p0 = (r * math.cos(angle - .021), r * math.sin(angle - .021), .48)
            p1 = (r * math.cos(angle + .021), r * math.sin(angle + .021), .48)
            markers.append(tube("Swept circle guide", [p0, p1], .012,
                                guide if shot == 2 else orange, resolution=1))

    area(scene, "Lid panorama", (-.7, -.6, 6.2), (0, 0, .3), 600, (4.7, 3.2), (.82, .94, 1))
    area(scene, "Warm porcelain bounce", (3.6, -.5, 3.4), (0, 0, 1), 335, (3.1, 2.1), (1, .78, .60))
    area(scene, "Specular strip", (0, 3.2, 3.6), (0, 0, 1), 460, (4.1, 1.45), (.48, .74, 1))
    area(scene, "Door opening", (0, -4.5, 2.0), (0, 0, .95), 250, (3.7, 1.85))
    data = bpy.data.cameras.new("Observation camera")
    camera = bpy.data.objects.new("Observation camera", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    data.type = "ORTHO"
    return scene, (arm, mount, streams, feed, markers, pan, grip, camera)


def angle_at(shot, t):
    if shot == 0:
        return -.40 + 2.76 * t
    if shot == 1:
        u = max(0, t - FEED_START - .05)
        return -.25 + 2.4 * (u - .43 * (1 - math.exp(-u / .43)))
    if shot == 2:
        u = max(0, t - .52)
        return -.16 + .40 * (u - .43 * (1 - math.exp(-u / .43)))
    if shot == 3:
        return angle_at(2, REACTION_FRAMES / FPS) + .40 * t + 2.36 * max(0, t - .45) ** 2 / (max(0, t - .45) + .8)
    return -.37 + (HANDLE_CONTACT_ANGLE + .37) * smooth(1.75, 4.33, t) + 5.35 * smooth(6.85, 8.75, t)


def water_pose(shot, t, streams):
    starts = {0: -2, 1: FEED_START, 2: .46, 3: -2}
    supplied_for = t - starts[shot]
    for nozzle, direction, is_drive, stream, drops, index in streams:
        duration = .255 if is_drive else .244 + abs(nozzle.location.x) * .025
        extent = max(0, min(duration, supplied_for))
        stream.hide_render = extent <= .007
        speed = (4.0 if shot == 2 else 3.1) if is_drive else 5.9
        if not is_drive and shot in (0, 3):
            speed = 4.55
        direction = direction * speed

        def parcel(age):
            emitted_at = t - age
            angle = (angle_at(2, REACTION_FRAMES / FPS + emitted_at)
                     if shot == 3 and emitted_at < 0 else angle_at(shot, emitted_at))
            rot = Matrix.Rotation(angle, 3, "Z")
            return PIVOT + rot @ (nozzle.location + direction * age) + Vector((0, 0, -2.5 * age ** 2))

        for j, point in enumerate(stream.data.splines[0].points):
            fraction = j / 13
            position = parcel(extent * (.04 + .73 * fraction))
            point.co = (*position, 1)
            point.radius = 1.11 - .73 * fraction + .10 * math.sin(j * 2.2 - t * 23 + index)
        for k, drop in enumerate(drops):
            age = duration * (.61 + .39 * ((k / 6 + 7.1 * t + index * .381) % 1))
            drop.hide_render = age > extent
            drop.location = parcel(age)
            drop.rotation_euler = (parcel(age + .003) - drop.location).to_track_quat("Z", "Y").to_euler()


def pose(scene, assembly, shot, seconds):
    arm, mount, streams, feed, markers, pan, grip, camera = assembly
    t = seconds
    arm.rotation_euler.z = angle_at(shot, t)
    if shot == 1:
        arm.location.z = PIVOT.z + .66 * (1 - smooth(1.50, 3.38, t))
    if streams:
        water_pose(shot, t, streams)
    if feed is not None:
        feed.hide_render = not (FEED_START <= t <= 5.6)
        # The vertical cue shares the arm and mount axis.
        feed.location = (0, 0, 0)
    if shot == 2:
        for marker in markers:
            marker.hide_render = t < 1.15
    if pan is not None:
        progress = smooth(5.85, 6.75, t)
        pan.location.z = 1.80 + .29 * progress
        pan.rotation_euler.y = 1.35 - .45 * progress
        pan.location.x = 1.89 + .15 * progress
        for marker in markers:
            marker.hide_render = t < .65
    if shot == 0:
        p = smooth(0, 3.9, t)
        location, target, scale = (4.15 - p, -7.8, 2.42 + .86 * p), (0, .16, 1.13), 6.95 - .65 * p
    elif shot == 1:
        p = smooth(0, 5.4, t)
        location, target, scale = (3.7 - 1.8 * p, -6.7, 3.1 + p), (0, 0, .79), 6.35 - .47 * p
    elif shot == 2:
        p = smooth(0, 7.3, t)
        location, target, scale = (.01, -.001, 8), (0, 0, .4), 8.95 + .45 * p
    elif shot == 3:
        p = smooth(0, 5.3, t)
        location, target, scale = (-3.9 + .8 * p, -6.1, 4.3 - 1.15 * p), (0, .05, 1.09), 6.25
    else:
        p = smooth(2.7, 4.15, t)
        location, target, scale = (3.2 - 1.2 * p, -7.5, 5.4 - .9 * p), (.23 + .45 * p, .22, 1.00), 6.31 - 1.16 * p
    camera.location = location
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    if shot == 2:
        camera.rotation_mode = "QUATERNION"
        camera.rotation_quaternion = (1, 0, 0, 0)
    camera.data.ortho_scale = scale


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, assembly = create_scene(args.shot)
    width, height, samples = (768, 432, 10) if args.preview else (1920, 1080, 16)
    render_settings(scene, "BLENDER_EEVEE", width, height, samples)

    if "check_mechanics" in globals() and check_mechanics(
        scene, lambda seconds: pose(scene, assembly, args.shot, seconds), count,
        lambda graph: {}, model=lambda graph: None,
    ):
        return

    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    frames = [args.sample_frame] if args.sample_frame is not None else range(0, count, 3 if args.preview else 1)
    for frame in frames:
        path = folder / f"{frame:05d}.jpg"
        if not path.exists():
            pose(scene, assembly, args.shot, frame / FPS)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
