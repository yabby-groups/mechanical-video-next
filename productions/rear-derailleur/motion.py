"""Pitch-line drivetrain in metres × 10, with a fixed integer number of links."""

from bisect import bisect_right
from dataclasses import dataclass
from math import acos, asin, atan2, cos, dist, exp, hypot, pi, sin, tau

TEETH = (11, 13, 15, 18, 21, 24, 28, 33, 39, 45, 51)
NEAR, NEXT = 8, 9
PITCH = .127
LINKS = 114
CHAIN_LENGTH = PITCH * LINKS
FRONT = (4.35, -.79, .06)
AXLE = (0., 0., 0.)
PULLEY_DISTANCE = .84
HANGER_Y = -1.239
MOUNT_XZ = (-.185, -.355)
KNUCKLE_OFFSET = (-.05, -.29, .0)
LINK_SPACING = .193
CUTS = ("opening", "question", "guide", "pay-out", "take-up", "spring", "range-large",
        "range-small", "capacity", "rough-off", "clutch", "rough-on", "closing")


def radius(teeth):
    return PITCH / (2 * sin(pi / teeth))


def plane(gear):
    return -1.005 + gear * .039


# The two parallel links swing through the same circular arc. Its endpoint
# planes put the guide below the first and last cassette rows.
LINK_START = (-.145, plane(0) + KNUCKLE_OFFSET[1], -.630)
LINK_END = (-.335, plane(10) + KNUCKLE_OFFSET[1], -1.160)
LINK_CENTER_XY = (-.68, -1.38)
_mid = tuple((a + b) / 2 for a, b in zip(LINK_START, LINK_END))
_chord = tuple(b - a for a, b in zip(LINK_START, LINK_END))
LINK_CENTER = (*LINK_CENTER_XY, _mid[2] - sum(
    _chord[i] * (LINK_CENTER_XY[i] - _mid[i]) for i in (0, 1)) / _chord[2])
_a = tuple(a - c for a, c in zip(LINK_START, LINK_CENTER))
_b = tuple(b - c for b, c in zip(LINK_END, LINK_CENTER))
LINK_LENGTH = dist(LINK_START, LINK_CENTER)
_turn = acos(sum(a * b for a, b in zip(_a, _b)) / LINK_LENGTH**2)
_axis = tuple((b - a * cos(_turn)) / sin(_turn) for a, b in zip(_a, _b))
_phase = atan2(_a[1], _axis[1])


def linkage(gear):
    """Lower link center at the requested lateral guide position."""
    y = plane(gear) + KNUCKLE_OFFSET[1]
    angle = asin((y - LINK_CENTER[1]) / hypot(_a[1], _axis[1])) - _phase
    return tuple(c + a * cos(angle) + b * sin(angle)
                 for c, a, b in zip(LINK_CENTER, _a, _axis))


def smooth(value):
    u = min(1., max(0., value))
    return u * u * (3. - 2. * u)


def section(value, start, end):
    return smooth((value - start) / (end - start))


def mix(a, b, u):
    return a + (b - a) * u


def shift_frames(cut, count):
    if cut == "opening":
        return 10, 31
    if cut == "guide":
        return round(count * .38), round(count * .61)
    if cut == "pay-out":
        return round(count * .13), round(count * .31)
    if cut == "take-up":
        return round(count * .13), round(count * .31)
    if cut == "closing":
        return round(count * .11), round(count * .23)
    raise ValueError(cut)


def bump_frame(count):
    return round(count * .31)


def closing_return_frames(count):
    return round(count * .47), round(count * .56)


@dataclass(frozen=True)
class Command:
    gear: float
    tooth_radius: float
    drift: float
    kick: float
    sag: float
    feed: float
    clock: float


def command(cut, frame, count):
    t = frame / 30
    low, high = NEAR, NEXT
    shifts = []
    spin = .8
    kick = sag = 0.
    if cut in ("opening", "guide", "pay-out", "take-up", "closing"):
        a, b = shift_frames(cut, count)
        if cut == "opening":
            spin = 1.6
        if cut == "take-up":
            low, high = high, low
        shifts.append((a, b, low, high))
        if cut == "closing":
            start, end = closing_return_frames(count)
            shifts.append((start, end, high, low))
    elif cut == "question":
        low = NEXT
    elif cut == "range-small":
        low = 0
        spin = .26
    elif cut in ("range-large", "capacity"):
        low = 10
        spin = .26
    elif cut in ("rough-off", "rough-on", "clutch"):
        low = 5
        if cut == "clutch":
            pulse = max(0., (frame - count * .57) / 30.)
        else:
            pulse = (frame - bump_frame(count)) / 30.
        if pulse >= 0:
            damp = .26 if cut != "rough-off" else 1.
            kick = .29 * damp * section(pulse, 0., .17) * exp(-max(0., pulse-.16)*2.9)
            sag = .21 * damp * sin(pulse * 15) * exp(-pulse * 3.5)
    base = radius(TEETH[low])
    gear, r = float(low), base
    radial_integral = base * frame
    drift = 0.
    for a, b, old, new in shifts:
        delta = radius(TEETH[new]) - radius(TEETH[old])
        elapsed = frame - a
        u = min(1., max(0., elapsed / (b - a)))
        progress = smooth(u)
        gear += (new - old) * progress
        r += delta * progress
        radial_integral += delta * ((b-a)*(u**3-u**4/2) + max(0., frame-b))
        # The guide starts to lead while the chain is still on the old tooth row.
        drift += (new - old) * (section(frame, a-5, b-3) - progress)
    return Command(gear, r, drift, kick, sag, spin * radial_integral / 30, t * spin)


