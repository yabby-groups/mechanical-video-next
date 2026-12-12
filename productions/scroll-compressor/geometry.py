"""Sample the two wraps and derive the teaching overlays from their enclosed faces."""
import json
from math import cos, pi, sin, tau
from pathlib import Path

from shapely.affinity import rotate, translate
from shapely.geometry import Polygon
from shapely.ops import unary_union

BASE = .245
THICKNESS_ANGLE = .83
ORBIT = BASE * (pi - THICKNESS_ANGLE)
PHASES = 240
PORT = (-.29, -.07)


def involute(start, end, origin):
    for step in range(1301):
        angle = start + (end - start) * step / 1300
        radius = angle - origin
        yield (BASE * (cos(angle) + radius * sin(angle)),
               BASE * (sin(angle) - radius * cos(angle)))


def path(polygon):
    return [[round(x, 5), round(y, 5)] for x, y in list(polygon.exterior.coords)[:-1]]


def geometry():
    profile = Polygon([*involute(1.45, 13, 0), *involute(13, 1.45, THICKNESS_ANGLE)])
    inverted = rotate(profile, 180, origin=(0, 0))
    phases = []
    overlap = 0.0
    for step in range(PHASES):
        angle = tau * step / PHASES
        moving = translate(inverted, -ORBIT * sin(angle), ORBIT * cos(angle))
        overlap = max(overlap, profile.intersection(moving).area)
        # Join the sampled tangent flanks across sub-pixel chord error.
        envelope = unary_union([profile.buffer(.0006), moving.buffer(.0006)])
        pockets = [Polygon(boundary) for part in getattr(envelope, 'geoms', [envelope])
                   for boundary in part.interiors]
        phases.append(sorted((pocket for pocket in pockets if pocket.area > .025),
                             key=lambda pocket: pocket.area, reverse=True))
    assert overlap < 1e-6
    tracked = {}
    for step in range(135, 54, -1):
        previous = tracked.get(step + 1)
        tracked[step] = (min(phases[step][:2], key=lambda pocket: pocket.centroid.y) if previous is None
                         else max(phases[step], key=lambda pocket: pocket.intersection(previous).area))
    assert tracked[135].area > 6.4 and tracked[55].area < 5.0
    assert all(tracked[step].area < tracked[step + 1].area for step in range(55, 135))
    return dict(
        wrap=path(profile.simplify(.0007)), radius=ORBIT, port=PORT,
        overlap=overlap, areas=[tracked[step].area for step in (135, 55)],
        phases=[dict(pockets=[path(pocket.simplify(.009)) for pocket in pockets],
                     tracked=pockets.index(tracked[step]) if step in tracked else None)
                for step, pockets in enumerate(phases)],
    )


if __name__ == '__main__':
    Path(__file__).with_name('geometry.json').write_text(
        json.dumps(geometry(), separators=(',', ':')) + '\n')
