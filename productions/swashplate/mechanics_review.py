"""Measure the source-reviewed motions from evaluated Blender geometry."""
from math import hypot

from mathutils import Vector

from episode_mechanics import position, require_range


def state(obj, graph):
    return obj.evaluated_get(graph).matrix_world


def range_check(name, value, target, tolerance=.0001):
    require_range(name, value, target - tolerance, target + tolerance)


def paired_pumps(scene, _graph):
    left = scene.objects["A rotating cylinder block"]
    right = scene.objects["B rotating cylinder block"]
    a = scene.objects["A piston 0"]
    b = scene.objects["B piston 0"]
    left_pivot = scene.objects["A swashplate"]
    right_pivot = scene.objects["B swashplate"]

    def sample(graph):
        ld = state(left, graph).to_3x3().col[0]
        rd = state(right, graph).to_3x3().col[0]
        range_check("The two shaft witnesses rotate in phase", (ld - rd).length, 0)
        a_plate, b_plate = state(left_pivot, graph), state(right_pivot, graph)
        ap, bp = position(a, graph), position(b, graph)
        ax, bx = ap.x - a_plate.translation.x, bp.x - b_plate.translation.x
        range_check("Both pistons have the same orbital X projection", ax - bx, 0)
        at = -a_plate.to_3x3().col[2].x / a_plate.to_3x3().col[2].z
        bt = -b_plate.to_3x3().col[2].x / b_plate.to_3x3().col[2].z
        require_range("Right-hand slope and stroke exceed the left-hand ones", bt / at, 2.35, 2.49)
        return {"az": ap.z, "bz": bp.z, "x": ld.x}

    return sample


def shoe_contact(scene, _graph):
    plate = scene.objects["A swashplate"]
    shoe = scene.objects["A shoe 0"]
    ball = scene.objects["A piston ball 0"]
    bore = scene.objects["A cylinder port 0"]

    def sample(graph):
        face = state(plate, graph)
        shoe_model = state(shoe, graph)
        center = shoe_model.translation
        axis = shoe_model.to_3x3().col[2]
        contact = face.inverted() @ (center - axis * .06)
        range_check("Carrying face remains in the plane of the plate", contact.z, .10)
        require_range("Contact stays on the annulus", hypot(contact.x, contact.y), 1.08, 1.42)
        range_check("Ball meets the shoe on the shoe normal", (position(ball, graph) - center - axis * .165).length, 0)
        ball_delta = position(bore, graph) - position(ball, graph)
        range_check("Ball center and cylinder port stay on the same working axis", hypot(ball_delta.x, ball_delta.y), 0)
        return {"height": position(ball, graph).z, "contact": contact.z}

    return sample


def port_phasing(scene, graph):
    face = scene.objects["A stationary port face"]
    blue = scene.objects["A intake kidney"]
    orange = scene.objects["A delivery kidney"]
    items = [(scene.objects[f"A cylinder port {i}"], scene.objects[f"A chamber {i}"])
             for i in range(9)]
    origin = position(face, graph)
    fixed_blue = state(blue, graph).copy()
    fixed_orange = state(orange, graph).copy()
    previous = [None] * len(items)

    def sample(graph):
        range_check("The intake arc remains fixed", (state(blue, graph).translation - fixed_blue.translation).length, 0)
        range_check("The outlet arc remains fixed", (state(orange, graph).translation - fixed_orange.translation).length, 0)
        range_check("The intake arc does not rotate", (state(blue, graph).to_3x3().col[0] - fixed_blue.to_3x3().col[0]).length, 0)
        range_check("The outlet arc does not rotate", (state(orange, graph).to_3x3().col[0] - fixed_orange.to_3x3().col[0]).length, 0)
        first = None
        for index, (port, chamber) in enumerate(items):
            xy = position(port, graph) - origin
            rendered = chamber.evaluated_get(graph)
            length = rendered.scale.z
            require_range("A cylinder bore stays above the kidney slots", hypot(xy.x, xy.y), 1.2299, 1.2301)
            require_range("Oil chamber has positive length", length, .80, 1.80)
            if xy.y > .164 or xy.y < -.164:
                filling = xy.y > 0
                expected = "Intake oil" if filling else "Delivery oil"
                if rendered.data.materials[0].name != expected:
                    raise ValueError("The chamber color disagrees with the fixed port side")
                if previous[index] is not None and (length - previous[index]) * (1 if filling else -1) <= 0:
                    raise ValueError("Oil end is connected on the wrong half of the stroke")
            if index == 0:
                first = {"side": xy.y, "length": length}
            previous[index] = length
        return first

    return sample


def displacement(scene, _graph):
    plate = scene.objects["A swashplate"]
    witness = scene.objects["A rotating cylinder block"]
    piston = scene.objects["A piston 0"]
    previous_flat = None

    def sample(graph):
        nonlocal previous_flat
        normal = state(plate, graph).to_3x3().col[2]
        slope = -normal.x / normal.z
        height = position(piston, graph).z
        phase = state(witness, graph).to_3x3().col[0]
        if abs(slope) < 1e-6:
            if previous_flat:
                range_check("Piston line stops reciprocating at the flat state", height, previous_flat[0])
                require_range("Cylinder block continues turning in the flat state",
                              (phase - previous_flat[1]).length, .0001, .1)
            previous_flat = (height, phase.copy())
        return {"slope": slope, "height": height, "shaft_x": phase.x}

    return sample


def cylinder_flow(scene, graph):
    parts = [(scene.objects[prefix + " output marker"], scene.objects[prefix + " cap volume"])
             for prefix in ("Low flow", "High flow")]
    zero = [(position(marker, graph).x, volume.evaluated_get(graph).scale.z)
            for marker, volume in parts]

    def sample(graph):
        values = []
        for (marker, volume), (base_x, base_length) in zip(parts, zero, strict=True):
            travel = position(marker, graph).x - base_x
            length = volume.evaluated_get(graph).scale.z - base_length
            range_check("Same cylinder area converts added volume to rod travel", travel, length)
            values.append(travel)
        require_range("Higher-flow cylinder leads the lower-flow cylinder", values[1] - values[0], -.0001, .501)
        return dict(low=values[0], high=values[1])

    return sample


def excavator_tip(scene, _graph):
    tip = scene.objects["Bucket at tip"]
    hinge = scene.objects["Bucket hinge"]

    def sample(graph):
        point = position(tip, graph)
        range_check("Bucket stays connected to the arm hinge", (point - position(hinge, graph)).length, 0)
        return {"height": point.z}

    return sample


RELATIONS = {
    "paired_pumps": paired_pumps,
    "shoe_contact": shoe_contact,
    "port_phasing": port_phasing,
    "displacement": displacement,
    "cylinder_flow": cylinder_flow,
    "excavator_tip": excavator_tip,
}
