"""Read the actual posed bowl and evaluated section model."""
from episode_mechanics import require_range


def trap(scene, graph):
    ceramic = scene.objects['Ceramic trapway section'].evaluated_get(graph)
    xs = [vertex.co.x for vertex in ceramic.data.vertices]
    zs = [vertex.co.z for vertex in ceramic.data.vertices]
    _, crest = max(zip(zs, xs))
    require_range('Bend crests between its inlet and outlet', crest, .10, .78)
    require_range('Glazed drain is below the water in the bowl', min(zs), -.48, -.30)
    if not min(xs) < 0 < max(xs):
        raise ValueError('A single section should connect both sides of the trap')
    bowl = scene.objects['Bowl water surface']
    water = scene.objects['Continuous water column']
    state = ceramic.get('resting_surface', 0.)
    require_range('Resting surface is close to modeled crest invert', state, 1.32, 1.37)

    def sample(depsgraph):
        left = bowl.evaluated_get(depsgraph)
        column = water.evaluated_get(depsgraph)
        level = left.matrix_world.translation.z
        wet = [vertex.co for vertex in column.data.vertices]
        fill = column.get('arc_fraction', 0.)
        if fill > .99:
            require_range('Full water reaches the outlet', min(v.z for v in wet), -.47, -.30)
            require_range('Full water rises over the bend', max(v.z for v in wet), 1.55, 1.64)
        return {'bowl_level': level, 'full_length': fill, 'outlet_height': min(zs)}
    return sample


RELATIONS = {'trap': trap}
