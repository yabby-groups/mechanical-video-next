"""Check the evaluated tube mouth, reservoir, headward column and beak contact."""
from episode_mechanics import position, require_range


def bird_cycle(scene, _graph):
    objs = scene.objects
    mouth = objs["Tube mouth reference"]
    belly = objs["Belly center"]
    surface = objs["Belly free surface"]
    beak = objs["Beak contact reference"]
    column = objs["Working liquid in the tube"]
    liquid = objs["Working liquid in the belly"]
    water = objs.get("Cup water surface")
    top_ring = [vertex.index for vertex in liquid.data.vertices[-49:]]

    def measure(graph):
        evaluated = liquid.evaluated_get(graph)
        level = position(surface, graph).z
        require_range("Free surface stays horizontal while the belly rotates",
                      max(abs((evaluated.matrix_world @ evaluated.data.vertices[i].co).z-level)
                          for i in top_ring), 0, .0001)
        tip = position(beak, graph)
        has_contact = 0
        if water:
            cup = position(water, graph)
            has_contact = float(abs(tip.z-cup.z) < .037 and (tip-cup).xy.length < .43)
        return dict(mouth_clearance=position(mouth, graph).z-level,
                    tube_span=column.evaluated_get(graph).scale.z,
                    belly_depth=level-position(belly, graph).z,
                    contact=has_contact)

    return measure


RELATIONS = {"bird_cycle": bird_cycle}
