"""Meridional geometric optics for idealized water and glass guides."""
from math import acos, asin, cos, degrees, radians, sin, sqrt

WATER = 1.333
CORE = 1.48
CLADDING = 1.46
JET_LENGTH = 4.7
JET_HALF_WIDTH = 0.13
JET_CURVATURE = 0.089


def critical_angle(inside, outside):
    return degrees(asin(outside / inside))


def reflected(direction, normal):
    projection = sum(a * b for a, b in zip(direction, normal))
    return tuple(a - 2 * projection * b for a, b in zip(direction, normal))


def water_height(x):
    return -JET_CURVATURE * x * x


def water_ray():
    """Intersect the ray against each parabolic boundary, up to the receiver."""
    x, z = 0.0, -0.014
    dx, dz = cos(radians(-1.0)), sin(radians(-1.0))
    points, angles = [(x, z)], []
    while x < JET_LENGTH:
        a = JET_CURVATURE * dx**2
        b = 2 * JET_CURVATURE * x * dx + dz
        hits = []
        for side in (-1, 1):
            c = JET_CURVATURE * x**2 + z - side * JET_HALF_WIDTH
            discriminant = b**2 - 4 * a * c
            if discriminant >= 0:
                hits.extend((t, side) for t in (
                    (-b - sqrt(discriminant)) / (2 * a),
                    (-b + sqrt(discriminant)) / (2 * a),
                ) if t > 1e-7)
        exit_t = (JET_LENGTH - x) / dx
        t, side = min(hits + [(exit_t, 0)])
        x, z = x + t * dx, z + t * dz
        points.append((x, z))
        if side == 0:
            break
        slope = 2 * JET_CURVATURE * x
        length = sqrt(1 + slope**2)
        normal = (side * slope / length, side / length)
        angle = degrees(acos(max(-1, min(1, dx * normal[0] + dz * normal[1]))))
        if angle <= critical_angle(WATER, 1.0):
            raise ValueError('The demonstration ray escapes before reaching the receiver')
        angles.append(angle)
        dx, dz = reflected((dx, dz), normal)
        if dx <= 0:
            raise ValueError('The demonstration ray doubles back')
    return points, angles


def fiber_section(radius, half_width):
    """Horizontal incoming ray meets the outer wall of a downward bend."""
    x = sqrt((radius + half_width)**2 - radius**2)
    angle = degrees(acos(x / (radius + half_width)))
    return x, angle
