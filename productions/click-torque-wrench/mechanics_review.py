"""Measure posed wrench parts against the source-reviewed qualitative relationships."""
from math import sin, cos

from episode_mechanics import relative_matrix, require_range


def wrench(scene, graph):
    head = scene.objects['Head relative to torque tube']
    body = scene.objects['Wrench body']
    seat = scene.objects['Rear spring seat']
    front = scene.objects['Front spring seat']
    block = scene.objects['Trip block']
    spring = scene.objects['Compression spring']
    other = scene.objects.get('Head relative to torque tube high')
    other_seat = scene.objects.get('Rear spring seat high')

    def sample(graph):
        angle = head.evaluated_get(graph).rotation_euler.z
        require_range('Head swings inside the tube', angle, -.0001, .111)
        x = head.evaluated_get(graph).matrix_world.translation.x
        require_range('Transverse pivot remains at the fixed station', x, -4.10001, -4.09999)
        tip_y = 3.515 * sin(angle) + .144 * cos(angle)
        require_range('Tail does not pass the theoretical bore', tip_y, .1439, .5301)
        span = relative_matrix(seat, body, graph).translation.x - relative_matrix(front, body, graph).translation.x
        coil = spring.evaluated_get(graph).data.splines[0].points
        coil_span = coil[-1].co.x - coil[0].co.x
        require_range('Coil length follows both seats', coil_span - span, -.181, -.179)
        block_angle = block.evaluated_get(graph).rotation_euler.z
        require_range('Block tips toward the release path', block_angle, -.721, .001)
        high = other.evaluated_get(graph).rotation_euler.z if other else 0.
        if other:
            require_range('High setting rear seat advances toward the spring',
                          seat.evaluated_get(graph).location.x - other_seat.evaluated_get(graph).location.x,
                          .459, .461)
            require_range('The high setting triggers after the low setting', angle-high, -.001, .111)
        return dict(bend=angle, stop_gap=.53-tip_y, spring_span=span, block_angle=block_angle, high=high)

    return sample


RELATIONS = {'wrench': wrench}
