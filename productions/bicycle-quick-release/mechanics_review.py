"""Inspect the axial contacts in the evaluated section meshes."""

def clamp(scene, graph):
    def edge(name, fn, graph):
        obj = scene.objects[name].evaluated_get(graph)
        return fn((obj.matrix_world @ vertex.co).x for vertex in obj.data.vertices)

    forks = [obj.name for obj in scene.objects if obj.name.startswith("Fork dropout")]
    left, right = sorted(forks, key=lambda name: edge(name, min, graph))

    def measure(graph):
        return {
            "left_gap": edge(left, min, graph) - edge("Clamping face", max, graph),
            "right_gap": edge("Nut contact face", min, graph) - edge(right, max, graph),
            "cam_gap": edge("Cam follower", min, graph) - edge("Eccentric cam", max, graph),
        }
    return measure


RELATIONS = {"clamp": clamp}
