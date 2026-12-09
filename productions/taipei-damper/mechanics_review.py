"""Read the roof displacements and telescoping damper geometry."""
from episode_mechanics import require_range
from mathutils import Vector


def response(scene, _graph):
    def sample(graph):
        left = scene.objects["Roof mass"].evaluated_get(graph).matrix_world.translation.x + 2.12
        right = scene.objects["Roof mass.001"].evaluated_get(graph).matrix_world.translation.x - 2.12
        mass = scene.objects["Mass added to right structure"].evaluated_get(graph).matrix_world.translation.x - 2.12
        return dict(left=left, right=right, mass=mass)
    return sample


def cylinders(scene, _graph):
    def sample(graph):
        lengths = []
        for number in range(8):
            suffix = f".{number:03d}" if number else ""
            casing, rod = [scene.objects[name + suffix].evaluated_get(graph)
                           for name in ("Primary hydraulic cylinder", "Chrome damper rod")]
            sleeve_end = casing.matrix_world @ Vector((0, 0, 1))
            rod_start = rod.matrix_world @ Vector((0, 0, -1))
            require_range("Exposed rod meets its cylinder", (sleeve_end-rod_start).length, 0, .002)
            require_range("Cylinder casing retains its length", 2*casing.matrix_world.to_scale().z, 1.338, 1.342)
            lengths.append(2*rod.matrix_world.to_scale().z)
        return dict(first=lengths[0], opposite=lengths[4])
    return sample


RELATIONS = {"response": response, "cylinders": cylinders}
