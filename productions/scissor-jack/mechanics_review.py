"""Check the displayed pivot geometry and the relative lead of the screw."""
from math import sqrt, tau

from mathutils import Vector

from episode_mechanics import position, require_range

RANGES = {'Left': (1.02, 2.05, .15), 'Right': (2.40, 2.05, .15)}
ARMS = (
    ('Base to left', 'bottom', 'left'),
    ('Left to saddle', 'left', 'top'),
    ('Base to right', 'bottom', 'right'),
    ('Right to saddle', 'right', 'top'),
)


def linkage(scene, graph):
    paired = 'Right top' in scene.objects
    prefixes = tuple(RANGES) if paired else ('Left',)
    models = []
    for prefix in prefixes:
        pivots = {name: scene.objects[f'{prefix} {name}']
                  for name in ('bottom', 'left', 'right', 'top')}
        arms = [(scene.objects[f'{prefix} {arm} {side}'], start, end)
                for arm, start, end in ARMS for side in ('front', 'rear')]
        screw = scene.objects[f'{prefix} lead screw assembly']
        saddle = scene.objects[f'{prefix} load saddle']
        models.append((prefix, pivots, arms, screw, saddle))

    def sample(depsgraph):
        channels = {}
        for prefix, pivots, arms, screw, saddle in models:
            start_height, length, lead = RANGES[prefix]
            start_spacing = sqrt((2 * length) ** 2 - start_height ** 2)
            points = {name: position(obj, depsgraph) for name, obj in pivots.items()}
            spacing = points['right'].x - points['left'].x
            height = points['top'].z - points['bottom'].z
            turned = -screw.evaluated_get(depsgraph).rotation_euler.x / tau
            require_range('Lead times revolutions equals relative trunnion travel',
                          start_spacing - spacing - lead * turned, -.00002, .00002)
            center = position(screw, depsgraph)
            require_range('Screw axis height and captured end match the right pin',
                          (center - points['right']).length, 0, .00002)
            require_range('Threaded end stays on the screw axis',
                          abs(points['left'].z - center.z), 0, .00002)
            require_range('Saddle follows the upper pin',
                          position(saddle, depsgraph).z - points['top'].z, .12998, .13002)
            for arm, start, end in arms:
                for limit, name in ((0, start), (length, end)):
                    p = position(arm, depsgraph, (0, 0, limit))
                    pinned = Vector((points[name].x, p.y, points[name].z))
                    require_range('Link endpoints remain at their pivot axes',
                                  (p - pinned).length, 0, .00002)
            channels[prefix.lower() + '_rise'] = height - start_height
            channels['turns'] = turned
        if paired:
            require_range('Low jack raises at least as far as high jack',
                          channels['left_rise'] - channels['right_rise'], -.00002, .60)
        if 'Illustrative lift seam' in scene.objects:
            seam = scene.objects['Illustrative lift seam']
            lip = scene.objects['Left saddle channel lip']
            gap = position(seam, depsgraph, (0, 0, -.08)).z - position(lip, depsgraph, (0, 0, .046)).z
            require_range('Vehicle lift seam lies against the saddle channel', gap, -.00002, .00002)
            channels['tire_gap'] = position(scene.objects['Tire'], depsgraph).z - .98
            require_range('Tire stays on or above the shop floor', channels['tire_gap'], -.00002, 2)
        return channels

    return sample


RELATIONS = {'linkage': linkage}
