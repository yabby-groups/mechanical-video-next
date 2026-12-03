"""Measure the teaching model's seal, valve positions and shown flow paths."""
from episode_mechanics import require_range


def pneumatic(scene, graph):
    roots = [scene.objects['Pump']]
    if 'Comparison' in scene.objects:
        roots.append(scene.objects['Comparison'])
    assemblies = []
    for root in roots:
        parts = {obj.name.split('.')[0]: obj for obj in root.children_recursive}
        diameter = parts['piston gasket'].dimensions.x
        require_range('Gasket reaches the teaching bore', diameter, .978, .982)
        assemblies.append((parts, [obj for obj in root.children if obj.name.startswith('flow marker')]))

    def sample(graph):
        readings = []
        for parts, markers in assemblies:
            z = parts['piston'].evaluated_get(graph).matrix_world.translation.z
            require_range('Piston remains inside its working envelope', z, 1.149, 6.401)
            gate = parts.get('outlet check disk')
            fill = parts.get('intake shutter')
            opening = gate.evaluated_get(graph).location.x - .84 if gate else 0.
            lift = gate.evaluated_get(graph).location.z - .85 if gate else 0.
            intake = fill.evaluated_get(graph).location.z - 1.06 if fill else 0.
            visible = [item.evaluated_get(graph).location.x for item in markers if not item.hide_render]
            outlet = float(any(x > .38 for x in visible))
            require_range('Outlet markers require an open path', outlet if opening < .10 and lift < .40 else 0, 0, 0)
            require_range('Inlet and outlet do not open together', min(opening, intake), -.001, .015)
            readings.append((z, opening, lift, intake, outlet))
        if len(readings) > 1:
            require_range('Comparison holds piston displacement constant', readings[0][0]-readings[1][0], -.0001, .0001)
        z, opening, _, intake, outlet = readings[0]
        other = readings[-1]
        return dict(piston=z, gate=opening, intake=intake, outlet=outlet,
                    other_gate=other[1], other_removed=other[2], other_outlet=other[4])

    return sample


RELATIONS = {'pneumatic': pneumatic}
