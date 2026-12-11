"""Check the geometry used by the renderer at frames and subframes."""
from math import hypot, pi, sqrt

from episode_mechanics import position, require_range


def coordinates(obj, graph):
    evaluated = obj.evaluated_get(graph)
    return [point.co.to_3d() for point in evaluated.data.splines[0].points]


def grip(scene, _graph):
    if scene.objects.get('Cell edge 0'):
        vertices = [scene.objects[f'Cell vertex {i}'] for i in range(4)]

        def diamond(graph):
            points = [position(vertex, graph) for vertex in vertices]
            for i, first in enumerate(points):
                end = points[(i+1)%4]
                require_range('Inextensible cell side', (end-first).length, 1.77999, 1.78001)
                a, b = coordinates(scene.objects[f'Cell edge {i}'], graph)
                require_range('Edge joins both orange nodes', (a-first).length+(b-end).length, 0, .00001)
            return dict(height=points[0].y-points[2].y, width=points[1].x-points[3].x)
        return diamond

    strands = [scene.objects[name] for name in ('+1 strand 0', '-1 strand 0')]
    eye = scene.objects.get('Pulling eye')
    tip = scene.objects.get('Cable end')

    def cylinder(graph):
        first, second = [coordinates(strand, graph) for strand in strands]
        a, b = first[0], first[-1]
        length = b.x-a.x
        radius = (hypot(a.y,a.z) + hypot(second[0].y,second[0].z)) / 2
        require_range('Mean helical strand length', hypot(length, 2*pi*.82*radius), 4.382, 4.384)
        require_range('Opposite weave clearance at crossing',
                      (a-second[0]).length, .06799, .06801)
        result = dict(length=length, radius=radius, axial_midpoint=(a.x+b.x)/2)
        if tip:
            tip_x = position(tip, graph).x
            require_range('Tip lies within mesh', tip_x - a.x, 1.5, 3)
            min_radius = min(hypot(point.y,point.z) for wire in (first,second) for point in wire)
            gap = min_radius - .031 - .395
            require_range('Strand surface clearance', gap, -.00001, .161)
            eye_x = coordinates(eye, graph)[0].x
            if abs(result['axial_midpoint']) > 1e-5:
                require_range('Loaded mesh and cable keep their axial overlap', tip_x-result['axial_midpoint'], .97999, .98001)
                require_range('Cable moves only after contact', gap, -.00001, .00001)
            result.update(tip_x=tip_x, gap=gap, eye_x=eye_x)
        if finger := scene.objects.get('Finger 1'):
            center = position(finger, graph).x
            opening = b.x
            ellipsoid = finger.matrix_world.to_scale()
            cross_section = ellipsoid.y * sqrt(max(0, 1-((center-opening)/ellipsoid.x)**2))
            result.update(finger_x=center, finger_exit=center-opening-ellipsoid.x,
                          finger_gap=radius-.034-.031-cross_section)
        return result
    return cylinder


RELATIONS = {
    relation: grip
    for relation in ('grip', 'tighten', 'release', 'diamond', 'tube', 'thread', 'transfer', 'hold')
}
