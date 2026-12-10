"""Observe the chapter's contact, crack path and the workshop order in Blender."""
from pathlib import Path
import runpy

from episode_mechanics import position
from mathutils import Vector


def impact(scene, _graph):
    hammer = scene.objects["Hammer face"]
    drop = scene.objects["Intact drop"]
    highest = max(v.co.z for v in drop.data.vertices)

    def measure(graph):
        return {"gap": position(hammer, graph, (0, 0, -.24)).z-highest,
                "intact": float(not drop.hide_render)}

    return measure


def trail(scene, _graph):
    geometry = runpy.run_path(str(Path(__file__).with_name("scene.py")))
    profile = geometry["PROFILE"]
    ring_steps = geometry["RING_STEPS"]
    vertices_per_section = ring_steps * geometry["PROFILE_SUBDIVISIONS"]
    drop = scene.objects["Fracturing drop"]
    jaw = scene.objects["Jaw upper"]
    tip = Vector((2.52, 0, 1.68))

    def measure(graph):
        visible = () if drop.hide_render else drop.data.vertices
        sections = (len(visible) - ring_steps) // vertices_per_section if visible else 0
        return {"remain": sections/(len(profile)-1),
                "tail": max((v.co.x for v in visible), default=profile[0][0]),
                "jaw": position(jaw, graph).z-tip.z}

    return measure


def contrast(scene, _graph):
    left, right = scene.objects["Left half"], scene.objects["Right half"]
    cold_left, cold_right = scene.objects["Left half.001"], scene.objects["Right half.001"]

    def measure(graph):
        return {"opening": position(right,graph).x-position(left,graph).x,
                "closing": position(cold_right,graph).x-position(cold_left,graph).x}

    return measure


def branching(scene, _graph):
    main = [obj for obj in scene.objects if obj.name.startswith("Fracture path")]
    branches = [obj for obj in scene.objects if obj.name.startswith("Branch")]
    return lambda graph: {"main": sum(not obj.hide_render for obj in main),
                          "branches": sum(not obj.hide_render for obj in branches)}


def drilling(scene, _graph):
    bit = scene.objects["Diamond core bit"]
    solid = scene.objects["Glass blank"]
    bore = scene.objects.get("Bored glass blank")
    return lambda graph: {
        "gap": -.05-position(bit,graph,(0,0,-.135)).y,
        "solid": float(not solid.hide_render),
        "bored": float(bore is not None and not bore.hide_render),
    }


RELATIONS = {"impact": impact, "trail": trail, "contrast": contrast, "branching": branching,
             "drilling": drilling}
