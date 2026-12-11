"""Product view after the pull lip has docked."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as rollbag
from mechanism import mix, ramp


def closed_pose(_index, _time):
    return 0., 0., 0., 1.


def closing_camera(_index, time, _web):
    move = ramp(time, 1.2, 11)
    return (
        (mix(2.7, .1, move), mix(1.0, .35, move), mix(0., .55, move)),
        (mix(25, 16, move), mix(27, 30, move), mix(13, 32, move)),
        mix(13, 16, move),
        False,
    )


if __name__ == '__main__':
    rollbag.pose_values = closed_pose
    rollbag.camera_pose = closing_camera
    if 'check_mechanics' in globals():
        rollbag.check_mechanics = globals()['check_mechanics']
    rollbag.main()
