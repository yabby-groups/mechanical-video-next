"""Independent observations of the evaluated presentation objects."""
from episode_mechanics import require_range


def transmission(scene, graph):
    carriers = [obj for obj in scene.objects if obj.name.startswith('Carrier motion')]
    carrier = carriers[-1]
    children = {obj.name.split('.')[0]: obj for obj in carrier.parent.children}
    left, right = children['Left output'], children['Right output']
    seats = [obj for obj in carrier.children if obj.name.startswith('Spider pin seat')]
    spiders = [seat.children[0] for seat in sorted(seats, key=lambda part: '-1' not in part.name)]

    def motion(depsgraph):
        case = carrier.evaluated_get(depsgraph).rotation_euler.x
        a = left.evaluated_get(depsgraph).rotation_euler.x
        b = right.evaluated_get(depsgraph).rotation_euler.x
        error = abs(a + b - 2*case)
        require_range('Average of output angles', error, 0, .00003)
        angles = [part.evaluated_get(depsgraph).rotation_euler.z for part in spiders]
        error = abs(sum(angles))
        require_range('Opposed pinions share a cross pin', error, 0, .00003)
        require_range('Travel of visible spider follows side gear difference',
                      abs(angles[1] * 10 - (b-a) * 8), 0, .00006)
        return {'carrier': case, 'left': a, 'right': b, 'spider': angles[1]}

    return motion


RELATIONS = {'transmission': transmission}
