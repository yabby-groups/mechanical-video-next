"""One shared action clock for the cutaways, exterior and impact cues."""

from dataclasses import dataclass
from math import exp, floor, pi

CONTACT = .50
HIT_PHASE = .90
TRAVEL = .76
STEP = .19
PITCH = .155
OPEN_SEAT = 1.07
OPEN_HIT_PERIOD = .126
REVERSE_HIT_PERIOD = .136
REVERSE_START = .87
REVERSE_BEATS = 13
REVERSE_RELEASE = REVERSE_START + REVERSE_BEATS * REVERSE_HIT_PERIOD
CUTS = (
    "opening", "bench", "engaged", "cam", "clear", "strike", "replay",
    "drill", "lever", "energy", "reverse", "clamp", "friction", "click",
)


def click_frame(count):
    return count - 27


def lever_frame(count):
    return round(count * .73)


def opening_clock(t):
    if t < 5.70:
        return t
    if t < 9.78:
        return .70 + (t - 5.70) * .45
    return 1.08 + (t - 9.78) * .23


def reverse_offset(count):
    return round(count * .31) / 30


def ramp(t, left, right):
    return max(0., min(1., (t - left) / (right - left)))


def ease(t, left, right):
    u = ramp(t, left, right)
    return u * u * (3 - 2 * u)


@dataclass(frozen=True)
class Pose:
    drive: float
    hammer: float
    output: float
    travel: float
    feed: float
    loaded: bool
    side: int = 1


def rolling(angle, feed=0., direction=1):
    return Pose(angle, angle - direction * CONTACT, angle, 0., feed, False, direction)


def strike(cycles, origin=0., direction=1, feed=0.):
    beat = floor(cycles)
    p = cycles - beat
    old_output = origin + direction * beat * STEP
    output = old_output + direction * STEP * ease(p, HIT_PHASE, .983)
    # Hold the output under load until the advancing flank arrives.
    free = ramp(p, .27, HIT_PHASE)
    advance = pi * (beat + free**1.35)
    hammer = output + direction * (advance - CONTACT)
    if p >= .983:
        hammer -= direction * .026 * ease(p, .983, .99) * (1 - ease(p, .99, 1.))
    # Cam displacement rises while the hammer is held, then falls as it catches up.
    q = .83 * (ramp(p, 0., .249) - ease(p, .62, .88))
    deflection = TRAVEL * q / .83
    drive = hammer + direction * (CONTACT + q)
    return Pose(drive, hammer, output, deflection, feed, True, direction)


def closing(t):
    travel_angle = 4.7
    initial = -travel_angle
    if t < OPEN_SEAT:
        turn = travel_angle * ramp(t, 0, OPEN_SEAT)
        return rolling(initial + turn, -(travel_angle - turn) * PITCH / (2 * pi))
    if t < OPEN_SEAT + 9 * OPEN_HIT_PERIOD:
        return strike((t - OPEN_SEAT) / OPEN_HIT_PERIOD)
    # The last collision finishes, then the trigger comes up.
    return strike(9.0)


def slow(t):
    """A single passage from continuously engaged to rebound, with optical retiming."""
    if t < 0:
        return rolling(t * .85, t * .85 * PITCH / (2 * pi))
    # Map observed phases to an authored playback time, preserving event order.
    keys = ((0., 0.), (.249, .249), (.30, .30), (.72, .67), (.90, .90), (1., 1.))
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t < b:
            return strike(p + (q-p)*ramp(t, a, b))
    return strike(1.)


def reverse(t):
    origin = 9 * STEP
    if t < .55:
        return rolling(origin)
    if t < REVERSE_START:
        # Stop, disengage, then the opposite hammer flank takes up the lash.
        u = ease(t, .635, .785)
        retreat = TRAVEL * (ease(t, .55, .63) - ease(t, .79, REVERSE_START))
        return Pose(origin, origin - CONTACT + 2 * CONTACT * u,
                    origin, retreat, 0., False)
    if t < REVERSE_RELEASE:
        return strike((t - REVERSE_START) / REVERSE_HIT_PERIOD, origin, -1)
    end = strike(REVERSE_BEATS, origin, -1)
    remaining = max(0., t - REVERSE_RELEASE)
    turn = 18 * (remaining - .23 * (1 - exp(-remaining / .23)))
    turn = min(turn, 18 * 1.5)
    return Pose(end.drive-turn, end.hammer-turn, end.output-turn, 0.,
                -turn * PITCH / (2*pi), False, -1)


def times(start, period, end):
    n = 0
    while (hit := start + (n + HIT_PHASE) * period) < end:
        yield hit
        n += 1
