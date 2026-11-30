"""Original qualitative cutaway of the Prusa MMU3 filament path."""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

common = runpy.run_path(str(Path(__file__).resolve().parents[1] / "quarter-turn-faucet" / "scene.py"))
block, camera, cylinder, ease, group, material, pipe, ring, setup = (
    common[name] for name in ("block", "camera", "cylinder", "ease", "group", "material",
                              "pipe", "ring", "setup")
)
LANES = [-2.16, -1.08, 0, 1.08, 2.16]
WIRE = .057
BALL_RADIUS = .075
SENSOR_Y = -1.01
TUBE_MOUTH = -1.18


def axis(name, position, radius, length, finish, direction, parent=None):
    obj = cylinder(name, radius, length, 0, finish, parent, sides=32, edge=.012)
    obj.location = position
    obj.rotation_euler[0 if direction == "y" else 1] = math.pi / 2
    return obj


def tube_mesh(name, finish, parent, radius, *, opened):
    count = 49
    sides = 12 if opened else 10
    vertices = [(0, 0, 0)] * (count * sides)
    columns = sides - 1 if opened else sides
    faces = [(i*sides+j, i*sides+(j+1)%sides, (i+1)*sides+(j+1)%sides,
              (i+1)*sides+j) for i in range(count-1) for j in range(columns)]
    mesh = common["surface"](name, vertices, faces, finish, parent, smooth=True)

    def place(points, fraction=1):
        mesh.hide_render = fraction <= 0
        if mesh.hide_render:
            return
        for i in range(count):
            u = max(0, min(len(points)-1, i/(count-1)*fraction*(len(points)-1)))
            k = min(int(u), len(points)-2)
            centre = points[k].lerp(points[k+1], u-k)
            tangent = (points[k+1] - points[k]).normalized()
            horizontal = tangent.cross(Vector((0, 1, 0))).normalized()
            if horizontal.length < .5:
                horizontal = Vector((1, 0, 0))
            back = tangent.cross(horizontal).normalized()
            if back.y < 0:
                back.negate()
            for j in range(sides):
                angle = (-1.76 + 3.52*j/(sides-1)) if opened else j*math.tau/sides
                offset = horizontal * math.sin(angle) + back * math.cos(angle)
                mesh.data.vertices[i*sides+j].co = centre + radius*offset
        mesh.data.update()
    return place


def curved_path(points):
    points = [Vector(point) for point in points]
    samples = []
    for i in range(len(points)-1):
        a, b = points[i:i+2]
        previous = points[max(0, i-1)]
        following = points[min(len(points)-1, i+2)]
        va, vb = (b-previous)*.5, (following-a)*.5
        for n in range(12):
            t = n/12
            t2, t3 = t*t, t*t*t
            samples.append((2*t3-3*t2+1)*a + (t3-2*t2+t)*va
                           + (-2*t3+3*t2)*b + (t3-t2)*vb)
    return [*samples, points[-1]]


