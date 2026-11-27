"""Check source-supported relations on evaluated Blender objects."""

from math import hypot

from mathutils import Vector

from episode_mechanics import position, relative_matrix, require_range


def bounds(obj, graph, axis):
    evaluated = obj.evaluated_get(graph)
    values = [(evaluated.matrix_world @ Vector(point))[axis] for point in evaluated.bound_box]
    return min(values), max(values)


def selector(scene, graph):
    body, dial = (scene.objects[name] for name in ("Wooden body", "Bottom selector"))
    ring = scene.objects["Setting collar"]
    marks = sorted((obj for obj in dial.children if obj.name.startswith("Setting numeral")),
                   key=lambda obj: obj.data.body)
    if [mark.data.body for mark in marks] != list("123456"):
        raise ValueError("Expected six numbered settings")
    index = scene.objects["Fixed index"]
    if index.parent != body or ring.parent != dial:
        raise ValueError("The pointer is fixed and the six numbered settings travel with the collar")

    def sample(graph):
        transform = relative_matrix(dial, body, graph)
        require_range("Collar stays centered", transform.translation.length, 0, .0001)
        return {"angle": require_range("Selector motion", -transform.to_euler().z, -.0001, 1.276)}
    return sample


def drive(scene, graph):
    body, head, spindle, rotor, outer = (scene.objects[name] for name in (
        "Wooden body", "Handle drive", "Spindle", "Rotating burr", "Stationary burr"))
    shaft = scene.objects["Steel spindle"]
    inner = scene.objects["Inner burr metal"]
    outer_surface = scene.objects["Fixed outer burr metal"]
    shaft_bottom, shaft_top = bounds(shaft, graph, 2)
    inner_bottom, inner_top = bounds(inner, graph, 2)
    require_range("Spindle engages inner cone", min(shaft_top, inner_top) - max(shaft_bottom, inner_bottom),
                  .20, .40)
    require_range("Outer ring surrounds inner cone", bounds(outer_surface, graph, 0)[1] - bounds(inner, graph, 0)[1],
                  .10, .35)
    if cap := scene.objects.get("Turned red head"):
        cap_bottom, cap_top = bounds(cap, graph, 2)
        require_range("Spindle extends into top handle", min(shaft_top, cap_top) - max(shaft_bottom, cap_bottom),
                      1.0, 1.30)

    def sample(graph):
        angle = relative_matrix(spindle, body, graph).to_euler().z
        for moving in (head, rotor):
            difference = relative_matrix(moving, spindle, graph)
            require_range("Coaxial centers", hypot(difference.translation.x, difference.translation.y), 0, .0001)
            require_range("Same rotation as the spindle", difference.to_quaternion().angle, 0, .001)
        fixed = relative_matrix(outer, body, graph)
        require_range("Outer ring remains fixed", fixed.to_quaternion().angle, 0, .001)
        return {"angle": angle}
    return sample


def cap(scene, graph):
    objects = scene.objects
    tip = objects["Visible steel tip"]
    nut = objects["Textured brass nut"]
    head = objects["Turned red head"]
    baseline = position(nut, graph) - position(tip, graph)
    height = position(head, graph).z

    def sample(graph):
        removal = position(nut, graph) - position(tip, graph) - baseline
        lift = position(head, graph).z - height
        if lift > .01:
            require_range("Nut lifted before head", removal.z, .23, .29)
        return {"nut_lift": removal.z, "head_lift": lift}
    return sample


def mount(scene, graph):
    objects = scene.objects
    guide = objects["Screw-mounted guide"]
    screws = sorted(obj.name for obj in objects if obj.name.startswith("Opposed screw"))
    if len(screws) != 2:
        raise ValueError("The fixed guide requires the observed pair of screws")
    screws = [objects[name] for name in screws]
    center = position(guide, graph)
    first, second = [position(screw, graph) - center for screw in screws]
    require_range("Opposed screw alignment", hypot(first.x + second.x, first.y + second.y), 0, .001)
    require_range("Screw head meets the guide underside", bounds(screws[0], graph, 2)[1] - bounds(guide, graph, 2)[0],
                  .02, .08)
    outer = objects["Stationary burr"]

    def sample(graph):
        for screw in screws:
            require_range("Screw stays attached to the guide", position(screw, graph).z - position(guide, graph).z,
                          first.z - .001, first.z + .001)
        return {"separation": position(guide, graph).z - position(outer, graph).z}
    return sample


def crush(scene, graph):
    grain = scene.objects["Whole pepper at entry"]
    chips = [obj for obj in scene.objects if obj.name.startswith("Reconstructed fragment")]
    if len(chips) < 2:
        raise ValueError("The illustrated cut needs visible fragments")
    if max(chip.scale.x for chip in chips) >= grain.scale.x:
        raise ValueError("The illustrated fragments must be smaller than the whole seed")

    def sample(graph):
        whole = not grain.evaluated_get(graph).hide_render
        pieces = not chips[0].evaluated_get(graph).hide_render
        if whole == pieces:
            raise ValueError("Illustrated grain changes from whole to fragmented in one transition")
        return {"whole": float(whole), "lead_height": position(chips[0], graph).z}
    return sample


def gap(scene, graph):
    narrow, wide = [scene.objects[name] for name in ("Narrow-slot fragment", "Wide-slot fragment")]
    blocks = sorted((obj for obj in scene.objects if obj.name.startswith("Gap surface")),
                    key=lambda obj: position(obj, graph).x)
    gaps = [bounds(right, graph, 0)[0] - bounds(left, graph, 0)[1]
            for left, right in zip(blocks[::2], blocks[1::2], strict=True)]
    widths = [right - left for left, right in (bounds(sample, graph, 0) for sample in (narrow, wide))]
    require_range("Compared fragments have equal widths", abs(widths[0] - widths[1]), 0, .0001)
    if not gaps[0] < widths[0] < gaps[1]:
        raise ValueError("The two gaps must bracket the width of the same size fragment")
    entry = bounds(blocks[0], graph, 2)[1]
    exit_height = bounds(blocks[2], graph, 2)[0]

    def sample(graph):
        narrow_bottom = bounds(narrow, graph, 2)[0]
        require_range("Blocked fragment bottom remains at the upper edge", narrow_bottom, entry - .025, 2.13)
        return {"blocked": narrow_bottom - entry, "passing": bounds(wide, graph, 2)[1] - exit_height}
    return sample


RELATIONS = {"selector": selector, "drive": drive, "cap": cap,
             "mount": mount, "crush": crush, "gap": gap}
