"""Check measured positions of the modeled suction cup, card and glass."""
from episode_mechanics import require_range

RINGS = 7
STRIDE = 65


def adhesion(scene, _graph):
    membrane = scene.objects["Flexible suction membrane"]
    glass = scene.objects["Glass slab"]
    shot = scene["shot_index"]
    section = shot in (1, 2, 3, 4)
    index = (RINGS - 1) * STRIDE + (0 if section else 16)

    def sample(graph):
        vertices = membrane.evaluated_get(graph).data.vertices
        wall = glass.evaluated_get(graph)
        surface = wall.matrix_world.translation.x + wall.dimensions.x / 2
        edge = vertices[index].co.x - surface
        center = vertices[0].co.x - surface
        resting_edge = vertices[index + (32 if section else 16)].co.x - surface
        require_range("Cup center remains outside the wall", center, .116, 1.20)
        require_range("Cup lip stays at or outside the glass plane", resting_edge, .007, .93)
        if shot in (2, 3, 4):
            require_range("Opposite lip keeps contact while the upper lip changes", resting_edge, .007, .009)
        if shot == 4:
            card = scene.objects["Thin release card"].evaluated_get(graph)
            card_bottom = card.matrix_world.translation.z - .32
            if card_bottom < 2.73:
                require_range("Inserted card opens the cup lip", edge, .035, .141)
        return {"center_gap": center, "edge_gap": edge, "resting_gap": resting_edge,
                "flow": int(scene["active_flow"])}

    return sample


RELATIONS = {"adhesion": adhesion}
