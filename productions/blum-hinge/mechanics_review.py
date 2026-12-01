"""Evaluate the shared Blender pin axes and the visible cabinet comparison."""

from mathutils import Vector

from episode_mechanics import position, require_range


def linkage(scene, graph):
    link_axes = [obj for obj in scene.objects if ' moving axis' in obj.name]
    door_axes = [obj for obj in scene.objects if obj.name.startswith('Door joint ')]
    if not link_axes or len(link_axes) != len(door_axes):
        raise ValueError('Every illustrated link needs a pair of pin axes')
    pairs = list(zip(sorted(link_axes, key=lambda obj: obj.name),
                     sorted(door_axes, key=lambda obj: obj.name), strict=True))
    door = scene.objects['Door carrier']
    fixed = scene.objects.get('Fixed-axis door carrier')

    def motion(depsgraph):
        largest = max((position(a, depsgraph) - position(b, depsgraph)).length for a, b in pairs)
        require_range('Closed linkage pin axes', largest, 0, .00004)
        matrix = door.evaluated_get(depsgraph).matrix_world
        corners = [matrix @ Vector((.10, y, 2.1)) for y in (-.61, -.07)]
        origin = door.parent.matrix_world.translation
        clearance = min(corner.x - origin.x for corner in corners)
        require_range('Modeled door clearance along the cabinet side', clearance, .035, 3)
        values = {'pin_error': largest, 'clearance': clearance}
        if fixed:
            edge = position(fixed, depsgraph, (.10, -.07, 2.1))
            values['fixed_edge_x'] = edge.x - fixed.parent.matrix_world.translation.x
            values['fixed_edge_y'] = edge.y
        return values

    return motion


RELATIONS = {'linkage': linkage}
