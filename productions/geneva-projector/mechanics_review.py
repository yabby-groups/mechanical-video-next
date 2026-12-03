"""Check evaluated angle, pin-slot alignment, and sprocket translation."""
from math import atan2, cos, pi, sin
from pathlib import Path
from runpy import run_path
from mathutils import Vector

from episode_mechanics import require_range

geometry = run_path(str(Path(__file__).with_name('motion.py')))
CENTER = geometry['CENTER']
PIN_ORBIT = geometry['PIN_ORBIT']
PIN_RADIUS = geometry['PIN_RADIUS']
SPROCKET_RADIUS = geometry['SPROCKET_RADIUS']


def heading(matrix):
    axis = matrix.to_3x3() @ Vector((1., 0., 0.))
    return atan2(axis.y, axis.x)


def linkage(scene, graph):
    driver = scene.objects['Input shaft']
    wheel = scene.objects['Geneva wheel']
    pin = scene.objects['Drive roller pin']
    cam = scene.objects['Holding cam and relief']
    slots = scene.objects['Four milled radial slots']
    film = scene.objects.get('Film frame datum')
    sprocket = scene.objects.get('Film sprocket hub')

    def motion(depsgraph):
        drive_matrix = driver.evaluated_get(depsgraph).matrix_world
        wheel_matrix = wheel.evaluated_get(depsgraph).matrix_world
        pin_point = pin.evaluated_get(depsgraph).matrix_world.translation
        angle, wheel_angle = heading(drive_matrix), heading(wheel_matrix)
        require_range('Measured input radius', (pin_point.xy - drive_matrix.translation.xy).length,
                      PIN_ORBIT - .0001, PIN_ORBIT + .0001)
        require_range('Measured two-shaft spacing', wheel_matrix.translation.x - drive_matrix.translation.x,
                      CENTER - .0001, CENTER + .0001)
        pin_local = wheel_matrix.inverted() @ pin_point
        pin_cross = min(abs(pin_local.x), abs(pin_local.y))
        active = abs(angle) < pi / 4
        if active:
            require_range('Pin remains centred between evaluated slot walls', pin_cross, 0, .00008)
            require_range('Pin can slide along the slot', max(abs(pin_local.x), abs(pin_local.y)), .98, 2.41)
        else:
            require_range('Concave lobe is coaxial with the holding arc', abs(cos(2 * wheel_angle)), 0, .0001)
        require_range('Slot half width is greater than pin radius', max(v.co.x for v in pin.data.vertices),
                      PIN_RADIUS - .0001, .2001)
        require_range('Four slot radial extent', max(v.co.x for v in slots.data.vertices), 2.41, 2.47)
        require_range('Holding arc outer radius', max(v.co.xy.length for v in cam.data.vertices), 1.165, 1.175)
        displacement = 0.
        if film:
            displacement = film.evaluated_get(depsgraph).matrix_world.translation.y
            require_range('Film speed and direction correspond to the sprocket rotation',
                          abs(sin(displacement / SPROCKET_RADIUS - wheel_angle)), 0., .0002)
            require_range('Sprocket coaxial with the slot wheel',
                          (sprocket.evaluated_get(depsgraph).matrix_world.translation.xy
                           - wheel_matrix.translation.xy).length, 0, .0001)
        return {'input': angle, 'output': wheel_angle, 'active': float(active),
                'pin_cross': pin_cross, 'film_travel': displacement}

    return motion


RELATIONS = {'linkage': linkage}
