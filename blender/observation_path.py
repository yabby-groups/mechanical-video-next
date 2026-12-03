"""Continuous camera direction for an authored mechanical action."""

from bisect import bisect_right

from mathutils import Vector

from product_visuals import observe


def observation_path(camera, keys):
    """Follow authored observations on the native action clock.

    Keys contain (second, world anchor, direction, distance, lens, screen).
    An anchor or direction can be callable to follow an evaluated part.
    Repeating a view at two times holds the composition for inspection.
    """
    times = [key[0] for key in keys]
    if not times or any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('Observation keys must increase in time')

    def vector(value):
        return Vector(value() if callable(value) else value)

    def seek(second):
        right = bisect_right(times, second)
        if right == 0 or right == len(keys):
            _, anchor, direction, distance, lens, screen = keys[min(right, len(keys) - 1)]
            observe(camera, vector(anchor), vector(direction), distance, lens, screen=screen)
            return
        start, end = keys[right - 1:right + 1]
        t = (second - start[0]) / (end[0] - start[0])
        t = t * t * (3 - 2 * t)
        anchor = vector(start[1]).lerp(vector(end[1]), t)
        direction = vector(start[2]).normalized().lerp(vector(end[2]).normalized(), t)
        distance = start[3] + t * (end[3] - start[3])
        lens = start[4] + t * (end[4] - start[4])
        screen = Vector(start[5]).lerp(Vector(end[5]), t)
        observe(camera, anchor, direction, distance, lens, screen=screen)

    return seek
