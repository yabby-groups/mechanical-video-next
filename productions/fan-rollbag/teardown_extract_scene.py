"""Show both guide rods as the spindle assembly clears the shell."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teardown_scene as teardown
from mechanism import mix, ramp

original_camera = teardown.camera_pose


def camera_pose(index, t, web):
    aim, view, width, upright = original_camera(index, t, web)
    turn = ramp(t, 2.5, 8.4)
    x, y, z = view
    return aim, (mix(x, 37, turn), mix(y, 5, turn), mix(z, 17, turn)), width, upright


def build(index, **settings):
    teardown.camera_pose = camera_pose
    try:
        return teardown.build(index, **settings)
    finally:
        teardown.camera_pose = original_camera


if __name__ == '__main__':
    teardown.rollbag.build = build
    if 'check_mechanics' in globals():
        teardown.rollbag.check_mechanics = globals()['check_mechanics']
    teardown.rollbag.main()
