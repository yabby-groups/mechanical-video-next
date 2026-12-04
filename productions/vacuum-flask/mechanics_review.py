"""Check modeled interfaces on evaluated wall and closure geometry."""
from math import hypot
from episode_mechanics import require_range


def insulated_shell(scene, graph):
    root = next(obj for obj in scene.objects
                if obj.name in {'Dewar section', 'vacuum flask', 'silvered flask section'})
    parts = {obj.name: obj for obj in root.children}

    def radial_range(name, lower_z, upper_z):
        mesh = parts[name].evaluated_get(graph).data
        radii = [hypot(vertex.co.x, vertex.co.y) for vertex in mesh.vertices
                 if lower_z <= vertex.co.z <= upper_z]
        return min(radii), max(radii)

    outside, _ = radial_range('outer wall', .24, 3.03)
    _, inside = radial_range('inner wall', .50, 2.95)
    gap = outside - inside
    require_range('Walls remain apart away from the neck', gap, .105, .115)
    bridge_min, bridge_max = radial_range('neck bridge', 3.76, 3.83)
    inner_min, inner_max = radial_range('inner wall', 3.76, 3.83)
    outer_min, outer_max = radial_range('outer wall', 3.76, 3.83)
    if not inner_min < bridge_min < inner_max < outer_min < bridge_max < outer_max:
        raise ValueError('Neck bridge must meet both shell walls')

    def sample(depsgraph):
        return {'wall_gap': gap}

    return sample


def stopper(scene, graph):
    root = scene.objects['vacuum flask']
    plug = scene.objects['stopper insert']
    seat = scene.objects['stopper seat']
    cup = scene.objects['outer cup']

    def vertical_extents(obj, depsgraph):
        shape = obj.evaluated_get(depsgraph)
        points = [(shape.matrix_world @ vertex.co).z for vertex in shape.data.vertices]
        return min(points), max(points)

    if max(hypot(vertex.co.x, vertex.co.y) for vertex in plug.data.vertices) > .35:
        raise ValueError('Stopper insert must fit the bottle throat')

    def sample(depsgraph):
        body_top = root.evaluated_get(depsgraph).matrix_world.translation.z + 3.82
        gap = vertical_extents(seat, depsgraph)[0] - body_top
        lowest, _ = vertical_extents(cup, depsgraph)
        require_range('Stopper travel is upward from the seat', gap, -.0001, .891)
        require_range('Cup stays above the bench', lowest, .035, 9)
        return {'stopper_gap': gap, 'cup_height': lowest}

    return sample


def preparation_stopper(scene, graph):
    bottle = scene.objects['vacuum flask']
    insert = scene.objects['stopper insert']
    seat = scene.objects['stopper seat']
    if max(hypot(vertex.co.x, vertex.co.y) for vertex in insert.data.vertices) > .35:
        raise ValueError('Stopper insert must fit the bottle throat')

    def sample(depsgraph):
        world = bottle.evaluated_get(depsgraph).matrix_world
        center = world.translation
        top = center.z + 3.82
        shape = seat.evaluated_get(depsgraph)
        lateral = hypot(shape.matrix_world.translation.x-center.x,
                        shape.matrix_world.translation.y-center.y)
        underside = min((shape.matrix_world @ vertex.co).z for vertex in shape.data.vertices)
        gap = underside - top
        if lateral < .03:
            require_range('Aligned stopper clears the mouth until it seats', gap, -.0001, .891)
        return {'lateral_distance': lateral, 'seat_gap': gap}

    return sample


RELATIONS = {'insulated-shell': insulated_shell, 'stopper': stopper,
             'preparation-stopper': preparation_stopper}
