"""Closer views of the lock, bag mouth and release in three sequence shots."""
from math import atan2, pi, radians
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as rollbag
from mechanism import mix, ramp


studio_camera = rollbag.camera_pose
shell_sweep = rollbag.sweep
build_product_scene = rollbag.build


def detail_camera(index, t, web):
    aim, view, width, upright = studio_camera(index, t, web)
    if index == 6:
        turn = ramp(t, 5.8, 7.18)
        damper = ramp(t, 11.1, 13.7)
        return (
            (mix(0, -1.9 + 1.55 * damper, turn), .15, mix(2.65, -3.17, turn)),
            (mix(19, -37 + 22 * damper, turn), mix(24, 23, turn),
             mix(43, -23 - 17 * damper, turn)),
            mix(18, 10, turn),
            False,
        )
    if index == 7:
        whole_bag = ramp(t, 6.85, 9.55)
        return (
            (mix(42, 23, whole_bag), .8, 0),
            (mix(81, 34, whole_bag), mix(27, 45, whole_bag), mix(32, 22, whole_bag)),
            mix(42, 70, whole_bag),
            True,
        )
    # Follow the fold from the bag to the release, then face the roll.
    close = ramp(t, 4.3, 6.3)
    turn = ramp(t, 7.45, 9.5)
    weight = close * (1 - turn)
    lock_aim = (-1.1, .1, -2.75)
    lock_view = (-34, 26, -22)
    return (
        tuple(mix(value, target, weight) for value, target in zip(aim, lock_aim)),
        tuple(mix(value, target, weight) for value, target in zip(view, lock_view)),
        mix(width, 12, weight),
        upright,
    )


def lock_cutaway(name, profile, mat, parent=None, start=0, end=2*pi,
                 radial_steps=100, slot=False):
    if name == 'Rounded snap shell -1':
        end = radians(130)
    if name == 'Stationary end plate' and profile[0][1] < 0:
        start, end = radians(55), radians(142)
    return shell_sweep(name, profile, mat, parent, start, end, radial_steps, slot)


def detail_scene(shot, **settings):
    scene, pose = build_product_scene(shot, **settings)
    if shot in (6, 8):
        for bracket in tuple(scene.objects):
            if (bracket.name.startswith('Recessed snap seat')
                    and atan2(bracket.location.y, bracket.location.x) > radians(130)):
                bpy.data.objects.remove(bracket, do_unlink=True)
    return scene, pose


def main():
    rollbag.camera_pose = detail_camera
    rollbag.build = detail_scene
    if 'check_mechanics' in globals():
        rollbag.check_mechanics = globals()['check_mechanics']
    args = sys.argv[sys.argv.index('--') + 1:]
    shot = int(args[args.index('--shot') + 1])
    if shot in (6, 8):
        rollbag.sweep = lock_cutaway
    rollbag.main()


if __name__ == '__main__':
    main()
