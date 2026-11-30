"""Original qualitative cutaway of the Prusa MMU3 filament path."""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

import bpy

common = runpy.run_path(str(Path(__file__).resolve().parents[1] / "quarter-turn-faucet" / "scene.py"))
block, camera, cylinder, ease, group, material, pipe, ring, setup = (
    common[name] for name in ("block", "camera", "cylinder", "ease", "group", "material",
                              "pipe", "ring", "setup")
)
LANES = [-2.16, -1.08, 0, 1.08, 2.16]
WIRE = .057


def axis(name, position, radius, length, finish, direction, parent=None):
    obj = cylinder(name, radius, length, 0, finish, parent, sides=32, edge=.012)
    obj.location = position
    obj.rotation_euler[0 if direction == "y" else 1] = math.pi / 2
    return obj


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
        block("Bed carriage", (0, -2.18, -3.13), (5.55, 4.03, .28), black)
        block("Build plate", (0, -2.18, -2.94), (5.5, 3.97, .10), steel)
        block("X guide", (0, -1.05, -1.26), (7.11, .20, .18), steel)
        display = block("Control panel", (-2.62, -4.48, -3.48), (1.48, .23, .68), orange)
        display.rotation_euler.x = -.32
        screen = block("LCD", (-2.68, -4.62, -3.40), (.93, .057, .34), black)
        screen.rotation_euler.x = -.32
        tower_x, tower_y = 1.53, -2.39
        for layer in range(11):
            block("Printed striped part", (-1.43, -2.3, -2.84 + .073 * layer),
                  (1.66, 1.38, .073), filament[0 if layer < 6 else 2], edge=.02)
            block("Purge tower", (tower_x, tower_y, -2.84 + .073 * layer),
                  (.70, .70, .073), filament[0 if layer < 6 else 2], edge=.01)
        tool = group("Single print head")
        block("Toolhead motor", (0, 0, .37), (.80, .61, .73), slate, tool)
        block("Toolhead fan", (.22, -.35, .21), (.54, .25, .53), black, tool)
        block("Heater", (0, 0, -.095), (.43, .39, .23), steel, tool)
        ring("Nozzle", [(0, -.35), (.071, -.35), (.17, -.21), (.16, -.10), (0, -.10)],
             gold, tool, sides=32)
        purge = [block("New extrusion", (tower_x, tower_y - .32 + i*.101, -2.04),
                       (.64, .085, .068), filament[0 if i < 3 else 2], edge=.012)
                 for i in range(7)]
    else:
        tool = None
        purge = []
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
    axis("Selector screw", (0, -.74, .43), .104, 5.6, steel, "x", base)
    for index in range(30):
        axis("Screw crest", ((index - 14.5)*.178, -.74, .43), .128, .039, steel, "x", base)
    for x, y, z in [(-3.05, -.72, .43), (3.0, .22, -.39), (-3.04, .22, .84)]:
        block("Stepper motor", (x, y, z), (.61, .68, .69), black, base)
        block("Stepper end plate", (x, y, z), (.63, .64, .57), slate, base)
    slide = group("Moving selector", parent=base)
    block("Selector left wall", (-.29, -.91, .09), (.26, .62, .65), orange, slide)
    block("Selector right wall", (.29, -.91, .09), (.26, .62, .65), orange, slide)
    block("Selector floor", (0, -.91, -.20), (.69, .62, .20), orange, slide)
    block("Sensor mounting post", (.23, -1.01, .31), (.14, .19, .51), orange, slide)
    block("SuperFINDA probe", (0, -1.01, .39), (.17, .18, .22), black, slide)
    ball = common["bead"]("SuperFINDA steel ball", (0, -1.01, -.062), .075, steel, slide)
    indicator = common["bead"]("Detection overlay", (0, -1.07, .66), .056, filament[3], slide)
    strands = [axis(f"Filament path {i + 1}", (x, 0, 0), WIRE, 1, finish, "y", base)
               for i, (x, finish) in enumerate(zip(LANES, filament))]
    tips = [group(f"Filament tip {i + 1}", parent=base) for i in range(5)]
    def guide(name, finish, radius, parent):
        return pipe(name, [(0, 0, i / 4) for i in range(5)], radius, finish, parent, bezier=True)

    def place(curve, points):
        for knot, point in zip(curve.data.splines[0].bezier_points, points, strict=True):
            knot.co = point

    if exterior or shot == 4:
        tube = [guide("PTFE guide edge", white, .038, base) for _ in range(2)]
        travel = [guide("Filament in PTFE", filament[i], .044, base) for i in (0, 2)]
        connector = None
        if shot == 4:
            connector = group("Printhead inlet teaching section", (.84, -4.05, -1.33), base)
            block("Printhead shell section", (.36, 0, 0), (.44, .73, .84), slate, connector)
            block("Printhead shell section", (-.36, 0, 0), (.44, .73, .84), slate, connector)
            axis("Extruder tooth wheel", (-.185, 0, .01), .163, .26, steel, "y", connector)
            axis("Extruder idler", (.185, 0, .01), .163, .26, steel, "y", connector)
            block("Heat block section", (0, 0, -.44), (.40, .45, .25), steel, connector)
            ring("Brass outlet", [(0, -.72), (.07, -.72), (.15, -.52), (0, -.52)], gold, connector)
        else:
            for i, x in enumerate(LANES):
                pipe("Inlet line", [(x, 2.98, 0), (x*1.42, 3.33, .44),
                     (x*1.58, 3.49, .78)], WIRE, filament[i], base)
    else:
        pipe("Section edge of moving outlet", [(0, -1.16, .13), (0, -1.46, .13),
             (0, -1.80, .06), (0, -2.24, -.12)], .046, white, slide)
        tube, travel = [], []

    def route(tip_fraction, controls):
        # Rebuild the visible portion of a curved strand with the same endpoints as its guide.
        points = []
        for index in range(5):
            segment = (len(controls)-1) * index/4 * tip_fraction
            left = min(int(segment), len(controls)-2)
            fraction = segment-left
            a, b = controls[left:left+2]
            points.append(tuple(start + (end-start)*fraction for start, end in zip(a,b)))
        return points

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
            orange_tip, blue_tip = -.34, -.34 - 1.50 * advance
        elif shot == 3:
            retract = .69*ease(t, .70, 4.00) + .31*ease(t, 4.10, 5.7)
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
        if shot == 2:
            idler.rotation_euler.x = .70*(1-ease(t, 9.1, 10.5))
        else:
            idler.rotation_euler.x = 1.70*(1-select)
        for wheel in wheels:
            wheel.rotation_euler.x = -6.2 * retract + 6.2 * advance + (7 if shot == 2 else 0)*ease(t, 1.3, 7.0)
        for index, (strand, tip, end) in enumerate(zip(
                strands, tips, [orange_tip, -.34, blue_tip, -.34, -.34], strict=True)):
            strand.location.y = (3+end)/2
            strand.scale.z = 3-end
            tip.location = (LANES[index], end, 0)
        present = orange_tip <= -1.035 and select < .0001 or blue_tip <= -1.035 and select > .9999
        ball.location.z = .080 if present else -.030
        indicator.hide_render = not present
        if tool:
            blend = ease(t, 7.0, 9.05) - ease(t, 12.35, 14.2) if shot == 5 else 0
            sweep = .29 * math.sin(t * 7.8) * (ease(t, 9.15, 9.40) - ease(t, 12.15, 12.35)) if shot == 5 else 0
            initial_print = .17 * math.sin(t * 3.3) * (1 - ease(t, 3.3, 4.6)) if shot == 0 else 0
            # The MK4S bed supplies Y travel. The head traverses only the X guide.
            tool.location = (-1.18 + 2.71*blend + sweep + initial_print, -1.44, -1.73)
            bed_shift = 1.0 + .29*blend + .024*math.sin(t*7.8)*blend
            for obj in bpy.context.scene.objects:
                if obj.name.startswith(("Build plate", "Bed carriage", "Printed striped part", "Purge tower")):
                    obj.delta_location.y = bed_shift
            for index, bead in enumerate(purge):
                bead.delta_location.y = bed_shift
                bead.hide_render = shot != 5 or t < 9.35 + .41*index
        if tube:
            if tool:
                end = (tool.location.x, tool.location.y - base.location.y,
                       tool.location.z + .72 - base.location.z)
            else:
                end = (.84, -4.05, -.91)
            start_x = slide.location.x
            controls = [(start_x, -1.11, 0), (start_x, -1.36, .02),
                        (start_x*.80 + end[0]*.20, -1.68, .55),
                        (end[0], end[1]-.08, end[2]+.8), end]
            for offset, curve in zip((-.084, .084), tube, strict=True):
                place(curve, [(x+offset, y, z) for x,y,z in controls])
            for tip, curve in zip((orange_tip, blue_tip), travel, strict=True):
                fraction = max(0, min(1, (-tip-1.11)/1.20))
                curve.hide_render = fraction < .025
                if not curve.hide_render:
                    place(curve, route(fraction, controls))
        views = (
            ((0, -.38, -.20), (1.35, -5.7, 2.15), 13.4),
            ((0, .30, .12), (1.4, -4.1, 3.75), 8.45),
            ((-.26, .57, .30), (2.4, -4.0, 1.32), 7.52),
            ((-.74, -.13, .19), (.30, -2.95, 4.4), 6.70),
            ((.08, -.91, .08), (2.60, -4.4, 2.80), 3.38),
            ((0, -1.25, -.72), (1.60, -5.7, 2.72), 12.30),
        )
        target, direction, scale = views[shot]
        if shot == 4:
            follow = ease(t, 4.65, 9.6)
            target = (.08+.38*follow, -.91-1.95*follow, .08-.60*follow)
            scale += 2.05*follow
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
    scene.eevee.taa_render_samples = 4 if args.preview else 8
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
