"""Inspect the Blender positions used for the qualitative flow illustration."""

from episode_mechanics import position, require_range


def inlet(scene, _graph):
    air = scene.objects["Inlet air"]
    mouth = scene.objects["Tangential entry collar"]
    outlet = scene.objects["Vortex finder"]

    def inspect(graph):
        point = position(air, graph)
        offset = position(mouth, graph).y - position(outlet, graph).y
        require_range("Side entry offset from axial exhaust", offset, .76, .78)
        require_range("Inlet guide elevation", point.z, 2.59, 2.61)
        return {"x": point.x, "y": point.y, "inlet_offset": offset}

    return inspect


def vortex(scene, _graph):
    outer = scene.objects["Outer air"]
    inner = scene.objects["Inner air"]

    def inspect(graph):
        outside, inside = position(outer, graph), position(inner, graph)
        outer_radius, inner_radius = outside.xy.length, inside.xy.length
        require_range("Outer guide inside chamber", outer_radius, .20, .78)
        require_range("Inner guide close to axis", inner_radius, .10, .22)
        if inside.z > 2.45:
            require_range("Inner guide enters exhaust bore", inner_radius, .10, .14)
        return {"outer_z": outside.z, "inner_z": inside.z,
                "outer_radius": outer_radius, "inner_radius": inner_radius}

    return inspect


def chips(scene, _graph):
    chip = scene.objects["Coarse chip"]
    sleeve = scene.objects["Dust outlet"]
    evaluated = sleeve.evaluated_get(_graph)
    lower = min((evaluated.matrix_world @ vertex.co).z for vertex in evaluated.data.vertices)
    upper = max((evaluated.matrix_world @ vertex.co).z for vertex in evaluated.data.vertices)

    def inspect(graph):
        point = position(chip, graph)
        radius = point.xy.length
        require_range("Chip guide stays above drum floor", point.z, .199, 2.61)
        if lower <= point.z <= upper:
            require_range("Chip passes through dust opening", radius, 0, .091)
        return {"z": point.z, "radius": radius}

    return inspect


def dust(scene, _graph):
    dust_point = scene.objects["Fine dust"]
    downstream = scene.objects.get("Filter clean-air exit")
    local_exit = scene.objects.get("Clean-air throat")

    def inspect(graph):
        point = position(dust_point, graph)
        if downstream:
            exit_x = position(downstream, graph).x
            require_range("Transfer guide reaches dirty side of downstream filter",
                          point.x, -.22, exit_x-.42)
        else:
            exit_x = position(local_exit, graph).x
            require_range("Dust stays on outer side of the pleats", point.x, -2.01, exit_x-.44)
            require_range("Clean-air marker stays inside the exhaust core",
                          abs(position(scene.objects["Clean air"], graph).x-exit_x), 0, .025)
        return {"x": point.x, "z": point.z}

    return inspect


RELATIONS = {"inlet": inlet, "vortex": vortex, "chips": chips, "dust": dust}
