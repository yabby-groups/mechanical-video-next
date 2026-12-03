"""Check the swinging arm around a fixed position and visible belt approach."""
from episode_mechanics import require_range


def pivot(scene, graph):
    hub = scene.objects['Fixed tensioner pivot']
    arm = scene.objects['Tensioner arm']
    roller = scene.objects['Free-running smooth roller']
    belt = scene.objects['Short belt run']

    def sample(graph):
        fixed = hub.evaluated_get(graph).matrix_world.translation
        hinge = arm.evaluated_get(graph).matrix_world.translation
        center = roller.evaluated_get(graph).matrix_world.translation
        require_range('Arm and fixed support are coaxial', (fixed - hinge).length, 0, 1e-4)
        require_range('Pulley center remains at a constant arm radius', (center - hinge).xy.length, 1.6499, 1.6501)
        flank = min(list(belt.data.vertices)[::4], key=lambda v: abs(v.co.x-center.x))
        gap = center.y - .63 - flank.co.y
        require_range('Pulley approaches belt from the back without material overlap', gap, -.018, .34)
        return {'gap': gap, 'height': center.y}

    return sample


RELATIONS = {'pivot': pivot}
