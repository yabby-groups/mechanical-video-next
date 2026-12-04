"""Slow views and normal-speed excerpts of the same lockstitch cycle."""
from math import floor, pi, tau

PITCH = .43
NEEDLE_Y = -.25
CASE_Y = .70
HOOK_RADIUS = .95
PLATE_Z = 0.0
FABRIC_TOP = .17
EYE_ABOVE_TIP = .20


def smooth(value):
    t = max(0., min(1., value))
    return t * t * (3. - 2. * t)


def ramp(value, start, end):
    return smooth((value - start) / (end - start))


def phase_for(name, seconds, length):
    t = min(1., seconds / length)
    ranges = {
        'under': (.085, .20), 'loop': (.20, .381), 'catch': (.381, .444),
        'around': (.444, .694), 'cross': (.694, .795), 'take-up': (.795, .87),
        'feed': (.87, 1.0),
    }
    if name == 'sew':
        return .22 + min(t * 9., 8.70)
    if name == 'repeat':
        return .03 + min(t * 12., 10.86)
    if name in ranges:
        first, last = ranges[name]
        return first + t * (last - first)
    return .88


def cycle(clock):
    number = floor(clock)
    t = clock - number
    tip = .98 - 2.09 * ramp(t, .12, .34) + .27 * ramp(t, .34, .43)
    tip += 1.82 * ramp(t, .48, .875)
    # A two-revolution rotary hook. Its beak passes the needle during the rising phase.
    angle = -pi / 2 + 2 * tau * (t - .408)
    slack = ramp(t, .335, .405) * (1 - ramp(t, .74, .88))
    # The feed teeth rise through the plate after the needle has cleared the cloth.
    feed = ramp(t, .885, .965)
    lift = ramp(t, .855, .89) * (1 - ramp(t, .958, .985))
    dog_return = ramp(t, .976, 1.)
    return t, tip, angle, slack, (number + feed) * PITCH, (feed - dog_return) * PITCH, lift
