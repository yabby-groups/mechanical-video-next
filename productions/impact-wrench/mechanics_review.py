"""Measure the displayed bodies and contact clearances in Blender."""

from math import hypot, pi

import bpy
from episode_mechanics import position, require_range, surface_hit


def local(name, graph):
    return bpy.data.objects[name].evaluated_get(graph)


def driven(_scene, _graph):
    def measure(graph):
        anvil = local("Anvil and socket drive", graph)
        tool = anvil.parent
        nut = local("Driven threaded nut", graph)
        require_range("socket follows the nut", anvil.rotation_euler.x - nut.rotation_euler.x, -1e-5, 1e-5)
        require_range("socket follows nut feed", position(tool, graph).x - position(nut, graph).x, -1e-5, 1e-5)
        return {"angle": anvil.rotation_euler.x, "feed": nut.location.x}
    return measure


def ball_cam(_scene, _graph):
    def measure(graph):
        drive = local("Motor spindle", graph)
        hammer = local("Slotted hammer", graph)
        anvil = local("Anvil and socket drive", graph)
        ball = local("4.8 mm cam ball", graph)
        spindle = bpy.data.objects["Spindle with paired cam grooves"]
        center = position(ball, graph)
        axis = position(drive, graph, (ball.location.x, 0, 0))
        radial = (center - axis).normalized()
        radius = (position(ball, graph, (.24, 0, 0)) - center).length
        # Cast from outside the spindle to its evaluated outer surface. The
        # ball center trajectory alone cannot detect a missing groove.
        surface = surface_hit(spindle, graph, center + radial * radius, -radial)
        clearance = (center - surface).dot(radial) - radius
        require_range("cam ball does not penetrate spindle surface", clearance, -.015, .30)
        retreat = -hammer.location.x
        separation = abs((hammer.rotation_euler.x - anvil.rotation_euler.x + pi / 2) % pi - pi / 2)
        if retreat < .548:
            require_range("opposing jaw flanks must have angular clearance", separation, .499, pi/2+1e-5)
        require_range("cam ball stays in the hammer track", ball.location.x - hammer.location.x, -.22001, -.21999)
        require_range("cam ball radial datum", hypot(ball.location.y, ball.location.z), .74999, .75001)
        require_range("spring pitch keeps coils apart", (1.40-retreat) / 5.2, .108, .270)
        return dict(spindle=drive.rotation_euler.x, hammer=hammer.rotation_euler.x,
                    output=anvil.rotation_euler.x, retreat=retreat, ball_x=ball.location.x,
                    spindle_clearance=clearance)
    return measure


def drill(_scene, _graph):
    def measure(graph):
        bit = local("Axially oscillating bit", graph)
        return {"stroke": bit.location.x, "rotation": bit.rotation_euler.x}
    return measure


def lever(_scene, _graph):
    def measure(graph):
        handle = local("Hand wrench on same nut", graph)
        nut = local("Nut advances on bolt", graph)
        require_range("hand wrench turns the nut", handle.rotation_euler.x-nut.rotation_euler.x, -1e-5, 1e-5)
        return {"angle": handle.rotation_euler.x}
    return measure


def clamp(_scene, _graph):
    def measure(graph):
        front = local("Front clamped steel plate", graph)
        back = local("Rear clamped steel plate", graph)
        bolt = local("Bolt shank and head", graph)
        nut = local("Nut advances on bolt", graph)
        require_range("plate-to-plate bearing", position(front,graph,(5.45,0,0)).x
                      - position(back,graph,(5.45,0,0)).x, -1e-5, 1e-5)
        bearing_gap = position(front,graph,(4.79,0,0)).x - position(nut,graph,(4.79,0,0)).x
        require_range("nut-to-plate bearing", bearing_gap, -1e-5, 1e-5)
        require_range("head-to-plate bearing", position(bolt,graph,(6.20,0,0)).x
                      - position(back,graph,(6.20,0,0)).x, -1e-5, 1e-5)
        return {"bearing_gap": bearing_gap}
    return measure


def click(_scene, _graph):
    def measure(graph):
        handle = local("Click handle and spring housing", graph)
        nut = local("Nut advances on bolt", graph)
        return {"release": handle.rotation_euler.x, "nut_angle": nut.rotation_euler.x}
    return measure


RELATIONS = dict(driven=driven, ball_cam=ball_cam, drill=drill, lever=lever, clamp=clamp, click=click)
