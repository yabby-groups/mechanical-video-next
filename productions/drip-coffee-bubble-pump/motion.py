"""Qualitative staging of the two-phase cycle, at an illustrative timescale."""

from bisect import bisect_right
from math import dist

INLET = [(.09, .62, 2.10), (.09, .62, 1.77), (.09, .62, .84),
         (.09, .62, .59), (.08, .50, .43), (.03, .31, .40), (-.17, .22, .40)]
HEATER = [INLET[-1], (-.44, .06, .40), (-.56, -.21, .40),
          (-.43, -.53, .40), (-.13, -.68, .40), (.21, -.69, .40),
          (.49, -.52, .40), (.57, -.22, .40), (.56, .06, .40), (.56, .27, .40)]
OUTLET = [HEATER[-1], (.58, .45, .43), (.64, .59, .56), (.66, .66, .78),
          (.66, .66, 2.75), (.66, .61, 2.91), (.54, .43, 2.94),
          (.24, -.13, 2.94), (.02, -.43, 2.94), (0, -.49, 2.83)]
VALVE = (.09, .62, .91)
SPOUT = OUTLET[-1]
FILTER_EXIT = (0, -.49, 2.06)
CARAFE_SURFACE = (0, -.49, .81)

SHOTS = ("pour", "first-spray", "rise", "feed", "boil", "valve",
         "repeat", "filter", "afterdrip", "answer", "fork")


class Path:
    def __init__(self, points):
        self.points = points
        self.knots = [0.]
        for a, b in zip(points, points[1:]):
            self.knots.append(self.knots[-1] + dist(a, b))
        self.length = self.knots[-1]

    def at(self, distance):
        s = max(0., min(self.length, distance))
        i = min(len(self.knots) - 2, bisect_right(self.knots, s) - 1)
        f = (s - self.knots[i]) / (self.knots[i + 1] - self.knots[i])
        return tuple(a + f * (b-a) for a, b in zip(self.points[i], self.points[i + 1]))


CIRCUIT = Path(HEATER + OUTLET[1:])
IN = Path(INLET)
VALVE_STATION = IN.knots[1] + INLET[1][2] - VALVE[2]


def ease(value):
    p = max(0., min(1., value))
    return p*p*(3 - 2*p)


def phase_for(shot, t, duration):
    fraction = min(1., t / duration)
    if shot == "rise":
        return .39 + .53 * fraction
    if shot == "feed":
        return .04 + .18 * fraction
    if shot == "boil":
        return .20 + .49 * fraction
    if shot == "fork":
        return .27 + .17 * fraction
    if shot == "valve":
        if fraction < .43:
            return .10 + .18 * fraction / .43
        return .29 + .37 * (fraction - .43) / .57
    if shot == "repeat":
        if t < 7.:
            return .59 + .41 * t / 7.
        return ((t - 7.) / 5.3) % 1
    if shot == "first-spray":
        return min(.91, .642 + t * .080)
    if shot == "afterdrip":
        return min(.99, .694 + t * .044)
    if shot in ("filter", "answer"):
        return (.70 + t / 5.5) % 1
    return 0.


def cycle(p):
    length = CIRCUIT.length
    charge = ease((p - .02) / .23)
    push = ease((p - .29) / .45)
    front = 0. if p < .02 else (.16 + .64 * charge) if p < .29 else .80 + (length + .45 - .80) * push
    rear = max(0., front - (.69 + .20 * push))
    vapour_rear = .14 + (length - .14) * ease((p - .746) / .16)
    feed = IN.length * (.44 + .56 * ease(p / .23))
    if p > .94:
        feed = IN.length * ease((p - .94) / .14)
    return {
        "front": front, "rear": rear, "vapour_rear": vapour_rear,
        "feed": feed, "valve_closed": .29 <= p < .89,
        "spray": .662 < p < .746, "vent": .738 < p < .87,
    }


def drip_state(shot, seconds, index):
    phase = (seconds * .79 - index * .24) % 1.
    brewing = (shot != "first-spray" or seconds >= .26)
    if shot == "afterdrip":
        brewing = seconds < (6.6, 8.2, 4.0)[index]
        phase = (seconds * (.69 - .023 * min(seconds, 8)) - index*.29) % 1.
    return phase, brewing and phase <= .384, brewing and .385 < phase < .58
