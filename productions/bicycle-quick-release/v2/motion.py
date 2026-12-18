"""Shot-local timing and dimensions for the illustrative XT cutaway."""

from math import acos, radians, sin

from xt_m8000 import CLOSED, ECCENTRICITY, HIGH_POINT, LEFT_CLEARANCE, OPEN, RIGHT_CLEARANCE, cam_travel

GAP = LEFT_CLEARANCE + RIGHT_CLEARANCE
GAPS = (.191, GAP, .063)
ARC_START = radians(-145)
ARC_END = radians(-89)
TOUCH = HIGH_POINT - acos(1 - (cam_travel(HIGH_POINT) - GAP) / ECCENTRICITY)
TAKE_UP_CONTACT = 74/30

SHOTS = (
    "wheel", "first-reverse", "through-axle", "sandwich", "eccentric", "arc",
    "take-up", "stored-load", "thread", "compare", "peak", "stop", "return-over",
    "release", "exploded", "short-travel", "bias", "uphill",
)
EXTERIOR = {"wheel", "release", "thread"}
HALF_STEP = {"wheel", "first-reverse", "arc", "compare", "peak", "stop", "return-over", "release"}


def ease(t, a, b):
    u = min(1., max(0., (t-a)/(b-a)))
    return u*u*(3-2*u)


def sweep(start, end, t, a, b):
    return start+(end-start)*ease(t, a, b)


def load(theta, gap):
    return max(0., cam_travel(theta)-gap)


def input_torque(theta, gap):
    return load(theta, gap)*ECCENTRICITY*sin(HIGH_POINT-theta)


def stall_angle():
    # Common input capacity is between the normal and tight torque maxima.
    capacity = .0031
    low, high = OPEN, radians(-66)
    for _ in range(30):
        mid = (low+high)/2
        if input_torque(mid, GAPS[2]) < capacity:
            low = mid
        else:
            high = mid
    return (low+high)/2


STALL = stall_angle()


def angle(shot, t):
    if shot == "wheel":
        return sweep(OPEN, CLOSED, t, .35, 40/30)
    if shot == "first-reverse":
        return sweep(CLOSED, HIGH_POINT, t, .76, 1.80)
    if shot in ("through-axle", "exploded", "thread"):
        return OPEN
    if shot in ("sandwich", "bias"):
        return CLOSED
    if shot == "eccentric":
        return sweep(OPEN, ARC_START, t, 3.2, 5.2)
    if shot == "arc":
        return sweep(ARC_START, ARC_END, t, .82, 4.72)
    if shot == "short-travel":
        return sweep(ARC_END, radians(-67), t, 1.05, 3.55)
    if shot == "take-up":
        if t < TAKE_UP_CONTACT:
            return sweep(OPEN, TOUCH, t, .9, TAKE_UP_CONTACT)
        return sweep(TOUCH, radians(-44), t, TAKE_UP_CONTACT, 5.15)
    if shot == "stored-load":
        return sweep(radians(-44), CLOSED, t, .0, 2.57)
    if shot == "compare":
        return sweep(OPEN, CLOSED, t, 1.05, 8.6)
    if shot == "peak":
        return sweep(radians(-47), HIGH_POINT, t, 1.08, 3.1)
    if shot == "stop":
        return sweep(HIGH_POINT, CLOSED, t, .69, 1.1)
    if shot == "return-over":
        return sweep(CLOSED, HIGH_POINT, t, .63, 3.32)
    if shot == "uphill":
        return HIGH_POINT
    if shot == "release":
        return sweep(HIGH_POINT, OPEN, t, .19, 1.35)
    raise ValueError(shot)
