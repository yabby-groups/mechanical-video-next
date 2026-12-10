"""Check visible contact, uptake cues and the two probe responses."""
from episode_mechanics import require_range, surface_hit


def tap(scene, _graph):
    hammer = scene.objects["Tasting probe"]

    def sample(graph):
        tip = hammer.evaluated_get(graph).matrix_world.translation.z - .375
        fragment = scene.objects["Amber shard 0"].evaluated_get(graph)
        released = hammer["released"]
        if not released:
            require_range("Intact pieces stay attached", fragment.location.z, 1.017, 1.019)
        require_range("Tip stays outside the shell patch", tip - 1.018, -.001, 2)
        return dict(gap=tip - 1.018, release=released)
    return sample


def dip(scene, _graph):
    raw = scene.objects["Fruit entering syrup"]
    coated = scene.objects["Fruit carrying a thin coat"]
    syrup = scene.objects["Syrup surface"]
    level = syrup.location.z + syrup.dimensions.z / 2

    def sample(graph):
        raw_visible = not raw.children[1].hide_render
        coated_visible = not coated.children[1].hide_render
        require_range("Exactly one set of fruit meshes is visible", raw_visible + coated_visible, 1, 1)
        position = raw.evaluated_get(graph).matrix_world.translation
        gap = position.z - .43 - level
        if raw.rotation_euler.x > 0 and not coated_visible:
            require_range("Rolling starts in the syrup", gap, -.4, .002)
        return dict(gap=gap, coating=float(coated_visible))
    return sample


def frost(scene, _graph):
    obj = next(obj for obj in scene.objects if "sugar crystals" in obj.name)
    return lambda _: dict(crystals=0 if obj.hide_render else
                          1-obj.data.shape_keys.key_blocks["Nuclei"].value)


def uptake(scene, _graph):
    water = [obj for obj in scene.objects if obj.name.startswith("Water vapor marker")]

    def sample(graph):
        visible = [obj.evaluated_get(graph) for obj in water if not obj.hide_render]
        for obj in visible:
            require_range("Moisture markers remain in the right chamber", obj.location.x, .41, 2.92)
        return dict(airborne=len(visible))
    return sample


def response(scene, _graph):
    strand = scene.objects["Sticky sugar filament"]
    probes = [scene.objects[name] for name in ("Dry probe", "Damp probe")]
    sample_fruit = scene.objects["Coated hawthorn.001"]

    def sample(graph):
        heights = [probe.evaluated_get(graph).matrix_world.translation.z - .385 for probe in probes]
        require_range("Both probes travel the same distance", heights[0] - heights[1], -.0001, .0001)
        hit = surface_hit(sample_fruit, graph, (1.49, -.087, 3), (0, 0, -1))
        require_range("Probe touches the fruit surface at the bottom of travel",
                      heights[1] - hit.z, -.025, .75)
        points = strand.data.splines[0].points
        if not strand.hide_render:
            require_range("Wet sugar filament attaches to the moving probe",
                          points[-1].co.z - heights[1], -.0001, .0001)
            require_range("Wet sugar filament stays anchored to the shell",
                          points[0].co.z - hit.z, -.035, .035)
        return dict(gap=heights[1] - 1.42, strand=0.0 if strand.hide_render else heights[1]-1.40)
    return sample


RELATIONS = dict(tap=tap, dip=dip, frost=frost, uptake=uptake, response=response)
