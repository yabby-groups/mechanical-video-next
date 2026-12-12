"""Show a section through the rewind drive in the extracted assembly."""
from math import radians
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teardown_scene as teardown
from mechanism import FREE_MAX, mix, ramp

rollbag = teardown.rollbag
PULL, RETURN = 15, 16
SPRING_PARTS = (
    'Flat spiral drive spring', 'Keyed inner spring hub', 'Fixed outer spring lug',
)


def product(rig, material, **settings):
    # Reuse the grooved spool and the extracted assembly, retaining its drive.
    removed = teardown.UNRESOLVED_PARTS
    teardown.UNRESOLVED_PARTS = tuple(name for name in removed if name not in SPRING_PARTS)
    try:
        shell, axle, rods, cloth, tab, _, lock, rotor, dial, damper = (
            teardown.teardown_product(rig, material, **settings))
    finally:
        teardown.UNRESOLVED_PARTS = removed

    objects = bpy.context.scene.objects
    assembly = cloth.parent
    coil, hub, lug = (objects[name] for name in SPRING_PARTS)
    coil.parent = lug.parent = assembly
    for obj in tuple(assembly.children):
        if obj.name.startswith('Stationary end plate') and obj.data.vertices[0].co.z > 0:
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.name.startswith('Shaft bushing') and obj.location.z > 0:
            bpy.data.objects.remove(obj, do_unlink=True)
    back, end = radians(143), radians(252)
    rollbag.sweep(
        'Sectioned stationary end plate',
        [(2.80, 3.68), (.74, 3.68), (.74, 3.86), (2.80, 3.86)],
        material['metal'], assembly, back, end, 64,
    )
    rollbag.sweep(
        'Sectioned shaft bushing',
        [(.74, 3.64), (.49, 3.64), (.49, 3.89), (.74, 3.89)],
        material['dark'], assembly, back, end, 32,
    )
    # Tie the outer anchor into the cut plate and bring the key to the shaft.
    lug.location.z = 3.46
    lug.rotation_euler.z = 2.47
    for vertex in lug.data.vertices:
        vertex.co.x = .12 + vertex.co.x * .68
        vertex.co.y *= .22
        vertex.co.z *= 1.45
    for vertex in hub.data.vertices:
        vertex.co.x = -.046 + vertex.co.x * .55
        vertex.co.y *= .5
    lug.data.materials[0] = material['accent']
    return shell, axle, rods, cloth, tab, coil, lock, rotor, dial, damper


def camera(index, t, web):
    if index == PULL:
        close = ramp(t, 0.1, 4.1)
    else:
        close = 1 - ramp(t, 7.1, 10.6)
    return (
        (mix(8.4, 6.65, close), .65, mix(.3, 3.05, close)),
        (mix(23, 11, close), mix(34, 15, close), mix(19, 35, close)),
        mix(18.5, 12.4, close),
        False,
    )


def build(index, **_settings):
    original_product = rollbag.build_product
    original_camera = rollbag.camera_pose
    original_web = rollbag.pose_values
    rollbag.build_product = product
    rollbag.camera_pose = camera
    rollbag.pose_values = web_pose
    try:
        scene, pose = teardown.base_build(index, section_override=False)
    finally:
        rollbag.build_product = original_product
        rollbag.camera_pose = original_camera
        rollbag.pose_values = original_web
    scene.objects['Lower housing'].location.z = -10.8
    scene.objects['Upper housing'].location.z = 10.8
    scene.objects['Removable spindle and guide assembly'].location.x = 6.3

    def drive_pose(t):
        rollbag.camera_pose = camera
        rollbag.pose_values = web_pose
        try:
            return pose(t)
        finally:
            rollbag.camera_pose = original_camera
            rollbag.pose_values = original_web

    return scene, drive_pose


def web_pose(index, t):
    if index == PULL:
        amount = ramp(t, 4.3, 10.5)
    else:
        amount = 1 - ramp(t, 3.5, 10.65)
    return FREE_MAX * amount, 0., 0., 1.


if __name__ == '__main__':
    rollbag.build = build
    if 'check_mechanics' in globals():
        rollbag.check_mechanics = globals()['check_mechanics']
    rollbag.main()
