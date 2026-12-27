"""Exploratory cutaway of a round billet feeding across an axially held plug."""

import argparse
import json
from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, camera, render_settings, studio_world, surface


SECTIONS = 110
SIDES = 38
CUT_CENTER = radians(90)
CUT_HALF_WIDTH = radians(61)
FEED_ANGLE = radians(8)
ROLL_CENTRE = 1.70
ROLL_PROFILE = [(-1.85, .63), (-1.66, .71), (0, 1.03), (1.55, .77), (1.76, .68)]
PLUG_PROFILE = [(-.10, .015), (0, .072), (.28, .19), (.70, .34), (1.20, .44),
                (1.55, .44), (1.79, .40), (1.90, .33)]
OUTER_PROFILE = [(-2, .74), (-.65, .70), (0, .67), (.50, .69), (1.60, .75), (2, .75)]
CAVITY_PROFILE = [(-.45, 0), (-.11, .032), (0, .083), (.28, .20), (.70, .35),
                  (1.20, .45), (1.55, .45), (2, .45)]


def radius(profile, x):
    if x <= profile[0][0]:
        return profile[0][1]
    for (a, low), (b, high) in zip(profile, profile[1:]):
        if x <= b:
            return low + (high - low) * ((x - a) / (b - a))
    return profile[-1][1]


def circular_point(x, r, angle):
    return (x, r * cos(angle), r * sin(angle))


def observation_window(x):
    opening = radius([(-2.5, 0), (-1.94, 1), (2.04, 1), (3.05, 0)], x)
    half_width = CUT_HALF_WIDTH * opening
    return CUT_CENTER + half_width, CUT_CENTER + tau - half_width


def mesh_object(name, points, faces, materials):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for material in materials:
        mesh.materials.append(material)
    return obj


def lathe(name, profile, material):
    steps = 48
    points = [circular_point(x, r, angle * tau / steps)
              for x, r in profile for angle in range(steps)]
    faces = []
    for i in range(len(profile) - 1):
        for j in range(steps):
            k = (j + 1) % steps
            faces.append((i * steps + j, i * steps + k, (i + 1) * steps + k, (i + 1) * steps + j))
    sides = len(faces)
    faces.extend([tuple(reversed(range(steps))), tuple(range(len(points) - steps, len(points)))])
    obj = mesh_object(name, points, faces, [material])
    for face in obj.data.polygons[:sides]:
        face.use_smooth = True
    return obj


def billet_bounds(progress):
    front = -2.45 + 7.9 * progress
    # Map a reference volume through the changing section for a qualitative study.
    target_area_integral = 4.95 * OUTER_PROFILE[0][1] ** 2
    low, high = front - 8.0, front
    for _ in range(20):
        back = (low + high) / 2
        dx = (front - back) / 90
        volume = dx * sum(radius(OUTER_PROFILE, back + (k + .5) * dx) ** 2
                          - radius(CAVITY_PROFILE, back + (k + .5) * dx) ** 2 for k in range(90))
        if volume > target_area_integral:
            low = back
        else:
            high = back
    return (low + high) / 2, front


def billet_points(back, front):
    points = []
    for i in range(SECTIONS + 1):
        x = back + (front - back) * i / SECTIONS
        start, end = observation_window(x)
        for profile in (OUTER_PROFILE, CAVITY_PROFILE):
            r = radius(profile, x)
            points.extend(circular_point(x, r, start + (end - start) * t / SIDES) for t in range(SIDES + 1))
    return points


def build_billet(skin, bore, section):
    row = SIDES + 1

    def at(i, inner, angle):
        return (i * 2 + inner) * row + angle

    faces, indices = [], []
    for i in range(SECTIONS):
        for d in range(SIDES):
            outside = (at(i, 0, d), at(i, 0, d + 1), at(i + 1, 0, d + 1), at(i + 1, 0, d))
            inside = (at(i, 1, d), at(i + 1, 1, d), at(i + 1, 1, d + 1), at(i, 1, d + 1))
            faces.extend((outside, inside))
            indices.extend((0, 1))
        left = (at(i, 0, 0), at(i + 1, 0, 0), at(i + 1, 1, 0), at(i, 1, 0))
        right = (at(i, 1, SIDES), at(i + 1, 1, SIDES), at(i + 1, 0, SIDES), at(i, 0, SIDES))
        faces.extend((left, right))
        indices.extend((2, 2))
    for i in (0, SECTIONS):
        for d in range(SIDES):
            cap = (at(i, 0, d), at(i, 0, d + 1), at(i, 1, d + 1), at(i, 1, d))
            faces.append(cap if i == SECTIONS else tuple(reversed(cap)))
            indices.append(2)
    billet = mesh_object("Moving billet with an observation cut", billet_points(*billet_bounds(0)),
                         faces, [skin, bore, section])
    for face, index in zip(billet.data.polygons, indices):
        face.material_index = index
        face.use_smooth = index != 2
    return billet


