"""Independent checks on the instantiated lens cage and teaching drive."""
from math import pi, tau

from episode_mechanics import require_range


def flashes(scene, graph):
    rotor = scene.objects['Rotating lens cage']
    panels = sorted(
        (item.rotation_euler.z for item in rotor.children if item.name.startswith('Lens panel'))
    )
    require_range('Lens panel count', len(panels), 24, 24)
    for index, angle in enumerate(panels):
        require_range('Evenly spaced panel', angle-index*tau/24, -.0005, .0005)
    lamp = scene.objects['Continuous oil flame']
    initial = rotor.rotation_euler.z
    initial_energy = lamp.data.materials[0].node_tree.nodes['Principled BSDF'].inputs[
        'Emission Strength'].default_value

    def sample(depsgraph):
        angle = rotor.evaluated_get(depsgraph).rotation_euler.z
        seconds = (scene.frame_current + scene.frame_subframe) / 30
        require_range('One revolution per 120 seconds', angle-initial-seconds*tau/120,
                      -.0001, .0001)
        energy = lamp.data.materials[0].node_tree.nodes['Principled BSDF'].inputs[
            'Emission Strength'].default_value
        require_range('Continuously lit oil flame', energy, initial_energy-.001, initial_energy+.001)
        return {'phase':angle, 'count':len(panels)}
    return sample


def gearing(scene, graph):
    driving = scene.objects['Twelve-tooth drive pinion']
    driven = scene.objects['Thirty-six-tooth driven wheel']
    rotor = scene.objects['Rotating lens cage']
    weight = scene.objects['Weight']
    for name, gear, teeth in (('Driving pinion', driving, 12), ('Driven wheel', driven, 36)):
        count = sum(item.name.startswith('Spur tooth') for item in gear.children)
        require_range(name, count, teeth, teeth)
    initial = weight.location.z

    def sample(depsgraph):
        angle = driving.evaluated_get(depsgraph).rotation_euler.z
        out = driven.evaluated_get(depsgraph).rotation_euler.z
        cage = rotor.evaluated_get(depsgraph).rotation_euler.z
        drum = scene.objects['Winding drum'].evaluated_get(depsgraph).rotation_euler.z
        height = weight.evaluated_get(depsgraph).location.z
        require_range('Counterrotating 3:1 pair', angle+3*out-pi/12, -.0001, .0001)
        require_range('Fixed driven shaft', cage-out, -.0001, .0001)
        require_range('Drum coupled to drive shaft', drum-angle, -.0001, .0001)
        require_range('Descending weight follows clock', height-initial-angle*.80/4.4,
                      -.0001, .0001)
        return {'mass':height, 'cage_angle':cage}
    return sample


RELATIONS = {'flashes':flashes, 'gearing':gearing}