def print_trace(filament, steel, black, slate, gold, shot):
    # Plate-local toolpaths keep the active bead beneath the nozzle in machine space.
    top = -2.14
    bead_height = .055
    nozzle_y = -1.44
    part_x, y_mid, tower_x = -1.38, -2.30, 1.48
    if shot == 0:
        path_points = [(-1.96, y_mid-.31), (-.80, y_mid-.31)]
        finishes = [filament[0]]
        starts, stops = (0.45, 4.10)
    else:
        path_points = []
        finishes = []
        transition = [filament[0], material("Mixed purge", (.30,.36,.25)), filament[2]]
        for row in range(5):
            y = y_mid-.24 + .12*row
            ends = [tower_x-.27, tower_x+.27]
            if row % 2:
                ends.reverse()
            if path_points:
                finishes.append(transition[min(row, 2)])
            path_points.extend((x,y) for x in ends)
            finishes.append(transition[min(row, 2)])
        starts, stops = (9.05, 12.36)

    plate = group("Moving plate")
    block("Bed carriage", (0, -2.18, -3.13), (5.55, 4.03, .28), black, plate)
    block("Build plate", (0, -2.18, -2.94), (5.5, 3.97, .10), steel, plate)
    for i in range(11):
        z = top - .034 - (10-i)*.069
        block("Orange side of printed part", (part_x-.42, y_mid, z),
              (.84, 1.38, .069), filament[0], plate, edge=.012)
        block("Blue side of printed part", (part_x+.42, y_mid, z),
              (.84, 1.38, .069), filament[2], plate, edge=.012)
        block("Purge tower", (tower_x, y_mid, z), (.72, .72, .069),
              filament[0 if i < 6 else 2], plate, edge=.01)

    head = group("Single print head")
    block("Toolhead motor", (0, 0, .37), (.80, .61, .73), slate, head)
    block("Toolhead fan", (.29, -.34, .28), (.44, .22, .42), black, head)
    block("Heater", (0, 0, -.095), (.43, .39, .23), steel, head)
    ring("Nozzle", [(0, -.35), (.045, -.35), (.17, -.21), (.16, -.10), (0, -.10)],
         gold, head, sides=32)
    active = group("Active extrusion front", parent=plate)
    deposited = []
    span = 0.0
    for a, b, finish in zip(path_points[:-1], path_points[1:], finishes, strict=True):
        length = math.dist(a, b)
        obj = block("Extrusion bead", (a[0], a[1], top + bead_height/2),
                    (1, .102, bead_height), finish, plate, edge=.016)
        obj.rotation_euler.z = math.atan2(b[1]-a[1], b[0]-a[0])
        deposited.append((a, b, span, length, obj))
        span += length
    resume = block("Resumed blue extrusion", (-.86, y_mid+.25, top+bead_height/2),
                   (1, .102, bead_height), filament[2], plate, edge=.014)

    def pose(t):
        distance = span * max(0, min(1, (t-starts)/(stops-starts)))
        point = path_points[0]
        for a, b, start, length, strand in deposited:
            amount = max(0, min(1, (distance-start)/length))
            tail = (a[0]+(b[0]-a[0])*amount, a[1]+(b[1]-a[1])*amount)
            strand.hide_render = amount <= 0
            strand.scale.x = max(.0001, amount*length)
            strand.location.x = (a[0]+tail[0])/2
            strand.location.y = (a[1]+tail[1])/2
            if distance >= start:
                point = tail
        printing = starts < t < stops
        lift = 0
        resume.hide_render = True
        if shot == 5 and t < starts:
            approach = ease(t, 7.0, 9.05)
            point = (part_x+(point[0]-part_x)*approach, y_mid+(point[1]-y_mid)*approach)
            lift = .15*(ease(t, 7.00, 7.25)-ease(t, 8.7, 9.05))
        elif shot == 5 and t >= stops:
            back = ease(t, 12.36, 14.02)
            point = (point[0]+(-.86-point[0])*back, point[1]+(y_mid+.25-point[1])*back)
            lift = .15*(ease(t, 12.36, 12.68)-ease(t, 13.70, 14.02))
            progress = max(0, min(1, (t-14.02)/1.12))
            if progress > 0:
                run = .32*progress
                point = (-.86+run, y_mid+.25)
                resume.location.x = -.86+run/2
                resume.scale.x = run
                resume.hide_render = False
                printing = True
        elif shot == 0 and t >= stops:
            lift = .13*ease(t, 4.10, 4.55)
        active.location = (point[0], point[1], top + bead_height)
        active["depositing"] = printing
        plate.location.y = nozzle_y - point[1]
        head.location = (point[0], nozzle_y, top + bead_height + .35 + lift)
    return head, pose


