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

# This is the animation clock. Timings describe the edit, not a measured brew cycle.
FIRST_PULSE_PERIOD = 5.4
FINAL_PULSE_PERIOD = 5.
FINAL_PULSE_AT_CUT = 3.35
AFTERDRIP_SHOT_FRAMES = 313
SPRAY_FLIGHT = .24
SPRAY_DROP_INTERVAL = .029
DRIP_FLIGHT = .49
DRAIN_DROPS = (-1.65, -.91, -.17, .69, 1.55, 2.48, 3.55, 4.81, 6.25, 8.08, 10.05, 12.38)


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


def final_pulse_clock(shot, seconds, duration):
    if shot == "filter":
        return seconds - duration + FINAL_PULSE_AT_CUT
    if shot == "afterdrip":
        return seconds + FINAL_PULSE_AT_CUT
    return seconds + FINAL_PULSE_AT_CUT + AFTERDRIP_SHOT_FRAMES / 30


def phase_for(shot, t, duration):
    fraction = min(1., t / duration)
    if shot == "rise":
        return .42 + .53 * fraction
    if shot == "feed":
        return .04 + .18 * fraction
    if shot == "boil":
        return .18 + .46 * fraction
    if shot == "fork":
        return .245 + .15 * fraction
    if shot == "valve":
        if fraction < .43:
            return .10 + .185 * fraction / .43
        return .285 + .33 * (fraction - .43) / .57
    if shot == "repeat":
        if t < 7.:
            return .65 + .35 * t / 7.
        return ((t - 7.) / FIRST_PULSE_PERIOD) % 1
    if shot == "first-spray":
        return min(.96, .624 + t * .35)
    if shot in ("filter", "afterdrip", "answer"):
        clock = final_pulse_clock(shot, t, duration)
        return (clock % FINAL_PULSE_PERIOD if clock < FINAL_PULSE_PERIOD else FINAL_PULSE_PERIOD) / FINAL_PULSE_PERIOD
    return 0.


def cycle(p):
    length = CIRCUIT.length
    charge = ease(p / .24)
    stretch = ease((p - .245) / .54)
    front = .84 * charge + (length + .96 - .84) * stretch
    rear = max(0., front - (.71 + .18 * stretch))
    gas_start = .10 + (length - .10) * ease((p - .778) / .11)
    valve_closed = .285 <= p < .89
    if p >= .89:
        downstream = VALVE_STATION + (IN.length - VALVE_STATION) * ease((p - .89) / .11)
    else:
        downstream = IN.length
    return {
        "front": front, "rear": rear, "vapour_rear": gas_start,
        "feed": downstream, "valve_closed": valve_closed,
        "spray": rear < length <= front,
        "vent": rear >= length and gas_start < length,
    }


def spray_drop(shot, seconds, duration, index):
    # Stagger emission from the same outlet. Drops already in flight complete
    # the fall after the trailing meniscus passes the nozzle.
    age = (seconds - index * SPRAY_DROP_INTERVAL) % (9 * SPRAY_DROP_INTERVAL)
    emitted = seconds - age
    wet = cycle(phase_for(shot, emitted, duration))["spray"]
    return age / SPRAY_FLIGHT, age < SPRAY_FLIGHT and wet


def drip_state(shot, seconds, duration, index):
    if shot == "first-spray":
        births = (.99, 1.95, 2.89)
        age = seconds - births[index]
    elif shot == "rise":
        # The internal replay follows the same early, nearly empty brew.
        age = seconds - (3.68, 4.44, 5.31)[index]
    elif shot in ("filter", "afterdrip", "answer"):
        drain_time = final_pulse_clock(shot, seconds, duration) - FINAL_PULSE_AT_CUT
        if drain_time < -2.24:
            age = (drain_time + 1.65 - index * .25) % .75
        else:
            ages = [drain_time - birth for birth in DRAIN_DROPS[index::3] if birth <= drain_time]
            age = min(ages, default=100.)
    else:
        age = (seconds - index * .26) % .78
    return age / DRIP_FLIGHT, 0. <= age < DRIP_FLIGHT, DRIP_FLIGHT <= age < DRIP_FLIGHT + .24


def pour_rate(t, duration):
    return ease((t - .96) / .25) * (1 - ease((t - duration + 1.05) / .35))


def coffee_level(shot, seconds, duration):
    fraction = min(1., seconds / duration)
    if shot == "first-spray":
        return .395 + .013 * ease((seconds - 1.48) / 1.65)
    if shot == "rise":
        return .408 + .025 * ease((seconds - 4.1) / .9)
    if shot == "repeat":
        return .54 + .20 * fraction
    if shot == "filter":
        return .74 + .045 * fraction
    if shot in ("afterdrip", "answer"):
        t = final_pulse_clock(shot, seconds, duration) - FINAL_PULSE_AT_CUT
        return .785 + .035 * ease(t / 12.9)
    return .395
