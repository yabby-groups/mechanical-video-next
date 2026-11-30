"""Original, qualitative reconstruction of the CP2025 Tray 1 paper path."""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "quarter-turn-faucet"))
from scene import block, camera, cylinder, ease, group, material, pipe, setup, surface

FPS = 30
THICKNESS = .055
RADIUS = .74
PAD_START = -.225
HANDOFF = 2.05
LEADING_EDGE = -.44
SHEET_LENGTH = 5.7
SHOTS = (
    ("normal", (0, -.45, .8), (.20, -1, .34), 10.8),
    ("exterior", (-1, 0, 1.55), (-.80, -1, .67), 15.2),
    ("normal", (-.65, -.05, .32), (-.55, -1, .64), 8.6),
    ("drive", (.05, -.87, .57), (-.25, -1, .62), 9.5),
    ("normal", (-.35, -.38, .36), (-.06, -1, .22), 5.7),
    ("forces", (-.28, -.34, .62), (.05, -1, .18), 5.9),
    ("handoff", (1.2, -.17, .36), (-.08, -1, .34), 7.9),
    ("double", (-.15, -.32, .40), (.10, -1, .31), 7.1),
    ("slip", (-.15, -.32, .40), (.10, -1, .31), 7.1),
    ("load", (-3.92, 0, .16), (-.40, -1, 1.7), 10.1),
    ("cassette", (-.29, 0, -.51), (-.78, -1, .53), 12.7),
    ("normal", (0, -.45, .57), (.13, -1, .36), 9.7),
)


def axial(name, x, y, z, radius, width, finish, *, sides=64):
    obj = cylinder(name, radius, width, 0, finish, sides=sides, edge=min(.025, width / 4))
    obj.location = x, y, z
    obj.rotation_euler.x = math.pi / 2
    return obj


def colors():
    palette = {
        "housing": ((.58, .64, .65), .04, .32),
        "recess": ((.13, .19, .21), .18, .37),
        "tray": ((.19, .27, .31), .11, .33),
        "light": ((.80, .83, .81), .08, .36),
        "metal": ((.51, .61, .68), .71, .25),
        "rubber": ((.04, .059, .073), .01, .62),
        "ring": ((.25, .36, .41), .16, .37),
        "pad": ((.25, .43, .32), .01, .70),
        "blue": ((.15, .60, .94), .01, .54),
        "yellow": ((.91, .57, .14), .01, .59),
        "white": ((.82, .84, .74), .01, .65),
        "edge": ((.24, .31, .36), .06, .58),
        "gold": ((.74, .36, .092), .45, .31),
        "ground": ((.085, .12, .15), .07, .51),
    }
    return {name: material(name, *values) for name, values in palette.items()}


def printer(finish, *, full=False):
    shell = group("Front housing")
    block("Drawer face", (-.65, 0, -.94), (.24, 6.25, .57), finish["housing"], shell, .10)
    block("Recessed drawer pull", (-.79, 0, -.91), (.08, 2.5, .14), finish["recess"], shell, .05)
    block("Front curved upper face", (-.52, 0, 2.95), (.60, 6.25, 2.05),
          finish["housing"], shell, .28)
    block("Control panel", (-.84, 2.19, 3.46), (.34, 1.14, .67), finish["recess"], shell, .12)
    block("Display", (-1.01, 2.19, 3.58), (.035, .73, .23), finish["blue"], shell, .035)
    for i in range(3):
        block(f"Panel button {i}", (-1.02, 1.92 + .27*i, 3.30),
              (.05, .14, .115), finish["light"], shell, .04)
    block("Far side enclosure", (2.56, 3.02, 1.52), (6.8, .32, 4.96),
          finish["housing"], shell, .14)
    if full:
        block("Near side enclosure", (2.56, -3.02, 1.52), (6.8, .32, 4.96),
              finish["housing"], shell, .14)
        for i in range(8):
            block(f"Air grille {i}", (2.65+.30*i, -3.19, .19), (.14, .026, .44),
                  finish["recess"], shell, .02)
        for y in (-2.45, 2.45):
            block("Output well rim", (2.92, y, 4.02), (6.0, .72, .22), finish["housing"], shell, .09)
        block("Output well", (2.94, 0, 3.88), (5.90, 4.17, .19), finish["recess"], shell, .08)
        block("Raised rear edge", (5.67, 0, 4.03), (.48, 5.4, .42), finish["housing"], shell, .12)
        block("Rear body", (5.78, 0, 1.47), (.48, 6.10, 4.88), finish["housing"], shell, .13)
    return shell


