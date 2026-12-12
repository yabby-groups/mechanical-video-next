"""Independent, sampled geometric checks for the authored roll-bag animation.

These checks do not establish fabric dynamics, manufacturing feasibility, or
continuous collision freedom. Clearance covers longitudinal mesh edges against
the spool and guide cylinders, including half the modelled sheet thickness.
"""
import numpy as np
from mathutils import Vector

from episode_mechanics import require_range


def _vertices(obj):
    points = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get('co', points)
    return points.reshape(-1, 3).astype(np.float64)


def _in_frame(obj, reference, graph, points):
    matrix = np.asarray(reference.evaluated_get(graph).matrix_world.inverted()
                        @ obj.evaluated_get(graph).matrix_world, dtype=np.float64)
    return points @ matrix[:3, :3].T + matrix[:3, 3]


def _longitudinal_clearance(points, center, radius, half_length, thickness):
    # Source topology: two panels of 185 rows by 61 columns. Include the
    # closest point on each row-to-row edge, not just mesh vertices.
    panels = points.reshape(2, 185, 61, 3)
    a, b = panels[:, :-1, :, :], panels[:, 1:, :, :]
    active = (np.abs(a[..., 2] - center[2]) <= half_length) & (
        np.abs(b[..., 2] - center[2]) <= half_length)
    if not np.any(active):
        raise ValueError('No fabric edges overlap cylinder axial span')
    start = a[..., :2] - center[:2]
    delta = b[..., :2] - a[..., :2]
    denom = np.einsum('...i,...i->...', delta, delta)
    fraction = np.clip(-np.einsum('...i,...i->...', start, delta)
                       / np.maximum(denom, 1e-30), 0, 1)
    closest = start + fraction[..., None] * delta
    return float(np.sqrt(np.einsum('...i,...i->...', closest, closest))[active].min()
                 - radius - thickness / 2)


def mechanism(scene, graph):
    cloth = scene.objects['Continuous ripstop tote · twin panels with openings']
    reference = cloth.parent
    spindle = scene.objects['Rotating spindle']
    spool = scene.objects['Web spool']
    rollers = [scene.objects[f'Guide roller {i}'] for i in (1, 2)]
    spring = scene.objects.get('Flat spiral drive spring')
    hub = scene.objects.get('Keyed inner spring hub')
    lug = scene.objects.get('Fixed outer spring lug')
    thickness = cloth.modifiers['0.11 mm nylon'].thickness
    previous = None

    def origin(obj, dg):
        return np.asarray(reference.evaluated_get(dg).matrix_world.inverted()
                          @ obj.evaluated_get(dg).matrix_world @ Vector((0, 0, 0)))

    def measure(dg):
        nonlocal previous
        coords = _in_frame(cloth, reference, dg, _vertices(cloth))
        clearances = []
        for cylinder in (spool, *rollers):
            vertices = _vertices(cylinder)
            radius = float(np.linalg.norm(vertices[:, :2], axis=1).max())
            half_length = float(np.abs(vertices[:, 2]).max())
            clearance = _longitudinal_clearance(coords, origin(cylinder, dg), radius,
                                                 half_length, thickness)
            require_range(f'{cylinder.name} longitudinal-edge clearance (cm)', clearance,
                          -1e-5, 1000)
            clearances.append(clearance)
        free = float(scene['cloth_free_cm'])
        release = float(scene['released_fraction'])
        rotation = float(spindle.rotation_euler.z)
        # Full lock requires a stationary spindle; partial engagement needs
        # separate contact/phase review of the dog and wheel.
        time = float(scene.frame_current_final)
        if previous is not None and time > previous[0] and release < .001 and previous[1] < .001:
            require_range('Fully engaged lock holds spindle', abs(rotation-previous[2]), 0, 1e-5)
        previous = (time, release, rotation)
        spring_length = inner_error = outer_error = 0.
        if spring is not None:
            v = _in_frame(spring, reference, dg, _vertices(spring)).reshape(-1, 4, 3)
            centerline = v.mean(axis=1)
            spring_length = float(np.linalg.norm(np.diff(centerline[:, :2], axis=0), axis=1).sum())
            inner_error = float(np.linalg.norm(centerline[0, :2]-origin(hub, dg)[:2]))
            outer_error = float(np.linalg.norm(centerline[-1, :2]-origin(lug, dg)[:2]))
            require_range('Spring centerline length (cm)', spring_length, 51.96, 52.04)
            require_range('Spring inner anchor error (cm)', inner_error, 0, .04)
            require_range('Spring outer anchor error (cm)', outer_error, 0, .06)
        return dict(free_cm=free, wound_cm=float(scene['cloth_wound_cm']),
                    radius_cm=float(scene['roll_radius_cm']), axle_angle=rotation,
                    released=release, core_clearance_cm=clearances[0],
                    roller1_clearance_cm=clearances[1], roller2_clearance_cm=clearances[2],
                    spring_present=float(spring is not None), spring_length_cm=spring_length,
                    spring_inner_error_cm=inner_error, spring_outer_error_cm=outer_error)

    return measure


def exploded(scene, graph):
    objects = scene.objects
    ends = [objects[f'End support group {side}'] for side in (-1, 1)]
    rods = [objects[f'Guide roller {i}'] for i in (1, 2)]

    def measure(dg):
        end_a, end_b = (obj.evaluated_get(dg).matrix_world.translation for obj in ends)
        rod_a, rod_b = (obj.evaluated_get(dg).matrix_world.translation for obj in rods)
        if abs(rod_b.y - rod_a.y) > .771:
            require_range('Roller seats clear before the rods separate', end_b.z-end_a.z, 1.0, 6)
        return dict(end_spread_cm=end_b.z-end_a.z, rod_gap_cm=rod_b.y-rod_a.y,
                    slot_present=float('Web spool' in objects and
                                       'Fabric anchor spline' not in objects))

    return measure


RELATIONS = {'mechanism': mechanism, 'exploded': exploded}
