"""Carry the same driven angle and visual anchors through the edit."""
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
source = runpy.run_path(HERE / 'scene.py', init_globals={
    name: globals()[name] for name in ('check_mechanics',) if name in globals()
})
base_build = source['build']
ease, observe = source['ease'], source['observe']
state = source['state']
pitch_radius = source['SPROCKET_RADIUS']
PITCH = source['PITCH']

from mathutils import Vector
from transition_motion import drive_angle

OPENING = ((1.90, .45, 1.48), (2.72, -1.98, 4.42), 13.9, 43, .51, .55)
ASSEMBLY = ((1.64, -.14, 1.05), (1., -2.5, 3.4), 13.2, 48, .51, .57)
PIN_CLOSE = ((1.77, -.18, .98), (.05, -.28, 3.), 9.65, 53, .51, .56)
LOCK = ((1.64, 0., 1.), (-.23, -.74, 3.4), 9.4, 49, .51, .56)
FEED = ((3.59, .7, 2.25), (2.20, -1.80, 3.75), 10.75, 44, .52, .54)


def steer(camera, start, finish, factor):
    anchor = Vector(start[0]).lerp(Vector(finish[0]), factor)
    before = Vector(start[1]).normalized()
    after = Vector(finish[1]).normalized()
    direction = before.lerp(after, factor)
    distance, lens, x, y = (a + (b - a) * factor for a, b in zip(start[2:], finish[2:], strict=True))
    observe(camera, anchor, direction, distance, lens, screen=(x, y))


def upper_assembly(scene):
    parts = [obj for obj in scene.objects if obj.name.startswith((
        'Film frame datum', 'Gate guide rail', 'Stationary frame reference', 'Projection lens barrel',
        'Intermittent shaft', 'Film sprocket hub', 'Perforation shoulder', 'Perforation tooth',
        'Sprocket hub inset', 'Output index',
    ))]
    return [(obj, obj.location.copy()) for obj in parts]


def move_upper(parts, output, amount):
    # A diagrammatic withdrawal along the shaft, then away from the working plane.
    side = ease(amount, .13, 1.)
    lift = ease(amount, 0., .68)
    travel = Vector((7.8 * side, 0., 2.30 * lift))
    for obj, location in parts:
        offset = output.rotation_euler.to_matrix().inverted() @ travel if obj.parent == output else travel
        obj.location = location + offset


def reveal_controls(parts):
    """Give the cutaway layer its own opacity while keeping the original materials elsewhere."""
    instances = {}
    for item, _ in parts:
        for obj in (item, *item.children_recursive):
            for slot in obj.material_slots:
                if slot.material is None:
                    continue
                key = slot.material.name
                if key not in instances:
                    material = slot.material.copy()
                    alpha = material.node_tree.nodes.get('Principled BSDF').inputs['Alpha']
                    instances[key] = (material, alpha)
                slot.link = 'OBJECT'
                slot.material = instances[key][0]
    return [alpha for _, alpha in instances.values()]


def extend_film(strip):
    # Reuse the repeating frame motif and perforation pitch upstream.
    shift = 60 * PITCH
    parts = list(strip.children)
    limits = {}
    for obj in parts:
        role = obj.name.split('.')[0]
        limits[role] = max(limits.get(role, float('-inf')), obj.location.y)
    for obj in parts:
        role = obj.name.split('.')[0]
        if role == 'Film edge rail':
            obj.scale.y += shift / 17.68
            obj.location.y += shift / 2
        elif obj.location.y <= 0 < obj.location.y + shift - limits[role] - .0001:
            copy = obj.copy()
            obj.users_collection[0].objects.link(copy)
            copy.location.y += shift


def build(shot):
    # The first frame of the exploded view still shows the complete installation.
    base = 0 if shot == 1 else shot
    scene, original_pose, measure = base_build(base)
    driver = scene.objects['Input shaft']
    wheel = scene.objects['Geneva wheel']
    cam = scene.objects['Holding cam and relief']
    wheel_body = scene.objects['Four milled radial slots']
    strip = scene.objects.get('Film frame datum')
    upper = upper_assembly(scene) if shot in (1, 4) else []
    if shot in (4, 5):
        extend_film(strip)
    opacity = reveal_controls(upper) if shot == 4 else []

    def pose(seconds):
        original_pose(seconds)
        angle = drive_angle(shot, seconds)
        _, wheel_angle = state(angle)
        driver.rotation_euler.z = angle
        wheel.rotation_euler.z = wheel_angle
        if shot == 1:
            separation = ease(seconds, 1.45, 4.0) * (1 - ease(seconds, 8.25, 10.75))
            driver.location.x = -1.22 * separation
            cam.location.z = .86 * separation
            wheel_body.location.z = .35 * separation
            split_view = ((1.64 - .56*separation, -.14, 1.05 + .26*separation),
                          (1., -2.5, 3.4), 13.2 + 1.35*separation, 48, .51, .57)
            steer(scene.camera, OPENING, split_view, ease(seconds, .08, 2.90))
            move_upper(upper, wheel, ease(seconds, .18, 2.80))
        elif shot == 2:
            steer(scene.camera, ASSEMBLY, PIN_CLOSE, ease(seconds, .30, 3.95))
        elif shot == 3:
            steer(scene.camera, PIN_CLOSE, LOCK, ease(seconds, .16, 1.60))
        elif shot == 4:
            steer(scene.camera, LOCK, FEED, ease(seconds, .06, 4.40))
            reveal = ease(seconds, .26, 2.65)
            for alpha in opacity:
                alpha.default_value = reveal
        elif shot == 5:
            wide = ((1.90, .45, 1.48), (2.72, -1.98, 4.42), 15.25, 43, .51, .55)
            steer(scene.camera, FEED, wide, ease(seconds, .08, 2.70))
        if strip:
            strip.location.y = wheel_angle * pitch_radius

    return scene, pose, measure


if __name__ == '__main__':
    main = source['main']
    main.__globals__['build'] = build
    main()