def paper(name, finish, *, width=2.08, section_edge=None):
    # Four corners per station. World z is deformed along the route.
    offset = [SHEET_LENGTH*i/48 for i in range(49)]
    faces = [(0, 3, 2, 1), (192, 193, 194, 195)]
    for k in range(48):
        for side in range(4):
            a = 4*k+side
            b = 4*k+(side+1)%4
            faces.append((a, b, b+4, a+4))
    near = -width if section_edge is None else section_edge
    vertices = [(-x, y, z) for x in offset
                for y, z in ((near, 0), (width, 0), (width, -THICKNESS), (near, -THICKNESS))]
    obj = surface(name, vertices, faces, finish)
    return obj, offset


def profile(x):
    return .21 * ease(x, .72, HANDOFF) + .85 * ease(x, 2.55, 5.4)


def lay(sheet, front, height, *, skew=0):
    obj, stations = sheet
    obj.location.x = front
    obj.rotation_euler.z = skew
    for station, offset in enumerate(stations):
        z = height + profile(front - offset)
        for side in range(4):
            obj.data.vertices[station*4+side].co.z = z - (THICKNESS if side >= 2 else 0)
    obj.data.update()


def arrow(name, start, end, finish):
    root = group(name)
    tip = Vector(end)
    origin = Vector(start)
    middle = tip.lerp(origin, .23)
    pipe(name + " stem", [origin, middle], .027, finish, root)
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=.09, depth=(tip-middle).length,
                                   location=(tip+middle)/2)
    head = bpy.context.object
    head.name = name + " head"
    head.rotation_euler = (tip-middle).to_track_quat("Z", "Y").to_euler()
    head.data.materials.append(finish)
    head.parent = root
    return root


def set_visible(root, visible):
    for obj in root.children_recursive:
        obj.hide_render = not visible


def main_module(finish, *, show_contact=False):
    block("Tray 1 floor", (-3.05, 0, -.73), (6.1, 5.14, .25), finish["tray"], edge=.13)
    block("Tray extension", (-5.34, 0, -.73), (2.9, 3.7, .14), finish["tray"], edge=.10)
    for y in (-2.60, 2.60):
        block("Tray lip", (-3.6, y, -.61), (4.98, .19, .40), finish["tray"], edge=.07)
    for y in ((2.32,) if show_contact else (-2.32, 2.32)):
        block("Feed frame", (.26, y, -.29), (1.73, .26, .65), finish["recess"], edge=.07)
    for x in (.36, 1.02, 1.68, 2.34, 3.0):
        block("Lower paper guide", (x, 0, profile(x)-.24), (.54, 4.55, .17),
              finish["tray"], edge=.05)
    for y in (-1.87, -.92, .92, 1.87):
        pipe("Paper path rib", [(x, y, profile(x)-.15) for x in (.31, .70, 1.0, 1.5, 1.82, 2.1, 2.58, 3.1)],
             .022, finish["ring"])
    wheel = axial("Pickup tire", 0, 0, RADIUS, RADIUS, .89, finish["rubber"], sides=96)
    # Light marker on the wheel's cheek reveals spin without altering the contact surface.
    cap = axial("Rotating cheek", 0, 0, RADIUS, .66, .069, finish["ring"])
    cap.location.y = -.46
    marker = block("Tire rotation marker", (0, 0, 0), (.09, .08, .29), finish["blue"], edge=.025)
    marker.parent = cap
    marker.location = .37, .32, .055
    shaft = axial("Pickup shaft", 0, 0, RADIUS, .115, 5.13, finish["light"])
    for y in (-.58, .58, -2.22, 2.22):
        axial("Shaft hub", 0, y, RADIUS, .255, .22, finish["metal"])
    pad = block("Separation pad", (.065, 0, -.1175), (.58, .91, .125),
                finish["pad"], edge=.012)
    carrier = block("Separation-pad carrier", (.08, 0, -.29), (.76, 1.15, .22),
                    finish["recess"], edge=.05)
    transport = axial("Downstream feed tire", HANDOFF, 0, .57, .36, 1.2, finish["rubber"])
    transport_mark = block("Downstream rotation marker", (0, 0, 0), (.06,.14,.06), finish["blue"], edge=.019)
    transport_mark.parent = transport
    transport_mark.location = .24,.06,.62
    support = axial("Downstream support", HANDOFF, 0, -.035, .19, 1.28, finish["ring"])
    axial("Next roller", 3.64, 0, profile(3.64)+.38, .38, 1.35, finish["ring"])
    near_edge = -.28 if show_contact else None
    sheets = [paper("Top sheet", finish["blue"], section_edge=near_edge),
              paper("Second sheet", finish["yellow"], section_edge=near_edge)]
    sheets.extend(paper(f"Stack sheet {i:02}", finish["white" if i%2 else "edge"],
                        section_edge=near_edge) for i in range(3, 12))
    guides = [block(f"Paper-width guide {s}", (-2.30, s*2.42, -.32), (1.4,.14,.45),
                    finish["light"], edge=.04) for s in (-1,1)]
    return wheel, cap, shaft, pad, carrier, transport, support, sheets, guides


