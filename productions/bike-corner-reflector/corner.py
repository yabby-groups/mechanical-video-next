"""Separate the incoming and returning rays and mark the three computed hits."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import build as build_optics
from stage import aim, material, render


def build(index, count):
    scene, pose_optics = build_optics(index, count)
    marker_material = material("Specular hit marker", (.66, .86, 1.0), emission=1.55)
    hits = []
    for number, arrival in enumerate((3.68, 4.98, 6.28), start=1):
        start_of_reflection = scene.objects[f"Geometric ray segment {number + 1}"]
        # Use the exact start of the outgoing segment, shared with the incoming ray.
        direction = start_of_reflection.rotation_euler.to_matrix() @ Vector((0, 0, 1))
        half_length = max(vertex.co.z for vertex in start_of_reflection.data.vertices)
        center = start_of_reflection.location - direction * half_length
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.047, location=center)
        hit = bpy.context.object
        hit.name = f"Reflection point {number}"
        hit.data.materials.append(marker_material)
        hits.append((hit, arrival))

    def pose(time):
        pose_optics(time)
        aim(scene.camera, (3.05, 2.43, 8.06), (.37, .49, 1.78), 5.65)
        for marker, arrival in hits:
            marker.hide_render = time < arrival

    return scene, pose


if __name__ == "__main__":
    render(build)
