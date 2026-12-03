"""Evaluate the separation of swivel and wheel axes in the native scene."""
from math import cos, sin
from episode_mechanics import require_range


def caster(scene, graph):
    root = scene.objects['Caster']
    fork = scene.objects['Caster swivel axis']
    axle = scene.objects['Caster wheel axle']

    def sample(graph):
        pivot = root.evaluated_get(graph).matrix_world.translation
        swivelling = fork.evaluated_get(graph)
        centre = axle.evaluated_get(graph).matrix_world.translation
        yaw = swivelling.rotation_euler.z
        require_range('Fork remains coaxial with mounting axis',
                      (swivelling.matrix_world.translation - pivot).length, 0, .0001)
        require_range('Tread radius remains tangent to the nominal ground plane', centre.z, .9999, 1.0001)
        require_range('Caster arm follows its authored radius',
                      (centre - pivot).xy.length, .8299, .8301)
        require_range('Wheel trails along the rolling direction',
                      (centre.x - pivot.x) * cos(yaw) + (centre.y - pivot.y) * sin(yaw), -.8301, -.8299)
        return {'yaw': yaw, 'distance': pivot.x, 'height': centre.z,
                'roll': axle.evaluated_get(graph).rotation_euler.y}

    return sample


RELATIONS = {'caster': caster}
