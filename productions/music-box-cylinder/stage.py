"""Shared Blender stage for the two films in the emotion study."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area as rectangle_light, render_settings, studio_world, surface


def area(scene, name, location, target, power, size, color):
    return rectangle_light(scene, name, location, target, power, (size, size), color)


def material(name, color, metallic=0, roughness=.42, emission=0):
    result = surface(name, color, metallic, roughness)
    if emission:
        shader = result.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = emission
    return result


def mesh(name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def shape(name, location, dimensions, mat, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        edge = obj.modifiers.new("Rounded edges", "BEVEL")
        edge.width = bevel
        edge.segments = 3
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def joint(name, location):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    return obj


def tube(name, a, b, radius, mat, vertices=24):
    axis = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=axis.length)
    obj = bpy.context.object
    obj.location = (Vector(a) + Vector(b)) / 2
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    obj.name = name
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    return obj


def line(name, points, radius, mat):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 1
    data.bevel_depth = radius
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(points)-1)
    for point, coordinate in zip(spline.points, points, strict=True):
        point.co = (*coordinate, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def setup(name, palette, ambient, background=True):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.name = name
    render_settings(scene, "BLENDER_EEVEE", 1920, 1080, 5)
    studio_world(scene, palette, ambient)
    if background:
        mat = material("Stage floor", tuple(value*.34 for value in palette), roughness=.6)
        shape("Stage floor", (0, 0, -.18), (160, 160, .28), mat, 0)
    camera = bpy.data.objects.new("Inspection camera", bpy.data.cameras.new("Inspection lens"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    return scene, camera


def aim(camera, eye, focus, width):
    camera.location = eye
    camera.rotation_euler = (Vector(focus)-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = width


def smooth(value):
    fraction = min(1, max(0, value))
    return fraction*fraction*(3-2*fraction)


def render(build, *, samples=5):
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot, count)
    verification = build.__globals__.get("check_mechanics")
    if verification and verification(scene, pose, count, lambda _: {"progress": scene["progress"]},
                                     model=lambda _: None):
        return
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_percentage = 42 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else samples
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f"{frame:05d}.jpg"
        if not path.exists():
            pose(frame / 30)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
