"""Evaluate axis hierarchy and coupled geometry from the displayed Blender scene."""
from math import sin, tau

from mathutils import Vector

from episode_mechanics import position, require_range


def turbine(scene, graph):
    yaw = scene.objects['Turbine 1 yaw']
    rotor = scene.objects['Turbine 1 rotor']
    spokes = [scene.objects[f'Turbine 1 spoke {i}'] for i in range(3)]
    roots = [scene.objects[f'Turbine 1 pitch {i}'] for i in range(3)]
    flanges = [scene.objects[f'Turbine 1 blade flange {i}'] for i in range(3)]
    bearings = [scene.objects[f'Turbine 1 static bearing {i}'] for i in range(3)]

    def sample(depsgraph):
        for i, (spoke, root, flange, bearing) in enumerate(zip(spokes, roots, flanges, bearings)):
            if root.parent != spoke or rotor.parent != yaw:
                raise ValueError('Pitch and yaw require their own physical pivots')
            require_range('Equal spoke spacing', spoke.rotation_euler.x - i*tau/3, -.00001, .00001)
            pin = position(root, depsgraph)
            require_range('Blade axis passes through the visible hub bearing',
                          (pin-position(bearing, depsgraph, (0,0,.07))).length, 0, .0001)
            require_range('Visible flange starts against the bearing ring',
                          (pin-position(flange, depsgraph, (0,0,-.074))).length, 0, .0001)
            require_range('Pitch rotation keeps blade root coaxial',
                          (position(root, depsgraph, (0,0,.5))-position(spoke, depsgraph, (0,0,1.16))).length,
                          0, .0001)
        center = position(yaw, depsgraph)
        require_range('Yaw pivot stays on tower axis', (center-Vector((0,0,15))).length, 0, .0001)
        if any(abs(root.rotation_euler.z-roots[0].rotation_euler.z) > .0001 for root in roots):
            raise ValueError('The reference control uses collective pitch')
        return dict(spin=rotor.rotation_euler.x, pitch=roots[0].rotation_euler.z, heading=yaw.rotation_euler.z)

    return sample


def section(scene, graph):
    pivot = scene.objects['Section pivot']
    arrow = scene.objects['Relative flow before the section shaft']
    fixed = arrow.matrix_world.translation.copy()
    material_axis = Vector((0, 1, 0))
    direction = Vector((1.88, .88, 0)).normalized()

    def sample(depsgraph):
        require_range('Relative flow remains fixed for the comparison',
                      (position(arrow, depsgraph)-fixed).length, 0, .0001)
        heading = pivot.evaluated_get(depsgraph).matrix_world.to_3x3() @ material_axis
        require_range('Chord stays in the airfoil section', abs(heading.z), 0, .0001)
        return dict(incidence=heading.angle(direction), pitch=pivot.rotation_euler.z)

    return sample


RELATIONS = {'turbine': turbine, 'section': section}
