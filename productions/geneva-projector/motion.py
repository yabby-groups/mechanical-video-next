"""Kinematics of an ideal external four-slot Geneva drive."""
from math import atan2, cos, floor, pi, sin, sqrt, tau

CENTER = 3.4
PIN_ORBIT = CENTER / sqrt(2)
PIN_RADIUS = .185
LOCK_RADIUS = 1.17
PITCH = .29
# Four perforations pass for each quarter-turn of a sixteen-tooth sprocket.
SPROCKET_RADIUS = 16 * PITCH / tau


def state(turn):
    cycle = floor((turn + pi / 4) / tau)
    phase = turn - cycle * tau
    local = min(max(phase, -pi / 4), pi / 4)
    x, y = PIN_ORBIT * cos(local) - CENTER, PIN_ORBIT * sin(local)
    output = -atan2(y, -x) - cycle * pi / 2
    return phase, output


def input_angle(shot, seconds):
    ranges = ((-105, 595, .25, 7.7), (-110, -110, 0, 1),
              (-100, 78, 2.2, 10.0), (24, 305, .3, 10.2),
              (-300, 85, .25, 12.8), (-135, 630, .2, 14.7))
    first, last, start, end = ranges[shot]
    if shot == 0 or shot == 5:
        return (first + (last - first) * (seconds - start) / (end - start)) * pi / 180
    fraction = min(max((seconds - start) / (end - start), 0.), 1.)
    return (first + (last - first) * fraction) * pi / 180
