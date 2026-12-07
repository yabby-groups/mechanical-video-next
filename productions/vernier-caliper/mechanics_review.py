"""Read the contact faces and both rows of ticks from evaluated geometry."""
from mathutils import Vector

from episode_mechanics import require_range, surface_hit

SCALE = .05


def bounds(obj, graph, axis):
    evaluated = obj.evaluated_get(graph)
    points = [(evaluated.matrix_world @ vertex.co)[axis] for vertex in evaluated.data.vertices]
    return min(points),max(points)


def mid_x(obj, graph):
    low, high = bounds(obj, graph, 0)
    return (low+high)/2


def gauge(scene, graph, kind):
    is_diagram = kind in {'pitch','align'}
    main_prefix = 'Diagram main tick' if is_diagram else 'Main tick'
    vernier_prefix = 'Diagram vernier tick' if is_diagram else 'Vernier tick'
    scale = .20 if is_diagram else SCALE
    main0, main1 = (scene.objects[f'{main_prefix} {i}'] for i in (0,1))
    zero, first = (scene.objects[f'{vernier_prefix} {i}'] for i in (0,1))
    selected = {'pin':(7,26),'integer':(7,26),'pitch':(1,2),'align':(7,14),
                'result':(7,26),'zero':(0,0),'bore':(12,48)}[kind]
    chosen = scene.objects[f'{vernier_prefix} {selected[0]}']
    corresponding = scene.objects[f'{main_prefix} {selected[1]}']
    require_range('Main increment', (mid_x(main1,graph)-mid_x(main0,graph))/scale,.999,1.001)

    def sample(depsgraph):
        travel = (mid_x(zero,depsgraph)-mid_x(main0,depsgraph))/scale
        pitch = (mid_x(first,depsgraph)-mid_x(zero,depsgraph))/scale
        require_range('Vernier graduation spacing',pitch,1.949,1.951)
        require_range('Nonnegative measuring travel',travel,-.001,150.001)
        alignment = (mid_x(chosen,depsgraph)-mid_x(corresponding,depsgraph))/scale
        clearance = travel
        touch_gap = 0.
        if not is_diagram:
            left = bounds(scene.objects['Fixed outer jaw'],depsgraph,0)[1]
            right = bounds(scene.objects['Moving outer jaw'],depsgraph,0)[0]
            clearance = (right-left)/scale
            require_range('Slider follows opening of the outer jaws',clearance-travel,-.001,.001)
            if 'Gauge pin' in scene.objects:
                pin_left, pin_right = bounds(scene.objects['Gauge pin'],depsgraph,0)
                require_range('Fixed outer face touches the pin', (pin_left-left)/scale,-.001,.001)
                touch_gap = (right-pin_right)/scale
                require_range('Moving face does not cross the pin',touch_gap,-.001,20)
            if kind == 'zero':
                chip = scene.objects['Chip']
                if not chip.hide_render:
                    _, chip_edge = bounds(chip,depsgraph,0)
                    require_range('Contaminated jaw stops against chip', (right-chip_edge)/scale,-.001,20)
            if kind == 'bore':
                inner_left = bounds(scene.objects['Fixed inside measuring tip'],depsgraph,0)[0]
                inner_right = bounds(scene.objects['Moving inside measuring tip'],depsgraph,0)[1]
                require_range('Inside measuring faces follow travel',
                              (inner_right-inner_left)/scale-travel,-.001,.001)
                bore = scene.objects['Bronze bushing']
                origin = Vector((.615, 1.22, .00))
                bore_left = surface_hit(bore,depsgraph,origin,Vector((-1,0,0))).x
                bore_right = surface_hit(bore,depsgraph,origin,Vector((1,0,0))).x
                require_range('Fixed inside jaw stays at the left bore tangent',
                              (bore_left-inner_left)/scale,-.001,.001)
                touch_gap = (bore_right-inner_right)/scale
                require_range('Moving inside jaw stays within the bore width',touch_gap,-.001,25)
        return dict(travel=travel,jaw_clearance=clearance,alignment=alignment,pitch=pitch,touch_gap=touch_gap)

    return sample


def verifier(kind):
    return lambda scene, graph: gauge(scene, graph, kind)


RELATIONS = {kind:verifier(kind) for kind in ('pin','integer','pitch','align','result','zero','bore')}
