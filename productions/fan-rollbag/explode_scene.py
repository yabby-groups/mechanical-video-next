"""Separate the two end plates and both guide rods from the bare spindle."""
import json
from math import atan2
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teardown_scene as teardown
from mechanism import mix, ramp

EXPLODE = 17


def build(index=EXPLODE):
    scene, pose = teardown.build(teardown.UNWIND)
    pose(0)
    objects = scene.objects
    spindle = objects['Rotating spindle']
    assembly = spindle.parent
    assembly.location.x = 0
    for obj in tuple(objects):
        if obj.parent and obj.parent.name in ('Lower housing', 'Upper housing', 'Pull stop'):
            bpy.data.objects.remove(obj, do_unlink=True)
    for name in ('Lower housing', 'Upper housing', 'Pull stop',
                 'Fabric anchor spline',
                 'Continuous ripstop tote · twin panels with openings'):
        bpy.data.objects.remove(objects[name], do_unlink=True)
    spool = objects['Web spool']
    spool.data.materials.append(objects['Shaft bushing'].data.materials[0])
    for face in spool.data.polygons:
        if face.center.x > 1.28 and abs(face.center.y) < .112 and abs(face.center.z) < 2.78:
            face.material_index = len(spool.data.materials) - 1

    ends = [teardown.rollbag.empty(f'End support group {side}', assembly) for side in (-1, 1)]
    for obj in tuple(assembly.children):
        if obj.name.startswith('Stationary end plate'):
            obj.parent = ends[int(obj.data.vertices[0].co.z > 0)]
        if obj.name.startswith(('Shaft bushing', 'Roller seat')):
            obj.parent = ends[int(obj.location.z > 0)]
    for obj in tuple(spindle.children):
        if obj.name.startswith('Spool flange'):
            side = 1 if obj.location.z > 0 else -1
            material = obj.data.materials[0]
            bpy.data.objects.remove(obj, do_unlink=True)
            teardown.rollbag.sweep(
                'Spool flange with shaft bore',
                [(2.55, side * 2.79), (.485, side * 2.79),
                 (.485, side * 3.03), (2.55, side * 3.03)],
                material, ends[int(side > 0)],
            )
    rods = [objects[f'Guide roller {i}'] for i in (1, 2)]
    rod_homes = [rod.location.copy() for rod in rods]
    camera = scene.camera

    def explode(t):
        apart = ramp(t, .55, 3.75)
        rods_out = ramp(t, 1.8, 4.4)
        orbit = ramp(t, 3.0, 8.8)
        close = ramp(t, 6.15, 8.1)
        for side, end in zip((-1, 1), ends, strict=True):
            end.location.z = side * 2.95 * apart
        for side, rod, home in zip((-1, 1), rods, rod_homes, strict=True):
            rod.location = home + Vector((1.45 * rods_out, side * 1.34 * rods_out, 0))
        sight = Vector((mix(18, 15, orbit), mix(36, 33, orbit), mix(20, 25, orbit)))
        camera.location = Vector((mix(1.25, 0, close), mix(.8, 0, close), 0)) + sight
        forward = -sight.normalized()
        right = forward.cross(Vector((-1, 0, 0))).normalized()
        camera.rotation_euler = Matrix((right, right.cross(forward), -forward)).transposed().to_euler()
        camera.data.ortho_scale = mix(mix(14.5, 21.4, apart), 10.8, close)
        spindle.rotation_euler.z = atan2(sight.y, sight.x)

    return scene, explode


if __name__ == '__main__':
    teardown.rollbag.build = lambda index, **settings: build(index)
    if 'check_mechanics' in globals():
        teardown.rollbag.check_mechanics = globals()['check_mechanics']
    teardown.rollbag.main()
