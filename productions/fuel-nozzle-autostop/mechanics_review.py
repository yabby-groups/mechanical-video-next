"""Measure shutoff order and valve seat contact in the authored section."""
from functools import partial

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from episode_mechanics import position, require_range


def covers_sensor(port, liquid, graph):
    if liquid.hide_render:
        return 0
    liquid = liquid.evaluated_get(graph)
    to_liquid = liquid.matrix_world.inverted()
    face = position(port, graph, (0, 0, .002))
    front = face + Vector((0, -.4, 0))
    origin = to_liquid @ front
    sightline = to_liquid @ face - origin
    mesh = liquid.to_mesh()
    try:
        tree = BVHTree.FromPolygons(
            [vertex.co for vertex in mesh.vertices],
            [polygon.vertices for polygon in mesh.polygons],
        )
        hit, _, _, _ = tree.ray_cast(origin, sightline, sightline.length + .01)
        return int(hit is not None)
    finally:
        liquid.to_mesh_clear()


def model(scene, graph, index):
    nozzle = scene.objects["Nozzle"]
    lever = scene.objects["Lever fulcrum"]
    valve = scene.objects.get("Spring-loaded poppet")
    diaphragm = scene.objects.get("Diaphragm")
    latch = scene.objects.get("Sliding latch")
    fuel = scene.objects.get("Fuel in tank")
    port = scene.objects["Sensing aperture"]
    liquid = scene.objects.get("Rising fuel in filler") or scene.objects.get("Local fuel at the aperture")
    stream = scene.objects["Fuel leaving nozzle"]
    air = scene.objects["Air tracer 0"]
    second = scene.objects.get("Early comparison")
    if second:
        second_parts = {obj.name.rsplit(".", 1)[0]: obj for obj in second.children}

    def measure(graph):
        gap = 0
        compression = 0
        blocked = nozzle["blocked"]
        closed = nozzle["closure"]
        rotation = lever.evaluated_get(graph).rotation_euler.y
        require_range("Squeeze lever relaxes after closure", rotation + .17 - .12*closed,
                      -.00001,.00001)
        if valve:
            gap = position(valve,graph).z - .0415 - .4475
            require_range("Main poppet stays above seat",gap,-.00002,.23102)
            require_range("Valve travel agrees with upstream drive",gap-.231*(1-closed),
                          -.00002,.00002)
            compression = position(diaphragm,graph).z-1.06
            slide = position(latch,graph).x-.53
            if index == 3 and closed > .001:
                require_range("Main poppet starts after the latch slide",slide,.18998,.19002)
            if not blocked:
                require_range("An open sensing hole leaves diaphragm at rest",compression,-.00002,.00002)
        local_cover = 0
        reservoir = -4
        if fuel is not None:
            reservoir = position(fuel,graph,(0,0,.25)).z
            if index in (0,5):
                require_range("Bulk fuel remains low in the early case",reservoir,-2.911,-2.909)
            if blocked:
                local_cover = covers_sensor(port, liquid, graph)
            if blocked and closed < .02:
                require_range("Local liquid reaches the sensor region",local_cover,1,1)
            if closed > .99:
                require_range("Visible stream ends after closure",int(stream.hide_render),1,1)
        second_cover = 0
        if second:
            require_range("Both cases trip the same shutoff",second["closure"]-closed,0,0)
            if blocked:
                second_cover = covers_sensor(second_parts["Sensing aperture"],
                                             second_parts["Local fuel at the aperture"], graph)
                require_range("Comparison rebound covers the second sensor",second_cover,1,1)
                second_level = position(second_parts["Fuel in tank"], graph, (0,0,.25)).z
                require_range("Comparison tank stays low during shutoff",second_level,-2.911,-2.909)
                require_range("Comparison bulk levels visibly differ",reservoir-second_level,.96,.98)
        return dict(blocked=blocked,closure=closed,gap=gap,diaphragm=compression,
                    fuel_level=reservoir,liquid_at_port=local_cover,
                    comparison_liquid_at_port=second_cover,
                    air_motion=float(not air.hide_render),stream=float(not stream.hide_render),
                    slide=nozzle["slide"], trip_sound=nozzle["trip_sound"])

    return measure


def observer(index, scene, _graph):
    return model(scene, _graph, index)


RELATIONS = {
    name: partial(observer, index)
    for index, name in enumerate((
        "early", "air_entry", "venturi", "trip", "poppet", "rebound", "comparison"
    ))
}
