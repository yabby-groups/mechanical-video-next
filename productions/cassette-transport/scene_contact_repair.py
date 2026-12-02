"""Repair the illustrated guide, shaft and playback contacts."""

import math
from pathlib import Path
import runpy

import bpy
from mathutils import Vector

SOURCE = Path(__file__).with_name("scene.py")
runtime = runpy.run_path(SOURCE, init_globals={
    name: globals()[name] for name in ("check_mechanics",) if name in globals()
})
studio = runtime["studio"]
TAPE_Y = runtime["TAPE_Y"]
GUIDE_RADIUS = .10
GUIDE_X = 2.42
GUIDE_Y = TAPE_Y + GUIDE_RADIUS
HUB_Y = runtime["HUB_Y"]
REEL_X = runtime["REELS"][1]
ARC_STEPS = 16


def guide_contact(side, pack_radius):
    reel = Vector((side * REEL_X, HUB_Y))
    guide = Vector((side * GUIDE_X, GUIDE_Y))
    between = guide - reel
    axis = between.normalized()
    perpendicular = Vector((-axis.y, axis.x))
    cosine = (pack_radius - GUIDE_RADIUS) / between.length
    normal = cosine * axis + side * math.sqrt(1 - cosine**2) * perpendicular
    pack_exit = reel + pack_radius * normal
    angle = math.atan2(normal.y, normal.x)
    return pack_exit, guide, angle


def guide_arc(centre, start, stop):
    return [
        centre + GUIDE_RADIUS * Vector((math.cos(angle), math.sin(angle)))
        for angle in (start + (stop - start) * index / ARC_STEPS for index in range(ARC_STEPS + 1))
    ]


def tape_path(supply_radius, takeup_radius):
    supply, left_guide, enter = guide_contact(-1, supply_radius)
    takeup, right_guide, leave = guide_contact(1, takeup_radius)
    if enter > -math.pi / 2:
        enter -= math.tau
    if leave < -math.pi / 2:
        leave += math.tau
    return [
        supply,
        *guide_arc(left_guide, enter, -math.pi / 2),
        Vector((0, TAPE_Y)),
        Vector((1.62, TAPE_Y)),
        *guide_arc(right_guide, -math.pi / 2, leave),
        takeup,
    ]


def update_tape(face, edge, points):
    for index, centre in enumerate(points):
        before = points[max(0, index - 1)]
        after = points[min(len(points) - 1, index + 1)]
        tangent = (after - before).normalized()
        normal = Vector((-tangent.y, tangent.x))
        face.data.vertices[2 * index].co = (*centre, .10)
        face.data.vertices[2 * index + 1].co = (*centre, .43)
        edge.data.vertices[2 * index].co = (*(centre + .013 * normal), .431)
        edge.data.vertices[2 * index + 1].co = (*(centre - .013 * normal), .431)
    face.data.update()
    edge.data.update()


def ease_integral(t, start, end):
    span = end - start
    u = min(1., max(0., (t - start) / span))
    return span * (u**3 - .5 * u**4) + max(0., t - end)


def tape_pose(scene, shot):
    objects = scene.objects
    root = objects["Deck B tape path"]
    supply = objects["Supply reel"]
    takeup = objects["Take-up reel"]
    supply_pack = objects["Supply reel wound tape"]
    takeup_pack = objects["Take-up reel wound tape"]
    shaft = objects["Forward capstan and flywheel"]
    roller = objects["Forward rubber pinch roller"]
    motor = objects["Capstan motor"]
    head_gap = objects["Head gap"]
    face_source = objects["Moving magnetic tape"]
    edge_source = objects["Tape edge through the entire path"]
    points = tape_path(.98, .49)
    face = runtime["strip_geometry"]("Tape in contact with both guides", len(points), face_source.data.materials[0], root)
    edge = runtime["strip_geometry"]("Visible tape edge through both guide arcs", len(points), edge_source.data.materials[0], root)
    face_source.hide_render = edge_source.hide_render = True
    # The thin top edge is a readability aid. The central face remains the contact surface.
    edge.data.materials[0] = studio.material("Tape edge highlight", (.49, .26, .095), .22, .44, .22)
    marker_material = studio.material("Moving tape marks", (.98, .86, .50), .05, .35, .26)
    marks = [objects[f"Tape witness mark {index}"] for index in range(6)]
    for mark in marks:
        mark.data.materials[0] = marker_material
        mark.location.z = .454
    if shot == 4:
        steel = bpy.data.materials["steel"]
        runtime["disc"]("Continuous steel capstan spindle", (0, 0), .108, .61, -.37, steel, shaft)
        runtime["disc"]("Motor pulley spindle", (0, 0), .080, .28, -.78, steel, motor)
        studio.show_tree(roller, False)
        # Keep the head-to-nip tape segment as a reference in the drive view.
        short_points = [Vector((-1.35, TAPE_Y)), Vector((0, TAPE_Y)),
                        Vector((1.62, TAPE_Y)), Vector((2.42, TAPE_Y))]
        short_face = runtime["strip_geometry"]("Tape at the head in the drive view", 4, face_source.data.materials[0], root)
        short_edge = runtime["strip_geometry"]("Tape edge in the drive view", 4, edge.data.materials[0], root)
        update_tape(short_face, short_edge, short_points)
        face.hide_render = edge.hide_render = True
    fade = runtime["ease"]

    def place(t):
        r0 = supply_pack.scale.x
        r1 = takeup_pack.scale.x
        if shot != 4:
            update_tape(face, edge, tape_path(r0, r1))
        travel = runtime["TRAVEL_RATE"] * t
        if shot == 0:
            travel = 27 * fade(t, 1.1, 9.0)
        elif shot == 6:
            release = fade(t, .6, 1.4) - fade(t, 5.2, 5.9)
            extra = 2.4 * (ease_integral(t, 1.4, 2.1) - ease_integral(t, 4.4, 5.2))
            roller_travel = travel - runtime["TRAVEL_RATE"] * (
                ease_integral(t, .6, 1.4) - ease_integral(t, 5.2, 5.9)
            )
            shaft.rotation_euler.z = travel / runtime["CAPSTAN_RADIUS"]
            motor.rotation_euler.z = shaft.rotation_euler.z * .81 / .24
            roller.rotation_euler.z = -roller_travel / runtime["ROLLER_RADIUS"]
            travel += extra
            supply.rotation_euler.z = travel / r0
            takeup.rotation_euler.z = travel / r1
            head_gap.location.y = TAPE_Y - .017 - .26 * release
        for index, mark in enumerate(marks):
            mark.location.x = -1.45 + (index * .50 + travel) % 3

    return place


def build(shot):
    scene, original_pose = runtime["build"](shot)
    place_tape = tape_pose(scene, shot)
    cam = scene.camera
    ease = runtime["ease"]
    camera = runtime["camera"]

    def pose(t):
        original_pose(t)
        place_tape(t)
        if shot == 4:
            orbit = ease(t, 1.0, 7.5)
            camera(cam, (.83, -.65, -.36), (2.35, -5.8 - .8 * orbit, 5.2 - 1.4 * orbit), 5.05)
        elif shot == 5:
            compare = ease(t, 5.4, 8.2)
            camera(cam, (.98 * (1 - compare), -.04, .05), (.1, .75, 9), 6.25 + .95 * compare)

    return scene, pose


if __name__ == "__main__":
    main = runtime["main"]
    main.__globals__["build"] = build
    main()
