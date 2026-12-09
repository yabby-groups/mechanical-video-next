"""Local Blender helpers for the three episode sources."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent / "music-box-cylinder"))
from stage import aim, area, joint, line, material, mesh, render, setup, shape, smooth, tube


def ramp(t, start, end):
    return smooth((t - start) / (end - start))


def studio(title, tint, target=(0, 0, 1.5), floor=True):
    scene, camera = setup(title, tint, .45, background=floor)
    area(scene, "Window key", (-4, -5, 8), target, 1200, 5, (1, .84, .66))
    area(scene, "Blue fill", (4, 1, 6), target, 900, 5, (.53, .79, 1))
    area(scene, "Edge light", (-3, 5, 3), target, 450, 4, (.50, .83, 1))
    return scene, camera


def ball(name, pos, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=pos)
    object = bpy.context.object
    object.name = name
    object.scale = scale
    object.data.materials.append(mat)
    for polygon in object.data.polygons:
        polygon.use_smooth = True
    return object


def stroke(name, a, b, radius, mat, parent=None):
    obj = tube(name, a, b, radius, mat, 12)
    obj.parent = parent
    return obj


def stretch(obj, a, b):
    a, b = Vector(a), Vector(b)
    axis = b - a
    obj.location = (a + b) / 2
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    obj.scale.z = max(.0001, axis.length / 2)