def drivetrain(finish):
    # Control/drive connections diagrammed as coaxial hubs and abstract links.
    motor = axial("M5 pickup motor", .55, -2.57, -.20, .48, .80, finish["metal"])
    motor_socket = axial("M5 motor shaft", .55, -3.03, -.20, .135, .19, finish["gold"])
    rotor = block("Motor shaft marker", (0, 0, 0), (.055, .12, .046), finish["blue"], edge=.012)
    rotor.parent = motor_socket
    rotor.location = .02,.056,.11
    block("SL1 control solenoid", (-.87,-2.62,.47), (.54,.71,.50), finish["metal"])
    actuator = block("SL1 plunger", (-.55,-2.62,.47), (.46,.22,.19), finish["gold"])
    link = arrow("M5 drive path", (.54,-3.23,-.02), (0,-3.23,.65), finish["blue"])
    control = arrow("SL1 control path", (-.69,-3.19,.47), (-.09,-3.19,.69), finish["gold"])
    return motor_socket, actuator, link, control


def cassette(finish):
    drawer = group("Tray 2 cassette")
    block("Tray 2 base", (1.65, 0, -1.14), (6.35, 5.58, .29), finish["tray"], drawer, .10)
    block("Tray 2 front", (-1.52, 0, -.82), (.29, 5.76, .76), finish["housing"], drawer, .09)
    for y in (-2.66, 2.66):
        block("Cassette side", (1.58, y, -.86), (6.29, .23, .58), finish["recess"], drawer, .07)
    top = axial("Tray 2 pickup roller", 4.26, 0, -.34, .40, .87, finish["rubber"])
    lower = axial("Tray 2 separation roller", 4.5, 0, -.89, .24, .87, finish["pad"])
    block("Tray 2 paper stack", (1.5, 0, -.69), (5.1, 4.20, .34), finish["white"], drawer, .04)
    return drawer, top, lower


def feed_pose(time, *, mode, start, pace):
    progress = (time-start)/pace
    drive = ease(progress, 0, 1)
    traveling = 2.70 * drive + 3.60 * ease(progress, .86, 2.25)
    if mode == "slip":
        return .12 * ease(progress, .10, .43), 0, -3.65*drive
    second = .265 * ease(progress, 0, .30)
    if mode == "double":
        second = traveling
    return traveling, second, -min(traveling, 5.665)/RADIUS


