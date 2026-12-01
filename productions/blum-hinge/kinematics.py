"""A qualitative four-bar linkage for the illustrated cabinet installation."""

import cmath
from math import radians, sqrt

FIXED_INNER = .25 + 1.43j
FIXED_OUTER = .33 + 1.89j
CLOSED_INNER = 1.40 + .13j
CLOSED_SPAN = .56 - .34j
INNER_LENGTH = abs(CLOSED_INNER - FIXED_INNER)
OUTER_LENGTH = abs(CLOSED_INNER + CLOSED_SPAN - FIXED_OUTER)
DOOR_EDGE = .10 + 0j
FIXED_AXIS = .10 + .34j


def positions(degrees):
    rotation = cmath.exp(-1j * radians(degrees))
    moving_span = CLOSED_SPAN * rotation
    centers = FIXED_OUTER - moving_span - FIXED_INNER
    separation = abs(centers)
    projected = (INNER_LENGTH**2 - OUTER_LENGTH**2 + separation**2) / (2 * separation)
    perpendicular = sqrt(INNER_LENGTH**2 - projected**2)
    inner = FIXED_INNER + (projected - 1j * perpendicular) * centers / separation
    outside = inner + moving_span
    door_origin = inner - CLOSED_INNER * rotation
    return rotation, inner, outside, door_origin
