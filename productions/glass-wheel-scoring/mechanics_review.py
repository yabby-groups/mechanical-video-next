"""Read the wheel and glass fracture demonstration from Blender geometry."""
from episode_mechanics import position


def score(scene, _graph):
    wheel = scene.objects["Wheel rotor"]
    rim = scene.objects["Carbide bevel"]
    score_line = scene.objects["Surface score"]
    glass = scene.objects["Pane 0 side -1"]

    def read(graph):
        center = position(wheel,graph)
        radius = max(vertex.co.xy.length for vertex in rim.data.vertices)
        top = max(vertex.co.z for vertex in glass.evaluated_get(graph).data.vertices)
        extent = score_line.scale.y
        return {
            "contact": center.z-radius-top,
            "roll_error": center.y+2.24+wheel.rotation_euler.x*radius,
            "extent": extent,
            "visible": float(not score_line.hide_render),
        }
    return read


def fracture(scene, _graph):
    left = scene.objects["Pane 0 side -1"]
    right = scene.objects["Pane 0 side 1"]

    def read(graph):
        lverts = left.evaluated_get(graph).data.vertices
        rverts = right.evaluated_get(graph).data.vertices
        center = max(v.co.z for v in lverts)
        gaps = [r.co.x-l.co.x for l,r in zip(lverts,rverts)]
        cut_edge = gaps[69:92]
        return {
            "outer_bend": center-min(v.co.z for v in lverts),
            "opening": gaps[0],
            "deep_gap": gaps[68],
            "released": float(gaps[68]>.001),
            "open_nodes": float(sum(gap>.001 for gap in cut_edge)),
        }
    return read


def loading(scene, _graph):
    panels = [scene.objects[f"Pane {i} side {side}"] for i in range(2) for side in (-1,1)]

    def gap(i,graph):
        left = panels[2*i].evaluated_get(graph).data.vertices
        right = panels[2*i+1].evaluated_get(graph).data.vertices
        return right[0].co.x-left[0].co.x

    return lambda graph: {"compression":gap(0,graph),"tension":gap(1,graph)}


RELATIONS = {"score":score,"fracture":fracture,"loading":loading}
