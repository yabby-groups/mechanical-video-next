"""Evaluate the teaching animation's actual Blender objects, not its authored readings.

Distances and pressures are diagram units; they are not vehicle specifications.
"""
from episode_mechanics import position, require_range


def valve(scene, _graph):
    pipe = scene.objects['管压 current pressure']
    tank = scene.objects['储气压力 current pressure']
    cylinder = scene.objects['缸压 current pressure']
    rod = scene.objects['Brake-cylinder output rod']
    slide = scene.objects['Section valve slide']

    def inspect(graph):
        p, a, c = (obj.evaluated_get(graph).scale.x for obj in (pipe, tank, cylinder))
        x = position(rod, graph).x
        require_range('pressure bar', min(p, a, c), .007, 1.91)
        require_range('cylinder rod follows pressure', x - (4.7 + .42*c/1.9), -.002, .002)
        return {'pipe': p, 'tank': a, 'cylinder': c, 'rod': x,
                'slide': position(slide, graph).x}
    return inspect


def gear(scene, _graph):
    piston = scene.objects['Brake piston']
    rod = scene.objects['Piston rod']
    lever = scene.objects['Brake lever']
    link = scene.objects['Brake rigging link']
    pivot = scene.objects['Lever fulcrum']
    shoe = scene.objects['Brake shoe']
    wheel = scene.objects['Wheel web']

    def inspect(graph):
        pivot_pos = position(pivot, graph)
        upper = position(lever, graph, (0, 0, -.5))
        lower = position(lever, graph, (0, 0, .5))
        rod_a, rod_b = position(rod, graph, (0, 0, -.5)), position(rod, graph, (0, 0, .5))
        link_a, link_b = position(link, graph, (0, 0, -.5)), position(link, graph, (0, 0, .5))
        require_range('rod meets piston', (rod_a-position(piston, graph)).length, 0, .002)
        require_range('rod meets lever', (rod_b-upper).length, 0, .002)
        require_range('link meets lever', (link_a-lower).length, 0, .002)
        require_range('lever upper arm', (upper-pivot_pos).length, .569, .573)
        require_range('lever lower arm', (lower-pivot_pos).length, .729, .733)
        gap = position(shoe, graph).x-position(wheel, graph).x
        require_range('shoe remains outside tread', gap, -.001, .30)
        return {'piston': position(piston, graph).x, 'shoe_gap': gap,
                'rod_length': (rod_b-rod_a).length, 'link_length': (link_b-link_a).length}
    return inspect


def direct(scene, _graph):
    wagon = scene.objects['Wagon chassis']
    shoe = scene.objects['Straight-air brake shoe']
    stem = scene.objects['Train pipe flex']
    air = [o for o in scene.objects if o.name.startswith('Air sent from the engine')]
    def inspect(graph):
        gap = position(wagon, graph).x-2.84
        shoe_x = position(shoe, graph).x-position(wagon, graph).x
        require_range('direct brake wagon gap', gap, -.001, 1.301)
        require_range('direct brake shoe relative to wagon', shoe_x, -1.781, -1.719)
        return {'gap': gap, 'shoe_relative': shoe_x, 'hose_connected': float(not stem.hide_render),
                'air_visible': float(any(not obj.hide_render for obj in air))}
    return inspect


def train(scene, _graph):
    locomotive = scene.objects['Locomotive']
    first, second = scene.objects['Freight 1'], scene.objects['Freight 2']
    roots = [locomotive] + [scene.objects[f'Freight {i}'] for i in range(1, 17)
                           if f'Freight {i}' in scene.objects]
    shoes = []
    for root in roots:
        candidates = [o for o in root.children if o.name.startswith(root.name+' brake shoe')]
        shoes.append(candidates[0] if candidates else None)
    stamps = {o.parent.name: o for o in scene.objects
              if o.name.startswith('Local brake application marker') and o.parent}
    vents = [o for o in scene.objects if o.name.startswith('Exhaust air tracer')]
    trace = scene.objects.get('Travelling brake command')
    charging = [o for o in scene.objects if o.name.startswith('Air visibly charges a local vessel')]
    def inspect(graph):
        first_gap = position(locomotive, graph).x-position(first, graph).x-11.4
        second_gap = position(first, graph).x-position(second, graph).x-11.4
        require_range('illustrative coupler separation', first_gap, -.201, 1.0)
        require_range('illustrative hose separation', second_gap, -.201, 2.751)
        def shoe_x(i):
            return shoes[i].evaluated_get(graph).location.x if shoes[i] else 0.0
        return {'first_gap': first_gap, 'second_gap': second_gap,
                'front_shoe': shoe_x(0), 'rear_shoe': shoe_x(len(roots)-1),
                'front_brake': float(not stamps[roots[0].name].hide_render) if roots[0].name in stamps else 0.0,
                'rear_brake': float(not stamps[roots[-1].name].hide_render) if roots[-1].name in stamps else 0.0,
                'vent_count': float(sum(not o.hide_render for o in vents)),
                'charging_count': float(sum(not o.hide_render for o in charging)),
                'command_visible': float(trace is not None and not trace.hide_render),
                'command_relative': position(trace, graph).x-position(locomotive, graph).x if trace else 0.0}
    return inspect


RELATIONS = {'train': train, 'direct': direct, 'valve': valve, 'gear': gear}
