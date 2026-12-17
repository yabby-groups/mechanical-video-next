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
        "vapour": float(visible("Visible gas region") > 0),
        "pouring": float(visible("Pour stream") > 0),
    }
    for key, name in (
        ("rise_tip", "Wet advancing interface"),
        ("valve_marker", "Qualitative open or shut marker"),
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
    if "Qualitative open or shut marker" in objects:
        mark = position(objects["Qualitative open or shut marker"], graph)
        require_range("valve marker installed on reservoir-side tube axis", mark.y, .6199, .6201)


def measurement(graph):
    return read(graph)


def water_path(_scene, _graph):
    return read


RELATIONS = {name: water_path for name in ("fill", "lift", "valve", "gravity")}
