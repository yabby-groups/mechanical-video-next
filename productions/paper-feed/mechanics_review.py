"""Check the evaluated paper, separator, and drive reconstruction."""
from mathutils import Vector

from episode_mechanics import position, require_range, surface_hit


def paper_path(scene, graph):
    top = scene.objects["Top sheet"]
    second = scene.objects["Second sheet"]
    wheel = scene.objects["Pickup tire"]
    pad = scene.objects["Separation pad"]
    shaft = scene.objects["Pickup shaft"]
    downstream = scene.objects["Downstream feed tire"]
    support = scene.objects["Downstream support"]
    next_roller = scene.objects["Next roller"]
    axes = (wheel, shaft, downstream, support)

    def sample(graph):
        first = position(top, graph).x
        lower = position(second, graph).x
        for roller in axes:
            evaluated = roller.evaluated_get(graph)
            axis = evaluated.matrix_world.to_3x3() @ Vector((0, 0, 1))
            require_range(f"{roller.name} remains transverse to feed",
                          (axis - Vector((0, -1, 0))).length, 0, .0001)
        top_obj = top.evaluated_get(graph)
        lower_obj = second.evaluated_get(graph)
        leading_edge = max((top_obj.matrix_world @ vertex.co).x for vertex in top_obj.data.vertices)
        trailing_edge = min((top_obj.matrix_world @ vertex.co).x for vertex in top_obj.data.vertices)
        require_range("Front edge leads the entire sheet", leading_edge-first, -.001, .001)
        require_range("Paper extends behind the leading edge", first-trailing_edge, 5.69, 5.71)
        top_thickness = top_obj.data.vertices[0].co.z - top_obj.data.vertices[3].co.z
        require_range("Visible paper thickness", top_thickness, .054, .056)
        require_range("Paper layers never reverse order", first-lower, -.005, 7.0)
        pad_top = surface_hit(pad, graph, (.05,0,.25), (0,0,-1)).z
        wheel_gap = surface_hit(wheel, graph, (0,0,-.24), (0,0,1)).z
        require_range("Pickup wheel must stay tangent to top paper", wheel_gap, -.002, .004)
        if lower > -.208:
            require_range("Lower sheet cannot penetrate separator", pad_top, -.112, -.109)
            require_range("Lower sheet underside at separator", lower_obj.data.vertices[3].co.z,
                          -.111, 1.0)
        require_range("Pickup shaft remains coaxial", (position(wheel,graph)-position(shaft,graph)).length,
                      0, .001)
        alpha = wheel.evaluated_get(graph).rotation_euler.y
        require_range("Tire sends paper inward at lower contact", alpha, -7.657,.001)
        require_range("Wheel follows shaft", alpha-shaft.evaluated_get(graph).rotation_euler.y,
                      -.001,.001)
        if 2.12 <= first <= 5.7:
            nip = surface_hit(downstream, graph,(2.05,0,.05),(0,0,1)).z
            require_range("Feed tire tangent at roller handoff", nip, .208,.214)
            underside = surface_hit(support, graph, (2.05,0,.35),(0,0,-1)).z
            second_in_nip = lower >= 2.05 and lower - 5.7 < 2.05
            expected_gap = .11 if second_in_nip else .055
            require_range("Feed roller clearance fits the passing paper layers",
                          (nip-underside)-expected_gap, -.002,.005)
        if 3.75 <= first <= 6.35:
            sheet_surface = surface_hit(top, graph,(3.64,0,.83),(0,0,-1)).z
            roller_surface = surface_hit(next_roller,graph,(3.64,0,.25),(0,0,1)).z
            require_range("Next roller clears the curved sheet",
                          roller_surface-sheet_surface, -.002,.008)
        return {"first":first, "second":lower, "pickup":alpha,
                "downstream":downstream.evaluated_get(graph).rotation_euler.y, "pad":pad_top}
    return sample


def drive_path(scene, graph):
    verify_paper = paper_path(scene, graph)
    driver = scene.objects["M5 motor shaft"]
    solenoid = scene.objects["SL1 plunger"]

    def sample(graph):
        values = verify_paper(graph)
        motor = driver.evaluated_get(graph).rotation_euler.y
        require_range("Motor and pickup move during the same drive interval",
                      motor-1.38*values["pickup"], -.001, .001)
        return values | {"motor":motor, "control":position(solenoid,graph).x}
    return sample


def guides(scene, graph):
    near = scene.objects["Paper-width guide -1"]
    far = scene.objects["Paper-width guide 1"]
    paper = scene.objects["Top sheet"]

    def sample(graph):
        mesh = paper.evaluated_get(graph)
        y = [(mesh.matrix_world @ vertex.co).y for vertex in mesh.data.vertices]
        near_edge = position(near, graph, Vector((0,.07,0))).y
        far_edge = position(far, graph, Vector((0,-.07,0))).y
        gap = far_edge - max(y)
        if far_edge < 2.22:
            require_range("Aligned sheet inside guides", min(y)-near_edge, .015,.16)
            require_range("Aligned sheet inside guides", gap, .015,.16)
        return {"gap":gap, "skew":mesh.rotation_euler.z}
    return sample


def cassette_form(scene, graph):
    drawer = scene.objects["Tray 2 cassette"]
    wheel = scene.objects["Tray 2 separation roller"]
    pad = scene.objects["Separation pad"]

    def sample(graph):
        require_range("Lower cassette roller is distinct from front pad",
                      (position(wheel, graph)-position(pad, graph)).length, 3.8, 6.0)
        return {"drawer":position(drawer,graph).x,
                "separator_height":position(wheel,graph).z}
    return sample


RELATIONS = {"paper":paper_path, "drive":drive_path, "guides":guides, "cassette":cassette_form}