def build(shot):
    mode, target, direction, scale = SHOTS[shot]
    scene, cam = setup(shot)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .63
    scene.eevee.taa_render_samples = 8
    finish = colors()
    block("Studio surface", (0,0,-1.63), (180,180,.30), finish["ground"])
    if mode in {"exterior", "cassette", "normal", "handoff"}:
        printer(finish, full=mode == "exterior")
    wheel, cap, shaft, pad, carrier, transport, support, sheets, guides = main_module(finish, show_contact=shot in {4,5,6,7,8})
    hardware = drivetrain(finish) if mode == "drive" else None
    arrows = ()
    if mode == "forces":
        arrows = (
            arrow("Top drives forward", (-1.78, -.64, .26), (-.60,-.64,.26), finish["blue"]),
            arrow("Bottom resists", (-.59,-.64,-.24), (-1.75,-.64,-.24), finish["gold"]),
        )
    secondary = cassette(finish) if mode == "cassette" else None
    timings = (.08, .84, 1.05, 2.35, 1.40, 3.25, .95, 1.93, 1.50, 0, 0, .16)
    speeds = (.96, 1.40, 1.64, 1.50, 1.90, 1.50, 1.47, 1.81, 1.45, 1, 1, 1.28)

    def pose(t):
        camera(cam, target, direction, scale)
        if mode in {"exterior", "drive", "load", "cassette"}:
            shift = ease(t, .20, 3.40)
            camera(cam, Vector(target) + Vector((.31*shift, 0, .04*shift)),
                   (direction[0]+.16*shift, direction[1], direction[2]), scale-.55*shift)
        if mode == "exterior":
            # Hinge line remains at the paper entry. The front tray folds out.
            opening = 1-ease(t, .25, 2.15)
            for obj in bpy.data.objects:
                if obj.name in {"Tray 1 floor","Tray extension"} or obj.name.startswith("Tray lip"):
                    if "closed_location" not in obj:
                        obj["closed_location"] = obj.location[:]
                    x,y,z = obj["closed_location"]
                    angle = 1.25*opening
                    obj.location = x*math.cos(angle), y, z-x*math.sin(angle)
                    obj.rotation_euler.y = angle
        if secondary:
            secondary[0].location.x = -2.4 * ease(t, .25, 2.50)
        start, pace = timings[shot], speeds[shot]
        top, next_sheet, angle = feed_pose(t, mode=mode, start=start, pace=pace)
        if mode in {"exterior", "load", "cassette"}:
            top = next_sheet = angle = 0
        pad_approach = next_sheet + (.475 * ease(next_sheet, 0, .16) if mode == "double" else 0)
        double_depth = THICKNESS * ease(pad_approach, .10, .205)
        wheel.rotation_euler.y = cap.rotation_euler.y = shaft.rotation_euler.y = angle
        # Rotate around the axle in world coordinates, preserving the axle's direction.
        for part in (wheel, cap, shaft):
            part.rotation_euler = (math.pi/2, angle, 0)
            part.rotation_mode = "XYZ"
        pad_top = -THICKNESS-double_depth
        pad.location.z = pad_top-.0625
        carrier.location.z = -.29-double_depth
        if mode == "double":
            support.location.z = -.035 - THICKNESS * ease(next_sheet, 1.80, 2.01)
        transport.rotation_mode = "XYZ"
        transport.rotation_euler = (math.pi/2, -max(0, top-2.015)/.36, 0)
        for index, sheet in enumerate(sheets):
            distance = top if index == 0 else next_sheet if index == 1 else 0
            height = -index*THICKNESS
            skew = 0
            if mode == "load":
                straight = ease(t, .45, 2.55)
                distance = -.82+.50*straight + (1-straight)*(.18*(index%3))
                skew = (1-straight)*(.10-.06*(index%4))
            lead = LEADING_EDGE + distance
            if index == 0 and mode != "load":
                lead += .475
            if index == 1 and mode == "double":
                lead += .475 * ease(next_sheet, 0, .16)
            lay(sheet, lead, height, skew=skew)
            sheet[0].hide_render = mode in {"exterior", "cassette"}
        for sign, guide in zip((-1,1), guides):
            guide.location.y = sign*(2.42-.245*ease(t, 3.10, 5.72)) if mode == "load" else sign*2.42
        if hardware:
            socket, actuator, link, control = hardware
            socket.rotation_mode = "XYZ"
            socket.rotation_euler = (math.pi/2, angle*1.38, 0)
            actuator.location.x = -.55 + .16*(ease(t, .62, 1.22)-ease(t, 4.45, 5.1))
            set_visible(link, 1.8 <= t <= 5.15)
            set_visible(control, .70 <= t <= 3.20)
        if arrows:
            set_visible(arrows[0], 1.13 <= t <= 5.6)
            set_visible(arrows[1], 1.13 <= t <= 5.6)

    def measure(graph):
        return {"leading_edge": sheets[0][0].evaluated_get(graph).matrix_world.translation.x,
                "shaft_angle": wheel.evaluated_get(graph).rotation_euler.y}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot)
    if "check_mechanics" in globals():
        if check_mechanics(scene, pose, count, measure, model=lambda graph: None, substeps=2):
            return
    scene.render.resolution_percentage = 42 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 8
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(exist_ok=True)
    previous = None
    for frame in range(0, count, 3 if args.preview else 1):
        scene.frame_set(frame)
        pose(frame/FPS)
        path = directory / f"{frame:05}.jpg"
        signature = tuple(
            (obj.location[:], obj.rotation_euler[:], obj.hide_render)
            for obj in scene.objects
        ) + (scene.camera.data.ortho_scale,)
        if not path.is_file():
            if previous and previous[0] == signature:
                os.link(previous[1], path)
            else:
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        previous = signature, path


if __name__ == "__main__":
    main()
