"""Check the geometry and representative guides in the evaluated Blender scene."""

from episode_mechanics import position, require_range


def inlet(scene, _graph):
    mouth = scene.objects["Tangential entry collar"]
    outlet = scene.objects["Vortex finder"]
    guide = scene.objects["Inlet witness"]

    def measure(graph):
        offset = position(mouth, graph).y - position(outlet, graph).y
        require_range("Side inlet relative to axial exhaust", offset, .76, .78)
        point = position(guide, graph)
        require_range("Tangential entry elevation", point.z, 2.59, 2.61)
        return {"offset": offset, "x": point.x, "y": point.y}

    return measure


def vortex(scene, _graph):
    outer, inner = scene.objects["outer"], scene.objects["inner"]

    def measure(graph):
        outside, inside = position(outer, graph), position(inner, graph)
        require_range("Outer guide radius", outside.xy.length, .20, .78)
        if inside.z > 2.45:
            require_range("Return guide inside axial bore", inside.xy.length, .1, .14)
        return {"outer_z": outside.z, "inner_z": inside.z}

    return measure


def chips(scene, graph):
    sleeve = scene.objects["Dust outlet"].evaluated_get(graph)
    profile = [sleeve.matrix_world @ vertex.co for vertex in sleeve.data.vertices]
    low, high = min(v.z for v in profile), max(v.z for v in profile)
    bore = min(v.xy.length for v in profile)
    names = ("Wood shaving 51-0", "Wood shaving 71-0")
    chip = next(scene.objects[name] for name in names if name in scene.objects)

    def measure(graph):
        point = position(chip, graph)
        radius = point.xy.length
        if low <= point.z <= high:
            require_range("Chip guide inside the open throat", radius, 0, bore)
        return {"z": point.z, "radius": radius, "at_wall": int(radius >= .90),
                "landed": int(point.z <= .215)}

    return measure


def fine(scene, _graph):
    dust = scene.objects["Wood shaving 41-0"]
    outlet = scene.objects["Vortex finder"]

    def measure(graph):
        point = position(dust, graph)
        axis = position(outlet, graph)
        if 2.45 <= point.z <= 3.15 and point.x < .2:
            require_range("Fine dust guide stays in the exhaust bore", (point-axis).xy.length, 0, .17)
        return {"x": point.x, "z": point.z}

    return measure


def filter_media(scene, graph):
    dust = scene.objects["Wood shaving 17-0"]
    media = scene.objects["Continuous accordion-folded filter media"]
    edge = max(v.co.xy.length for v in media.evaluated_get(graph).data.vertices)

    def measure(graph):
        relative = position(dust, graph) - position(media, graph)
        require_range("Retained sample stays on the upstream side of the pleats", relative.xy.length, edge, .92)
        return {"x": relative.x}

    return measure


RELATIONS = {"inlet": inlet, "vortex": vortex, "chips": chips, "fine": fine, "filter": filter_media}
