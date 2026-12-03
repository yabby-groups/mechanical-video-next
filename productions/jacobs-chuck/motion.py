"""Shared analytic poses of the three-jaw chuck demonstration."""
from math import pi, tau

SLOPE = .465
LEAD = .44
JAW_ANGLES = (0., -tau / 3, tau / 3)
OPEN_RADIUS = .761
THICK_RADIUS = OPEN_RADIUS - SLOPE * .64
THIN_RADIUS = OPEN_RADIUS - SLOPE * .91
GEAR_RATIO = 3
HELIX_SLOPE = LEAD / tau


def ease(seconds, start, end):
    value = max(0., min(1., (seconds - start) / (end - start)))
    return value * value * (3. - 2. * value)


def travel(cues, seconds):
    for (start, before), (end, after) in zip(cues, cues[1:]):
        if seconds < end:
            return before + (after - before) * ease(seconds, start, end)
    return cues[-1][1]


def shaft_pose(shot, seconds):
    if shot == 'diameters':
        if seconds < 4.55:
            return THICK_RADIUS, 3.4 * ease(seconds, 3.55, 4.48)
        return THIN_RADIUS, 3.4 * (1. - ease(seconds, 4.55, 5.30))
    return (THIN_RADIUS if shot in ('phase', 'answer') else THICK_RADIUS), 0.


def rotation(advance):
    return advance / LEAD * tau


def ridge(phase):
    phase = abs((phase + .5) % 1. - .5)
    return max(0., min(1., (.37 - phase) / .25))
