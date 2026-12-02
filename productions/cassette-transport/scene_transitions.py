"""Carry the tape path, reel state and camera orientation across the edit."""

from pathlib import Path
import runpy

import bpy
from mathutils import Vector

repair = runpy.run_path(Path(__file__).with_name("scene_contact_repair.py"), init_globals={
    name: globals()[name] for name in ("check_mechanics",) if name in globals()
})
source = repair["runtime"]
studio = source["studio"]
ease = source["ease"]
camera = source["camera"]
TAPE_Y = source["TAPE_Y"]
RATE = source["TRAVEL_RATE"]
CUT = (0, 310, 680, 1015, 1505, 1925, 2299)
FPS = 30
FRONT = ((0, -.06, 0), (0, 0, 9), 7.20)
NIP = ((1.52, -.89, .25), (1.55, 2.0, 9), 2.77)
DRIVE = ((.83, -.65, -.36), (2.35, -6.2, 4.75), 5.05)
CABINET_CLOSE = ((0, 0, -.20), (1.15, 1.4, 9), 7.40)


def between(a, b, amount):
    target = Vector(a[0]).lerp(Vector(b[0]), amount)
    direction = Vector(a[1]).lerp(Vector(b[1]), amount)
    scale = a[2] + (b[2] - a[2]) * amount
    return target, direction, scale


def carry_tape_state(scene, shot):
    objects = scene.objects
    supply = objects["Supply reel"]
    takeup = objects["Take-up reel"]
    supply_pack = objects["Supply reel wound tape"]
    takeup_pack = objects["Take-up reel wound tape"]
    shaft = objects["Forward capstan and flywheel"]
    roller = objects["Forward rubber pinch roller"]
    motor = objects["Capstan motor"]
    face = objects["Tape in contact with both guides"]
    edge = objects["Visible tape edge through both guide arcs"]
    witness_marks = [objects[f"Tape witness mark {i}"] for i in range(6)]
    left_radius, right_radius = .49, .98
    acceleration_reel_angle = 54 / (left_radius + right_radius)
    tape_points = repair["tape_path"](left_radius, right_radius)
    if shot == 4:
        for reel in (supply, takeup, roller):
            reel.hide_render = False
            studio.show_tree(reel, True)
        for obj in [face, edge, *witness_marks]:
            obj.hide_render = False

    def apply(t):
        playing_travel = 27 + RATE * (t + (CUT[shot] - CUT[1]) / FPS)
        travel = playing_travel
        roller_travel = playing_travel
        if shot == 6:
            integral = repair["ease_integral"]
            travel += 2.4 * (integral(t, 1.4, 2.1) - integral(t, 4.4, 5.2))
            roller_travel -= RATE * (integral(t, .6, 1.4) - integral(t, 5.2, 5.9))
        for pack, reel, radius in ((supply_pack, supply, left_radius), (takeup_pack, takeup, right_radius)):
            pack.scale.x = pack.scale.y = radius
            reel.rotation_euler.z = acceleration_reel_angle + (travel - 27) / radius
        shaft.rotation_euler.z = playing_travel / source["CAPSTAN_RADIUS"]
        motor.rotation_euler.z = shaft.rotation_euler.z * .81 / .24
        roller.rotation_euler.z = -roller_travel / source["ROLLER_RADIUS"]
        repair["update_tape"](face, edge, tape_points)
        for index, mark in enumerate(witness_marks):
            mark.location.x = -1.45 + (index * .50 + travel) % 3

    return apply


