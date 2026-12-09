"""Read the glass angle and eye intercept from the evaluated scene."""
from mathutils import Vector

from episode_mechanics import require_range


def optics(scene, _graph):
    def sample(graph):
        hinge = scene.objects["Mirror and selector hinge"].evaluated_get(graph)
        eye = scene.objects["Fixed viewing point"].evaluated_get(graph).matrix_world.translation
        distances = {}
        for label, name in (("front", "Surface return"), ("back", "Coating return")):
            ray = scene.objects[name].evaluated_get(graph)
            tip = ray.matrix_world @ Vector((0, 0, 1))
            require_range("Return ends at the driver's longitudinal reference", tip.x, eye.x-.001, eye.x+.001)
            distances[label] = abs(tip.z - eye.z)
        return dict(pitch=hinge.rotation_euler.y, **distances)
    return sample


RELATIONS = {"optics": optics}
