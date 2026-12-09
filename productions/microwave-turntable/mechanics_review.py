"""Verify the tracked points stay on the turning plate."""
from episode_mechanics import require_range


def orbit(scene, _graph):
    def sample(graph):
        center, edge = [scene.objects[name].evaluated_get(graph).matrix_world.translation
                        for name in ("Tracked portion marker", "Tracked portion marker.001")]
        axis = scene.objects["Glass turntable spindle"].evaluated_get(graph)
        shaft = axis.matrix_world.translation
        require_range("Center portion stays on the drive axis", (center.xy-shaft.xy).length, 0, .002)
        require_range("Rim portion stays at one radius", (edge.xy-shaft.xy).length, .929, .933)
        return dict(angle=axis.rotation_euler.z, center=center.x, edge=edge.x)
    return sample


RELATIONS = {"orbit": orbit}