def rail(name, location, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Soft machined edges", "BEVEL")
    bevel.width = .07
    bevel.segments = 2
    return obj


def build():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    studio_world(scene, (.065, .085, .12), .34)
    steel = surface("Blue-grey roll steel", (.105, .19, .23), .72, .30, grain=(18, 18, 18), bump=.14)
    grip = surface("Roll track", (.32, .50, .54), .64, .27)
    skin = surface("Hot mill scale", (.37, .063, .015), .14, .49, grain=(14, 14, 14),
                   grain_colors=((.21, .036, .014), (.79, .19, .042)), bump=.12)
    bore = surface("Interior of hollow bloom", (.24, .045, .012), .2, .44)
    section = surface("Cut face of the heated billet", (.90, .235, .044), .12, .4)
    section_shader = section.node_tree.nodes.get("Principled BSDF")
    section_shader.inputs['Emission Color'].default_value = (.82, .086, .005, 1)
    section_shader.inputs['Emission Strength'].default_value = .37
    plug_material = surface("Piercing tool", (.64, .38, .11), .61, .32)
    floor = surface("Mill bed", (.036, .056, .08), .18, .68)
    marker = surface("Surface witness marks", (.97, .77, .44), .03, .35)

    roll_objects = []
    for sign in (-1, 1):
        roll = lathe(f"Skew roll {sign:+}", ROLL_PROFILE, steel)
        axis = Vector((cos(FEED_ANGLE), 0, sign * sin(FEED_ANGLE)))
        skew = Vector((1, 0, 0)).rotation_difference(axis)
        roll.location = (0, sign * ROLL_CENTRE, 0)
        roll.rotation_mode = "QUATERNION"
        stripe_points = [circular_point(x, r + .012, a)
                         for x, r in ROLL_PROFILE for a in (-.055, .055)]
        stripes = mesh_object("Visible roll rotation witness", stripe_points,
                              [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(ROLL_PROFILE)-1)], [grip])
        stripes.parent = roll
        roll_objects.append((roll, skew))

    lathe("Piercing plug held at a fixed axial location", PLUG_PROFILE, plug_material)
    lathe("Downstream plug support bar", [(1.90, .16), (6.45, .16)], steel)
    billet = build_billet(skin, bore, section)
    markers = [mesh_object(f"Witness mark {i+1}", [(0, 0, 0)] * 4, [(0, 1, 2, 3)], [marker])
               for i in range(3)]
    rail("Mill bed", (0, 0, -1.56), (22, 10, .25), floor)
    rail("Entry datum", (-2.5, 0, -1.41), (.037, 7, .016), grip)
    rail("Roll bite datum", (0, 0, -1.40), (.045, 7, .028), grip)
    rail("Exit datum", (2.6, 0, -1.41), (.037, 7, .016), grip)
    camera(scene, "Fixed axial-position comparison", [(1, (8, -9, 11.5), (-.36, 0, -.16))], ortho=13.9)
    area(scene, "Furnace side", (-5, -1, 7), (0, 0, 0), 1500, (6, 5), (1, .76, .54))
    area(scene, "Cool backlight", (2, 5, 6), (0, 0, 0), 2100, (5, 4), (.53, .81, 1))
    area(scene, "Plug and bore edge", (7, -4, 4), (1, 0, 0), 1150, (4, 3), (1, .87, .72))

    def pose(progress):
        back, front = billet_bounds(progress)
        for vertex, position in zip(billet.data.vertices, billet_points(back, front)):
            vertex.co = position
        billet.data.update()
        for roll, skew in roll_objects:
            roll.rotation_quaternion = skew @ Quaternion((1, 0, 0), tau * (3.6 * progress + .1))
        for i, mark in enumerate(markers):
            centre = front - .50 - i * .84
            theta = CUT_CENTER + ((.28 + i * .74 - tau * 4.9 * progress) % tau)
            start, end = observation_window(centre)
            mark.hide_render = not start + .07 < theta < end - .07
            for vertex, (x, angle) in zip(mark.data.vertices, [(-.2, -.045), (.2, -.045), (.2, .045), (-.2, .045)]):
                x += centre
                vertex.co = circular_point(x, radius(OUTER_PROFILE, x) + .009, theta + angle)
            mark.data.update()

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build()
    width, height, samples = (768, 432, 5) if args.preview else (1920, 1080, 24)
    render_settings(scene, "CYCLES", width, height, samples)
    scene.cycles.device = "CPU"
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True, exist_ok=True)
    frames = [args.sample_frame] if args.sample_frame is not None else range(0, count, 5 if args.preview else 1)
    for frame in frames:
        output = directory / f"{frame:05d}.jpg"
        if not output.exists():
            pose(frame / max(count-1, 1))
            scene.render.filepath = str(output)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