def build(shot):
    scene, cam = setup(shot)
    slate = material("Graphite nylon", (.06, .085, .095))
    orange = material("Prusa orange", (.84, .196, .028))
    steel = material("Tool steel", (.39, .46, .52), .66)
    gold = material("Brass nozzle", (.61, .34, .09), .55)
    white = material("PTFE section edge", (.63, .75, .78))
    black = material("Belt and knobs", (.025, .035, .041))
    colors = [(.98, .22, .065), (.72, .27, .73), (.067, .72, .95),
              (.40, .73, .12), (.94, .63, .09)]
    filament = [material(f"Filament {i + 1}", color, roughness=.38, glow=.28)
                for i, color in enumerate(colors)]
    floor = material("Blue-grey background", (.031, .054, .077), roughness=.65)
    block("Stage", (0, 0, -4.14), (90, 90, .25), floor)
    exterior = shot in (0, 5)
    if exterior:
        # Keep the open-frame printer, bed and single toolhead in the same view.
        for x in (-3.75, 3.75):
            block("Frame upright", (x, -.8, -1.55), (.44, .52, 4.72), orange)
            block("Base rail", (x, -1.35, -3.70), (.62, 6.55, .42), slate)
        block("Top crossbar", (0, -.80, 1.03), (7.9, .48, .57), orange)
        block("X guide", (0, -1.05, -1.26), (7.11, .20, .18), steel)
        display = block("Control panel", (-2.62, -4.48, -3.48), (1.48, .23, .68), orange)
        display.rotation_euler.x = -.32
        screen = block("LCD", (-2.68, -4.62, -3.40), (.93, .057, .34), black)
        screen.rotation_euler.x = -.32
        tool, move_tool = print_trace(filament, steel, black, slate, gold, shot)
    else:
        tool = None
    height = 1.73 if exterior else 0
    base = group("MMU3", (0, 0.3 if exterior else 0, height))
    block("Drive body base", (0, .44, -.75), (5.7, 2.28, .34), slate, base)
    for x in (-2.75, 2.75):
        block("Drive body cheek", (x, .45, -.12), (.36, 2.14, 1.15), slate, base)
    block("Rear guide backbone", (0, 1.39, -.37), (5.62, .46, .28), slate, base)
    for index, x in enumerate(LANES):
        if exterior:
            block("Covered rear entry", (x, 1.3, -.14), (.47, .52, .33), white, base)
        else:
            pipe("Rear PTFE edge", [(x - .11, 3.0, .005), (x - .11, 1.29, .005)],
                 .042, white, base)
            pipe("Rear PTFE edge", [(x + .11, 3.0, .005), (x + .11, 1.29, .005)],
                 .042, white, base)
    axis("Drive axle", (0, .22, -.39), .108, 5.5, steel, "x", base)
    wheels = []
    for x in LANES:
        wheel = group("Toothed feed wheel", (x, .22, -.39), base)
        axis("Hobbed surface", (0, 0, 0), .319, .29, steel, "x", wheel)
        for index in range(16):
            angle = index * math.tau / 16
            tooth = block("Grip ridge", (0, .322 * math.sin(angle), .322 * math.cos(angle)),
                          (.23, .071, .063), steel, wheel, edge=.008)
            tooth.rotation_euler.x = -angle
        wheels.append(wheel)
    idler = group("Idler barrel", (0, .22, .84), base)
    axis("Idler shaft", (0, 0, 0), .125, 5.45, slate, "x", idler)
    for index, x in enumerate(LANES):
        offset = (index - 2) * .85
        y, z = .572 * math.sin(offset), -.572 * math.cos(offset)
        arm = block("Idler arm", (x, y / 2, z / 2), (.36, .21, .63), orange, idler)
        arm.rotation_euler.x = offset
        axis("Idler bearing", (x, y, z), .21, .31, steel, "x", idler)
    if exterior:
        block("Upper body silhouette", (0, .42, 1.30), (5.53, 1.60, .32), slate, base)
        block("Status strip", (0, -.39, 1.26), (4.91, .095, .25), orange, base)
    axis("Selector smooth guide", (0, -.76, -.43), .092, 5.6, steel, "x", base)
    screw = group("Selector lead screw", (0, -.74, .43), base)
    axis("Screw core", (0, 0, 0), .095, 5.6, steel, "x", screw)
    pitch = .31
    thread = [(x, .112*math.sin(-x*math.tau/pitch), .112*math.cos(-x*math.tau/pitch))
              for x in (-2.8+i*5.6/360 for i in range(361))]
    pipe("Helical selector thread", thread, .017, steel, screw)
    for x, y, z in [(-3.05, -.72, .43), (3.0, .22, -.39), (-3.04, .22, .84)]:
        block("Stepper motor", (x, y, z), (.61, .68, .69), black, base)
        block("Stepper end plate", (x, y, z), (.63, .64, .57), slate, base)
    slide = group("Moving selector", parent=base)
    block("Selector left wall", (-.29, -.91, .09), (.26, .62, .65), orange, slide)
    block("Selector right wall", (.29, -.91, .09), (.26, .62, .65), orange, slide)
    block("Selector floor", (0, -.91, -.20), (.69, .62, .20), orange, slide)
    block("Sensor mounting post", (.23, -1.01, .31), (.14, .19, .51), orange, slide)
    block("SuperFINDA probe", (0, SENSOR_Y, .31), (.17, .18, .22), black, slide)
    ball = common["bead"]("SuperFINDA steel ball", (0, SENSOR_Y, BALL_RADIUS), BALL_RADIUS, steel, slide)
    indicator = common["bead"]("Detection overlay", (0, -1.07, .46), .056, filament[3], slide)
    strands = [axis(f"Filament path {i + 1}", (x, 0, 0), WIRE, 1, finish, "y", base)
               for i, (x, finish) in enumerate(zip(LANES, filament))]
    tips = [group(f"Filament tip {i + 1}", parent=base) for i in range(5)]
    tube = tube_mesh("Sectioned PTFE outlet", white, base, .102, opened=True)
    travel = [tube_mesh("Filament in PTFE", filament[i], base, .044, opened=False) for i in (0, 2)]
    if exterior or shot == 4:
        connector = None
        if shot == 4:
            connector = group("Printhead inlet teaching section", (.84, -4.05, -1.33), base)
            block("Printhead shell section", (.48, .17, -.03), (.26, .40, .89), slate, connector)
            block("Printhead shell section", (-.48, .17, -.03), (.26, .40, .89), slate, connector)
            axis("Extruder tooth wheel", (-.185, 0, .01), .163, .26, steel, "y", connector)
            axis("Extruder idler", (.185, 0, .01), .163, .26, steel, "y", connector)
            block("Heat block section", (0, 0, -.44), (.40, .45, .25), steel, connector)
            ring("Brass outlet", [(0, -.72), (.07, -.72), (.15, -.52), (0, -.52)], gold, connector)
        else:
            for i, x in enumerate(LANES):
                pipe("Inlet line", [(x, 2.98, 0), (x*1.42, 3.33, .44),
                     (x*1.58, 3.49, .78)], WIRE, filament[i], base)

    def pose(t):
        if shot == 0:
            retract = ease(t, 4.68, 7.30)
            select = ease(t, 7.48, 8.18)
            advance = ease(t, 8.30, 10.05)
            orange_tip, blue_tip = -2.32 + 1.98 * retract, -.34 - 1.98 * advance
        elif shot == 1:
            select = ease(t, 6.2, 8.10)
            retract, advance = 1, 0
            orange_tip = blue_tip = -.34
        elif shot == 2:
            select, retract = 1, 1
            advance = ease(t, 10.75, 14.8)
            orange_tip, blue_tip = -.34, -.34 - .88 * advance
        elif shot == 3:
            retract = .66*ease(t, .70, 3.4) + .34*ease(t, 4.30, 6.65)
            select, advance = ease(t, 8.30, 9.65), 0
            orange_tip, blue_tip = -2.32 + 1.98 * retract, -.34
        elif shot == 4:
            select, retract = 1, 1
            advance = .40*ease(t, .5, 2.2) + .60*ease(t, 3.50, 9.40)
            orange_tip, blue_tip = -.34, -.34 - 1.98 * advance
        else:
            select = retract = advance = 1
            orange_tip, blue_tip = -.34, -2.32
        slide.location.x = LANES[0]*(1-select) + LANES[2]*select
        screw.rotation_euler.x = (slide.location.x-LANES[0])*math.tau/pitch
        if shot == 2:
            idler.rotation_euler.x = .70*(1-ease(t, 9.1, 10.5))
        else:
            idler.rotation_euler.x = 1.70*(1-select)
        for wheel in wheels:
            feed_rotation = -(orange_tip+2.32 + blue_tip+.34)/.322
            idle_rotation = 7*ease(t, 1.3, 7.0) if shot == 2 else 0
            wheel.rotation_euler.x = feed_rotation + idle_rotation
        for index, (strand, tip, end) in enumerate(zip(
                strands, tips, [orange_tip, -.34, blue_tip, -.34, -.34], strict=True)):
            straight_end = max(TUBE_MOUTH, end)
            strand.location.y = (3+straight_end)/2
            strand.scale.z = 3-straight_end
            tip.location = (LANES[index], end, 0)
        aligned_tip = orange_tip if select < .0001 else blue_tip if select > .9999 else -.34
        lift = ease(-aligned_tip, -SENSOR_Y-.06, -SENSOR_Y+.01)
        ball.location.z = BALL_RADIUS + WIRE*lift
        indicator.hide_render = lift < .96
        if tool:
            move_tool(t)
            end = (tool.location.x, tool.location.y-base.location.y,
                   tool.location.z+.72-base.location.z)
        elif shot == 4:
            end = (.84, -4.05, -.91)
        else:
            end = (slide.location.x, -2.03, -.12)
        x = slide.location.x
        controls = [(x, TUBE_MOUTH, 0), (x, -1.44, .15)]
        if shot in (0, 4, 5):
            controls.extend(((x*.86+end[0]*.14, -1.62, .47), (end[0], end[1]-.12, end[2]+.43)))
        controls.append(end)
        points = curved_path(controls)
        tube(points)
        for tip, strand in zip((orange_tip, blue_tip), travel, strict=True):
            strand(points, max(0, min(1, (TUBE_MOUTH-tip)/1.13)))
        views = (
            ((0, -.38, -.20), (1.35, -5.7, 2.15), 13.4),
            ((0, .30, .12), (1.4, -4.1, 3.75), 8.45),
            ((-.26, .57, .30), (2.4, -4.0, 1.32), 7.52),
            ((-.74, -.13, .19), (.30, -2.95, 4.4), 6.70),
            ((.08, -.92, .14), (1.75, -4.4, 1.60), 2.94),
            ((0, -1.73, -1.10), (2.35, -5.7, 2.72), 11.90),
        )
        target, direction, scale = views[shot]
        if shot == 4:
            follow = ease(t, 4.65, 9.6)
            target = (.08+.38*follow, -.91-1.95*follow, .08-.60*follow)
            scale += 2.05*follow
        if shot == 5:
            close = ease(t, 5.8, 8.9)
            target = Vector(target).lerp(Vector((.22, -1.92, -1.89)), close)
            scale -= 3.55*close
        camera(cam, target, direction, scale - .27 * ease(t, 0, 8))

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot)
    if "check_mechanics" in globals() and check_mechanics(
            scene, pose, count, lambda _graph: {}, model=lambda _graph: None, substeps=2):
        return
    scene.render.resolution_percentage = 40 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 5
    scene.eevee.shadow_ray_count = 1
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(exist_ok=True, parents=True)
    for frame in range(0, count, 5 if args.preview else 1):
        target = directory / f"{frame:05}.jpg"
        if not target.exists():
            scene.frame_set(frame)
            pose(frame / 30)
            scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
