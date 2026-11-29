"""Geometric checks of the evaluated teaching model."""
import math
from mathutils import Vector

from episode_mechanics import position, require_range, surface_hit


def rotation(obj, graph):
    direction = obj.evaluated_get(graph).matrix_world.to_3x3().col[0]
    return math.atan2(direction.y, direction.x)


def gears(scene, graph):
    first, second, carrier = [scene.objects[name] for name in
                              ('Input pivot', 'Compound gear axis', 'Carrier axis')]
    centers = [position(obj, graph) for obj in (first, second, carrier)]

    def sample(graph):
        a, b, c = [rotation(obj, graph) for obj in (first, second, carrier)]
        for obj, center in zip((first, second, carrier), centers, strict=True):
            require_range('Gear moves off its fixed shaft', (position(obj, graph)-center).length, 0, .0001)
        require_range('First pair direction and ratio', math.remainder(b+2.5*a, math.tau), -.0001, .0001)
        require_range('Second pair direction and ratio', math.remainder(c+2*b, math.tau), -.0001, .0001)
        return {'input': a, 'output': 5*a}
    return sample


def strikes(scene, graph):
    lug = scene.objects['Dome strike lug']
    washers = [scene.objects[f'Striker washer {side}'] for side in (1, -1)]
    pins = [scene.objects[f'Pin {side}'] for side in (1, -1)]
    target = position(lug, graph)

    def sample(graph):
        gaps = []
        for washer, pin in zip(washers, pins, strict=True):
            center = position(washer, graph)
            require_range('Washer remains on post', (center-position(pin, graph)).length, 0, .059)
            center.z = target.z-.01
            direction = (target-center).normalized()
            direction.z = 0
            near = surface_hit(washer, graph, center+direction*.43, -direction)
            far = surface_hit(lug, graph, center, direction)
            gaps.append(require_range('Washer and impact lug signed gap', (far-near).dot(direction), -.006, 4))
        return {'first_gap': gaps[0], 'second_gap': gaps[1]}
    return sample


def spring(scene, graph):
    fixed, moving, coil, pivot = [scene.objects[name] for name in
                                ('Fixed spring anchor','Moving spring anchor','Extension spring','Input pivot')]
    anchor_center = (0,0,.795)
    baseline = position(fixed, graph, anchor_center)
    attachment = pivot.matrix_world.inverted() @ position(moving, graph, anchor_center)

    def sample(graph):
        item = coil.evaluated_get(graph)
        points = item.data.splines[0].points
        ends = [item.matrix_world @ points[index].co.to_3d() for index in (0, -1)]
        expected = (position(fixed, graph, anchor_center), position(moving, graph, anchor_center))
        for end, anchor in zip(ends, expected, strict=True):
            require_range('Spring end stays on anchor', (end-anchor).length, 0, .0001)
        require_range('Fixed spring anchor', (expected[0]-baseline).length, 0, .0001)
        moving_expected = pivot.evaluated_get(graph).matrix_world @ attachment
        require_range('Spring anchor attached to lever', (expected[1]-moving_expected).length, 0, .0001)
        return {'length': (ends[1]-ends[0]).length, 'input': rotation(pivot, graph)}
    return sample


def hammer(scene, graph):
    tip = scene.objects['External hammer tip']
    dome = scene.objects['Direct-strike brass dome']

    def sample(graph):
        center = position(tip, graph)
        hub = position(dome, graph)
        hub.z = center.z
        direction = (center-hub).normalized()
        shell = surface_hit(dome, graph, hub+direction*2.7, -direction)
        outside = surface_hit(tip, graph, center-direction*.25, direction)
        return {'gap': require_range('Hammer and dome gap', (outside-shell).dot(direction), -.006, .6)}
    return sample


RELATIONS = {'gears': gears, 'strikes': strikes, 'spring': spring, 'hammer': hammer}
