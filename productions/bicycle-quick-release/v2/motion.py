"""Shot-local action clock. All times are seconds at the mechanism's natural pace."""
from math import cos, pi, sin

E = .23
STOP = pi + .17
GAP = 1.20
LEFT_SHARE = .76
GAPS = (2.05, GAP, .10)


def ease(t, a, b):
    u = min(1., max(0., (t-a)/(b-a)))
    return u*u*(3-2*u)


def travel(angle):
    return E*(1-cos(angle))


def load(angle, gap):
    return max(0., travel(angle)-E*gap)


def torque(angle, gap):
    return max(0., 1-cos(angle)-gap)*sin(angle)


def input_limit():
    low, high = 0., 1.73
    for _ in range(30):
        mid = (low+high)/2
        if torque(mid, GAPS[2]) < .60:
            low = mid
        else:
            high = mid
    return (low+high)/2


STALL = input_limit()

SHOTS = (
    "wheel", "first-reverse", "through-axle", "sandwich", "eccentric", "arc",
    "take-up", "stored-load", "thread", "compare", "peak", "stop", "return-over",
    "release", "exploded", "short-travel", "bias", "uphill",
)


def angle(shot, t):
    if shot == "wheel":
        return STOP*ease(t, .43, 1.30)
    if shot == "first-reverse":
        # Hold the peak for inspection, then finish the release at the end of the film.
        return STOP-(STOP-pi)*ease(t, .75, 1.05)
    if shot == "through-axle":
        return 0.
    if shot == "exploded":
        return 0.
    if shot == "short-travel":
        return 1.73
    if shot == "uphill":
        return pi
    if shot == "bias":
        return STOP
    if shot == "sandwich":
        return STOP
    if shot == "eccentric":
        return .35+1.16*ease(t, 1.40, 1.98)
    if shot == "arc":
        return .45+1.28*ease(t, .96, 1.66)
    if shot == "take-up":
        return STOP*ease(t, 1.05, 2.05)
    if shot in ("stored-load", "thread"):
        return STOP if shot == "stored-load" else 0.
    if shot == "compare":
        return STOP*ease(t, 1.5, 2.5)
    if shot == "peak":
        return 2.53+(pi-2.53)*ease(t, 1.25, 1.62)
    if shot == "stop":
        return pi+(STOP-pi)*ease(t, .73, 1.10)
    if shot == "return-over":
        return STOP-(STOP-pi)*ease(t, .66, 1.04)
    if shot == "release":
        return pi*(1-ease(t, .55, 1.42))
    raise ValueError(shot)


def state(theta, gap):
    advance = travel(theta)
    left_clearance = E*gap*LEFT_SHARE
    right_clearance = E*gap-left_clearance
    housing = min(advance, left_clearance)
    draw = advance-housing
    nut = min(draw, right_clearance)
    elastic_stack = .18*load(theta, gap)
    return housing, draw, nut, elastic_stack, left_clearance, right_clearance
