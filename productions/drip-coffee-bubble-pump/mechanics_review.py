"""Read the Blender geometry and visibility used by the qualitative footage."""

import bpy

from episode_mechanics import position, require_range


def read(graph):
    objects = bpy.data.objects
    def visible(prefix):
        return sum(not obj.hide_render for obj in objects if obj.name.startswith(prefix))

    values = {
        "spray": float(visible("Water in flight") > 0),
        "dripping": float(visible("Coffee drop") > 0),
        "drip_contact": float(visible("Coffee surface ring") > 0),
        "valve_closed": float(visible("Closed flow boundary") > 0),
        "valve_flow": float(visible("Inlet downward flow highlight") > 0),
        "vapour": float(visible("Visible gas region") > 0),
        "pouring": float(visible("Pour stream") > 0),
    }
    for key, name in (
        ("rise_tip", "Wet advancing interface"),
        ("drip", "Coffee drop 0"),
    ):
        obj = objects.get(name)
        values[key] = position(obj, graph).z if obj else 0.
    inlet = objects.get("Reservoir-side cold column")
    if inlet and not inlet.hide_render:
        evaluated = inlet.evaluated_get(graph)
        vertices = evaluated.data.vertices
        values["feed_tip"] = (evaluated.matrix_world @ vertices[len(vertices) - 1].co).z
    else:
        values["feed_tip"] = 0.
    return values


def verify_model(graph):
    objects = bpy.data.objects
    if "Water in flight 0" in objects:
        spray = position(objects["Water in flight 0"], graph)
        drip = position(objects["Coffee drop 0"], graph)
        require_range("filter exit below the spray head", spray.z - drip.z, .36, 2.05)
    if "Closed flow boundary" in objects:
        # The graphic spans the inlet at the evidence-supported assembly location.
        boundary = objects["Closed flow boundary"].data.splines[0]
        for point in boundary.bezier_points:
            require_range("flow boundary at the inlet axis", point.co.y, .6199, .6201)
            require_range("flow boundary at the valve station", point.co.z, .9099, .9101)


def measurement(graph):
    return read(graph)


def water_path(_scene, _graph):
    return read


RELATIONS = {name: water_path for name in ("fill", "lift", "valve", "gravity")}
