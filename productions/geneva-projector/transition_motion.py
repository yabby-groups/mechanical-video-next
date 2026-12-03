"""One continuous drive phase across the projector edit."""
from math import degrees, radians

from motion import input_angle

SHOT_SECONDS = (8, 11, 11, 11, 14, 16)
OPENING_SPEED = (595 - (-105)) / (7.7 - .25)
OPENING_END = degrees(input_angle(0, SHOT_SECONDS[0]))


def ramp_travel(t, start, duration, initial, final):
    """Distance from a linear speed ramp, followed by motion at the final speed."""
    elapsed = max(0., t - start)
    rising = min(elapsed, duration)
    return initial * rising + (final - initial) * rising**2 / (2 * duration) + final * (elapsed - rising)


ASSEMBLY_ANGLE = OPENING_END + ramp_travel(11, 0., .48, OPENING_SPEED, 0.)
PIN_END = ASSEMBLY_ANGLE + ramp_travel(11, 2.2, 1.2, 0., 20.)
LOCK_END = PIN_END + 20. * 11
FEED_END = LOCK_END + ramp_travel(14, 0., .4, 20., 0.) + ramp_travel(14, 8.10, 1.10, 0., 32.)


def drive_angle(shot, seconds):
    if shot == 0:
        return input_angle(shot, seconds)
    if shot == 1:
        angle = OPENING_END + ramp_travel(seconds, 0., .48, OPENING_SPEED, 0.)
    elif shot == 2:
        angle = ASSEMBLY_ANGLE + ramp_travel(seconds, 2.2, 1.2, 0., 20.)
    elif shot == 3:
        angle = PIN_END + 20. * seconds
    elif shot == 4:
        angle = LOCK_END + ramp_travel(seconds, 0., .4, 20., 0.) + ramp_travel(seconds, 8.10, 1.10, 0., 32.)
    else:
        angle = FEED_END + ramp_travel(seconds, 0., 1.2, 32., 68.)
    return radians(angle)
