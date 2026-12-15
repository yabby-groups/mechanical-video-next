"""Verify evaluated rollers, treads and combs in the generated shot."""
from episode_mechanics import require_range
from mathutils import Vector


def position(obj, graph):
    return obj.evaluated_get(graph).matrix_world.translation


def band(scene, graph):
    selected = scene.objects["Selected"]
    chain = scene.objects["Selected chain -1"]
    follower = scene.objects["Selected guide -1"]
    adjacent = scene.objects["Step 01"]

    def inspect(graph):
        pose = selected.evaluated_get(graph).matrix_world
        c = position(chain, graph)
        f = position(follower, graph)
        following = position(adjacent, graph)
        local = pose.inverted() @ (c - f + pose.translation)
        require_range("Wheelbase", local.x, .46998, .47002)
        require_range("Guide roller offset", local.y, .15998, .16002)
        require_range("Same axle height in tread coordinates", abs(local.z), 0, .00002)
        up = pose.to_3x3() @ Vector((0, 0, 1))
        require_range("Wheel height difference through turn", abs(c.z-f.z), 0, .47002)
        if up.z > .99999:
            require_range("Upright tread on two guides", abs(c.z-f.z), 0, .0022)
        if up.z > .99999 and adjacent.evaluated_get(graph).matrix_world[2][2] > .99999:
            require_range("Step height difference", following.z-c.z, -.00002, .38001)
        return {"x": c.x, "z": c.z, "tread_normal": up.z,
                "wheel_height_difference": c.z-f.z, "next_step_height": following.z-c.z}

    return inspect


def comb(scene, graph):
    teeth = scene.objects["Comb teeth.001"]
    treads = scene.objects["Longitudinal treads"]
    tooth_vertices = teeth.data.vertices
    tread_vertices = treads.data.vertices
    for i in range(0, len(tooth_vertices), 8):
        tooth = [v.co.y for v in tooth_vertices[i:i+8]]
        for j in range(0, len(tread_vertices), 8):
            rib = [v.co.y for v in tread_vertices[j:j+8]]
            separation = max(min(rib)-max(tooth), min(tooth)-max(rib))
            require_range("Comb-to-rib lateral clearance", separation, .004, 2)
    step = scene.objects["Selected"]
    tooth_x = min(v.co.x for v in tooth_vertices)

    def inspect(graph):
        p = position(step, graph)
        up = step.evaluated_get(graph).matrix_world.to_3x3() @ Vector((0,0,1))
        if abs(p.x-tooth_x) < .54:
            require_range("Upright rolling step at comb", up.z, .99999, 1.00001)
            tread_transform = treads.evaluated_get(graph).matrix_world
            comb_transform = teeth.evaluated_get(graph).matrix_world
            tread_top = max((tread_transform @ vertex.co).z for vertex in tread_vertices)
            tooth_top = max((comb_transform @ vertex.co).z for vertex in tooth_vertices)
            require_range("Stationary tooth below tread surface", tread_top - tooth_top, .004, .009)
        return {"relative_position": p.x-tooth_x, "tread_normal": up.z}

    return inspect


RELATIONS = {"band": band, "comb": comb}
