"""Check evaluated parts and the teaching overlays against the source relations."""
from math import hypot

from episode_mechanics import position, require_range


def orbit(scene, _graph):
    fixed = scene.objects['Fixed wrap']
    moving = scene.objects['Orbiting wrap']

    def sample(graph):
        offset = position(moving, graph) - position(fixed, graph)
        direction = moving.evaluated_get(graph).matrix_world.to_3x3().col[0]
        require_range('Constant offset between the scroll centers', hypot(offset.x, offset.y), .565, .568)
        require_range('Witness on the moving wrap keeps its heading', direction.x, -1.001, -.999)
        return {'x': offset.x, 'y': offset.y}

    return sample


def drive(scene, _graph):
    pin = scene.objects['Offset driving pin']
    shaft = scene.objects['Main shaft through the motor rotor']
    receiver = scene.objects['Orbiting plate back and pin receiver']

    def sample(graph):
        pin_center = position(pin, graph)
        center = pin_center - position(shaft, graph)
        offset = pin_center - position(receiver, graph)
        require_range('Pin is eccentric to the main shaft', hypot(center.x, center.y), .565, .568)
        require_range('Pin stays coaxial with the moving seat', hypot(offset.x, offset.y), 0, 1e-5)
        return {'pin_x': center.x, 'pin_y': center.y}

    return sample


def guides(scene, _graph):
    lower_key = scene.objects['Housing key, X slide']
    upper_key = scene.objects['Orbiting key, Y slide']
    lower_face = scene.objects['Fixed X guide face']
    upper_face = scene.objects['Orbiting Y guide face']

    def sample(graph):
        lower = position(lower_key, graph) - position(lower_face, graph)
        upper = position(upper_key, graph) - position(upper_face, graph)
        require_range('Fixed guide confines housing key across its slot', lower.y, .249, .251)
        require_range('Moving guide confines orbiting key across its slot', upper.x, .249, .251)
        require_range('Housing key remains along the guide faces', abs(lower.x), 0, .58)
        require_range('Orbiting key remains along the guide faces', abs(upper.y), 0, .58)
        return {'travel_x': lower.x, 'travel_y': upper.y}

    return sample


def pocket_area(obj):
    polygon = [v.co for v in obj.data.vertices[:len(obj.data.vertices) // 2]]
    return abs(sum(a.x*b.y - a.y*b.x for a,b in zip(polygon, polygon[1:] + polygon[:1]))) / 2


def pockets(scene):
    return [obj for obj in scene.objects if obj.name.startswith('Section through refrigerant pocket')]


def intake(scene, _graph):
    def sample(_current_graph):
        areas = [pocket_area(obj) for obj in pockets(scene) if obj.data.materials[0].name.startswith('Traced')]
        require_range('A single green pocket is tracked once the inlet closes', len(areas), 0, 1)
        return {'area': sum(areas)}

    return sample


def compression(scene, _graph):
    traced = intake(scene, _graph)
    previous = float('inf')

    def sample(graph):
        nonlocal previous
        area = traced(graph)['area']
        require_range('Traced cross section stays a positive enclosed region', area, 4.8, 7.0)
        if area > previous + .012:
            raise ValueError('The displayed working pocket grows during the compression shot')
        previous = area
        return {'area': area}

    return sample


def discharge(scene, _graph):
    aperture = scene.objects['Discharge aperture overlay']
    vertices = aperture.data.vertices
    local_center = tuple(sum(vertex.co[axis] for vertex in vertices) / len(vertices) for axis in range(3))
    exhaust = scene.objects['Refrigerant flow in the central port']
    inlet = scene.objects['Refrigerant supply at the outer edge']

    def sample(graph):
        shown = not exhaust.hide_render
        center = position(aperture, graph, local_center)
        if shown:
            offset = position(exhaust, graph) - center
            require_range('Discharge marker remains centered on the outlet', hypot(offset.x, offset.y), 0, 1e-6)
            require_range('Merged region stays unfilled during discharge', len(pockets(scene)), 0, 0)
        intake_shown = not inlet.hide_render
        if intake_shown:
            offset = position(inlet, graph) - center
            require_range('Intake cue lies away from the central outlet', hypot(offset.x, offset.y), 2.5, 3.5)
            if not shown:
                raise ValueError('Concurrent intake cue requires the discharge state')
        return {'outlet': float(shown), 'intake': float(intake_shown)}

    return sample


RELATIONS = {
    'orbit': orbit, 'drive': drive, 'guides': guides, 'intake': intake,
    'compression': compression, 'discharge': discharge,
}
