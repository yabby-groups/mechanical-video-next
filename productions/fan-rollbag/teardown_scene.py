"""Open the two-piece shell and follow the web through the extracted assembly."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as rollbag
from mechanism import FREE_MAX, mix, ramp

OPEN, EXTRACT, UNWIND, REWIND, ASSEMBLE = range(10, 15)
CORE_PARTS = (
    'Rotating spindle', 'Guide roller 1', 'Guide roller 2',
    'Continuous ripstop tote · twin panels with openings', 'Pull stop',
)
UNRESOLVED_PARTS = (
    'Axial dog and external slider', 'Indexed lock wheel',
    'Flat spiral drive spring', 'Keyed inner spring hub', 'Fixed outer spring lug',
    'Coaxial viscous cartridge', 'Viscous cartridge rotor', 'Rotor witness',
)
build_product = rollbag.build_product
cube = rollbag.cube


def housing_without_slider_recess(name, center, *args, **kwargs):
    if name == 'Thumb slider recess':
        center = (-20, center[1], center[2])
    return cube(name, center, *args, **kwargs)


def teardown_product(rig, material, **_settings):
    rollbag.cube = housing_without_slider_recess
    try:
        shell, axle, rods, cloth, tab, _coil, _lock, _rotor, dial, _damper = (
            build_product(rig, material, section=False, manual=False))
    finally:
        rollbag.cube = cube

    objects = bpy.context.scene.objects
    unresolved = [objects[name] for name in UNRESOLVED_PARTS]
    for obj in unresolved:
        for child in tuple(obj.children):
            bpy.data.objects.remove(child, do_unlink=True)
        bpy.data.objects.remove(obj, do_unlink=True)

    for name in ('Hanging loop', 'Loop insert'):
        objects[name].parent = shell[1]
    assembly = rollbag.empty('Removable spindle and guide assembly', rig)
    names = ('Stationary end plate', 'Shaft bushing', 'Roller seat')
    for obj in tuple(rig.children):
        if obj.name in CORE_PARTS or obj.name.startswith(names):
            obj.parent = assembly

    groove = cube('Spindle anchor slot cutter', (1.38, 0, 0),
                  (.18, .22, 5.54), material['spool'], axle, 0)
    spool = objects['Web spool']
    cut = spool.modifiers.new('Longitudinal anchor slot', 'BOOLEAN')
    cut.operation = 'DIFFERENCE'
    cut.object = groove
    bpy.context.view_layer.objects.active = spool
    bpy.ops.object.modifier_move_to_index(modifier=cut.name, index=0)
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(groove, do_unlink=True)
    objects['Fabric anchor spline'].location.x = 1.415
    return shell, axle, rods, cloth, tab, None, rollbag.empty('Pose reference', rig), None, dial, None


def state(index, t):
    # The half shells clear the end plates axially before the assembly moves.
    if index == OPEN:
        return ramp(t, 1.9, 7.6), 0., 0.
    if index == EXTRACT:
        return 1., ramp(t, 2.35, 7.5), 0.
    if index == UNWIND:
        return 1., 1., FREE_MAX * ramp(t, 2.35, 7.8)
    if index == REWIND:
        return 1., 1., FREE_MAX * (1-ramp(t, 2.5, 10.7))
    return 1-ramp(t, 5.15, 10.3), 1-ramp(t, 1.15, 4.85), 0.


def web_pose(index, t):
    _, _, free = state(index, t)
    return free, 0., 0., 1.


def camera_pose(index, t, web):
    opening, travel, _ = state(index, t)
    if index in (OPEN, EXTRACT, ASSEMBLE):
        shift = 4.5 * travel
        view_x = mix(16., 24., ramp(t, 1, 10)) if index == EXTRACT else 16.
        return (shift, .65, .45), (view_x, 37, 15), 19 + 15.5*opening + 2*travel, False
    if index == UNWIND:
        orbit = ramp(t, 0.4, 10.8)
        return (8.1, 1.05, .2), (mix(33, -23, orbit), mix(9, 36, orbit), 15), 16.2, False
    orbit = ramp(t, .25, 11.3)
    return (8.4, 1.1, .2), (mix(-23, 32, orbit), mix(36, 13, orbit), 15), 16.2, False


base_build = rollbag.build


def build(index, **_settings):
    rollbag.build_product = teardown_product
    rollbag.pose_values = web_pose
    rollbag.camera_pose = camera_pose
    scene, base_pose = base_build(index, section_override=False)
    lower, upper = (scene.objects[name] for name in ('Lower housing', 'Upper housing'))
    assembly = scene.objects['Removable spindle and guide assembly']

    def pose(t):
        opening, travel, _ = state(index, t)
        if travel > 0 and opening < 1:
            raise ValueError('The assembly cannot pass between partially open shells')
        lower.location.z = -4.65 * opening
        upper.location.z = 4.65 * opening
        assembly.location.x = 6.3 * travel
        scene['shell_open_cm'] = upper.location.z - lower.location.z
        scene['assembly_travel_cm'] = assembly.location.x
        return base_pose(t)

    return scene, pose


if __name__ == '__main__':
    rollbag.build = build
    if 'check_mechanics' in globals():
        rollbag.check_mechanics = globals()['check_mechanics']
    rollbag.main()