def mechanism(cmd, angle):
    rear = (0., plane(cmd.gear), 0.)
    # Offset parallelogram copies the slanted cassette cone with generous tooth clearance.
    guide_gear = cmd.gear + cmd.drift
    pivot = tuple(p - d for p, d in zip(linkage(guide_gear), KNUCKLE_OFFSET))
    guide = (pivot[0] - .115, pivot[1], pivot[2] - .115)
    lower = (pivot[0] + .84 * sin(angle) - .115 * cos(angle),
             pivot[1], pivot[2] - .84 * cos(angle) - .115 * sin(angle))
    return rear, guide, lower, FRONT, pivot


DIRECTIONS = (1, -1, 1, 1)


def tangent(a, ra, da, b, rb, db):
    x, z = b[0] - a[0], b[2] - a[2]
    signed = (da * ra - db * rb) / hypot(x, z)
    normal = atan2(z, x) - acos(signed)
    nx, nz = cos(normal), sin(normal)
    return ((a[0]+da*ra*nx, a[1], a[2]+da*ra*nz),
            (b[0]+db*rb*nx, b[1], b[2]+db*rb*nz))


def segments(cmd, angle):
    centers = mechanism(cmd, angle)[:4]
    radii = (cmd.tooth_radius, radius(11), radius(11), radius(32))
    contacts = []
    for i, a in enumerate(centers):
        j = (i + 1) % 4
        contacts.append(tangent(a, radii[i], DIRECTIONS[i], centers[j], radii[j], DIRECTIONS[j]))
    arcs = []
    length = 0.
    for i, (x, y, z) in enumerate(centers):
        entry = contacts[i - 1][1]
        exit = contacts[i][0]
        span = dist(*contacts[i])
        start = atan2(entry[2] - z, entry[0] - x)
        end = atan2(exit[2] - z, exit[0] - x)
        sign = DIRECTIONS[i]
        sweep = ((end - start) * sign) % tau
        length += radii[i] * sweep + span
        arcs.append((start, sign * sweep, radii[i]))
    return length, arcs, contacts


def tension_angle(cmd):
    lo, hi = -1.10, 1.36
    for _ in range(25):
        angle = (lo + hi) / 2
        if segments(cmd, angle)[0] > CHAIN_LENGTH:
            lo = angle
        else:
            hi = angle
    return (hi + lo) / 2


class Path:
    def __init__(self, cmd):
        self.angle = tension_angle(cmd) + cmd.kick
        self.centers = mechanism(cmd, self.angle)
        self.length, arcs, contacts = segments(cmd, self.angle)
        self.points = []
        self.distances = [0.]
        self.transitions = []
        for i, ((start, turn, r), (exit, next_entry)) in enumerate(zip(arcs, contacts, strict=True)):
            x, y, z = self.centers[i]
            for j in range(36):
                a = start + turn*j/36
                self.points.append((x+r*cos(a), y, z+r*sin(a)))
            self.transitions.append((len(self.points), len(self.points)+24))
            for j in range(24):
                s = j/24
                # Retained slack appears in the lower free span on the bump replay.
                self.points.append((mix(exit[0], next_entry[0], s), mix(exit[1], next_entry[1], s),
                                    mix(exit[2], next_entry[2], s)))
        self.points.append(self.points[0])
        a, b = self.transitions[2]
        rest = sum(dist(p, q) for i, (p, q) in enumerate(zip(self.points, self.points[1:]))
                   if not a <= i < b)
        coefficients = [sin(pi*j/(b-a)) for j in range(b-a+1)]
        span = self.points[a:b+1]
        low, high = 0., 1.6
        direction = -1. if cmd.sag < 0 else 1.
        for _ in range(16):
            amplitude = direction * (low+high)/2
            points = [(x,y,z-amplitude*k) for (x,y,z), k in zip(span,coefficients,strict=True)]
            length = rest+sum(dist(p,q) for p,q in zip(points,points[1:]))
            if length < CHAIN_LENGTH:
                low = abs(amplitude)
            else:
                high = abs(amplitude)
        self.points[a:b+1] = points
        for a, b in zip(self.points, self.points[1:]):
            self.distances.append(self.distances[-1] + dist(a, b))

    def point(self, distance):
        distance %= self.distances[-1]
        i = bisect_right(self.distances, distance) - 1
        s = (distance - self.distances[i]) / (self.distances[i+1] - self.distances[i])
        return tuple(mix(a, b, s) for a, b in zip(self.points[i], self.points[i+1], strict=True))
