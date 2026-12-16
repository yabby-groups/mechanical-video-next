"""Output checks on Blender's evaluated drivetrain, independent of the motion solver."""

from math import dist

import bpy

from episode_mechanics import position, require_range

EXPECTED_LOOP = 114 * .127


def evaluated_drive(_scene, _graph):
    def measure(graph):
        by_name = bpy.data.objects
        axle = position(by_name["Evaluated rear axle"], graph)
        upper = position(by_name["Upper guide pulley"], graph) - axle
        lower = position(by_name["Lower tension pulley"], graph) - axle
        pivot = position(by_name["Spring-loaded cage pivot"], graph) - axle
        cage = by_name["Spring-loaded cage pivot"].evaluated_get(graph)
        datum = by_name["Evaluated chain pitch line"].evaluated_get(graph)
        coords = [node.co.xyz for node in datum.data.splines[0].points]
        length = sum(dist(a,b) for a,b in zip(coords,coords[1:]))
        require_range("the indexed closed chain retains its pitch-line length",
                      length, EXPECTED_LOOP-.004, EXPECTED_LOOP+.004)
        require_range("pitch line closes", dist(coords[0],coords[-1]), 0, .00001)
        require_range("lower pulley axle remains fixed in the rotating cage",
                      dist(lower,pivot), .8477, .8480)
        require_range("rear axle held in the bicycle frame", abs(axle.x)+abs(axle.y), 0, .00001)
        return {"guide_y": upper.y, "lower_x": lower.x, "cage_angle": -cage.rotation_euler.y,
                "loop": length, "top_run": dist(coords[215],coords[239]),
                "return_run": dist(coords[156],coords[179]), "hop": axle.z}
    return measure


RELATIONS = {"chain_route": evaluated_drive}