def drive_cutaway(scene):
    """Reveal the drive beneath the tape while keeping the visible axle in place."""
    objects = scene.objects
    shaft = objects["Forward capstan and flywheel"]
    motor = objects["Capstan motor"]
    roller = objects["Forward rubber pinch roller"]
    root = objects["Deck B tape path"]
    housing = bpy.data.materials["shell"]
    for y in (-1.68, 1.65):
        source["slab"]("Cassette edge", (0, y, -.15), (5.48, .19, .30), housing, root, edge=.06)
    for sign in (-1, 1):
        source["slab"]("Cassette side", (sign * 2.68, 0, -.15), (.18, 3.13, .30), housing, root)
    source["slab"]("Cassette spine", (0, 1.29, .13), (5.45, .31, .16), housing, root)
    source["letter"]("C-60 shell label", "C-60     /     COMPACT CASSETTE", (0, 1.29, .23),
                     .17, bpy.data.materials["cabinet"], root)
    reference_parts = [
        *roller.children_recursive,
        *objects["Supply reel"].children_recursive,
        *objects["Take-up reel"].children_recursive,
        *[o for o in root.children if o.name.startswith(("Cassette edge", "Cassette side",
                                                        "Cassette spine", "C-60 shell label"))],
    ]
    drive_parts = [
        *[o for o in shaft.children if o.name.startswith(("Forward flywheel", "Flywheel witness",
                                                          "Continuous steel"))],
        *motor.children_recursive,
        objects["Capstan drive belt"],
        *[o for o in root.children if o.name.startswith("Transport chassis edge")],
    ]

    def opacity_inputs(parts):
        shaders = {}
        for obj in parts:
            original = obj.data.materials[0]
            if original.name not in shaders:
                material = original.copy()
                surface = material.node_tree.nodes.get("Principled BSDF")
                shaders[original.name] = material, surface.inputs["Alpha"]
            obj.data.materials[0] = shaders[original.name][0]
        return [alpha for _, alpha in shaders.values()]

    references = opacity_inputs(reference_parts)
    drive = opacity_inputs(drive_parts)
    full_tape = [objects["Tape in contact with both guides"], objects["Visible tape edge through both guide arcs"]]
    cut_tape = [objects["Tape at the head in the drive view"], objects["Tape edge in the drive view"]]
    marks = [o for o in root.children if o.name.startswith("Tape witness mark")]

    def show(t):
        cutaway = ease(t, .18, 2.85) * (1 - ease(t, 10.60, 13.65))
        local_section = cutaway >= .92
        for obj in full_tape:
            obj.hide_render = local_section
        for obj in cut_tape:
            obj.hide_render = not local_section
        for obj in marks:
            obj.hide_render = local_section and obj.location.x < -1.33
        for alpha in references:
            alpha.default_value = 1 - cutaway
        for alpha in drive:
            alpha.default_value = cutaway

    return show


def comparison_view(scene, original_pose):
    rows = [scene.objects["Equal angular travel illustration" + suffix] for suffix in ("", ".001")]
    label_parts = [[child for child in row.children if child.name.startswith(
        ("Length of tape advanced", "Length origin", "Length division"))] for row in rows]
    body_radii = (.55, 1.02)

    def pose(t):
        original_pose(t)
        enter = ease(t, .20, 1.30)
        leave = ease(t, 9.62, 11.12)
        separate = enter * (1 - leave)
        for i, (row, parts) in enumerate(zip(rows, label_parts, strict=True)):
            original = Vector((-2.25, (.94, -.96)[i], 0))
            mounted = Vector((source["REELS"][i], source["HUB_Y"], .25))
            row.location = mounted.lerp(original, separate)
            scaling = (.49, .98)[i] / body_radii[i]
            row.scale = (scaling + (1 - scaling) * separate,) * 3
            for obj in parts:
                obj.hide_render = separate < .45
        diagram = ((-.45, -.40, 0), (0, 0, 9), 8.60)
        camera(scene.camera, *between(FRONT, diagram, separate))

    return pose


def build(shot):
    if shot == 2:
        scene, original_pose = source["build"](shot)
        return scene, comparison_view(scene, original_pose)
    # Use the same cassette housing on both sides of the playback-to-fast-forward cut.
    base = 1 if shot == 5 else shot
    scene, original_pose = repair["build"](base)
    apply_tape = carry_tape_state(scene, shot)
    show_drive = drive_cutaway(scene) if shot == 4 else None

    def pose(t):
        original_pose(t)
        apply_tape(t)
        if shot == 1:
            view = between(CABINET_CLOSE, FRONT, ease(t, .12, 1.55))
        elif shot == 3:
            view = between(FRONT, NIP, ease(t, .16, 3.65))
        elif shot == 4:
            show_drive(t)
            around = between(NIP, DRIVE, ease(t, .10, 3.15))
            view = between(around, FRONT, ease(t, 11.20, 13.95))
        elif shot == 5:
            detail = ((.77, -.04, .03), (.10, .75, 9), 6.80)
            amount = ease(t, 1.45, 3.82) * (1 - ease(t, 5.2, 8.1))
            view = between(FRONT, detail, amount)
        else:
            view = FRONT
        camera(scene.camera, *view)

    return scene, pose


if __name__ == "__main__":
    main = source["main"]
    main.__globals__["build"] = build
    main()
