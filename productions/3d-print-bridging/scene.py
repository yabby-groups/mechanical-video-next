"""Original FFF bridge animation, based on the Prusa MK4S tool arrangement."""
import argparse
import json
from math import pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from cinematic import area, render_settings, studio_world, surface


def box(name, loc, size, material, parent=None, radius=.035):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location, obj.dimensions = name, parent, loc, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if radius:
        edge = obj.modifiers.new("Edge radius", "BEVEL")
        edge.width, edge.segments = radius, 3
        obj.modifiers.new("Surface normals", "WEIGHTED_NORMAL")
    return obj


def group(name, position=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location, obj.parent = position, parent
    return obj


def cable(name, material, radius, points, parent=None):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 1
    curve.bevel_depth, curve.bevel_resolution = radius, 3
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for knot, point in zip(line.points, points):
        knot.co = (*point, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(material)
    return obj, line.points


def clamp(t):
    return max(0, min(1, t))


def build(index):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene["shot_index"] = index
    render_settings(scene, "BLENDER_EEVEE", 1920, 1080, 6)
    studio_world(scene, (.37, .49, .64), .46)
    dark = surface("Anodized graphite", (.037, .052, .070), .52, .37)
    steel = surface("Satin steel", (.26, .34, .39), .73, .26)
    gold = surface("Brass nozzle", (.71, .38, .085), .72, .32)
    orange = surface("Tool carriage orange", (.78, .14, .027), .14, .33)
    teal = surface("Deposited PETG", (.021, .36, .35), .20, .34)
    fresh = surface("Fresh bridge trace", (.043, .77, .58), .15, .32)
    amber = surface("Bridge contrast", (.78, .22, .03), .10, .39)
    sky = surface("Airflow indicators", (.03, .65, .99), .1, .29)
    ground = surface("Warm grey lab", (.091, .13, .17), .08, .55)
    box("Studio bench", (0, 0, -.59), (200, 200, .23), ground)
    part = group("Printed object")
    head = group("Moving tool")
    nozzle = None
    if index in (0, 1, 2, 3, 5, 9):
        box("Build plate", (0, .1, -.145), (6.2, 4.4, .24), dark)
        box("Tool body", (0, .16, .72), (1.03, .72, 1.06), orange, head)
        box("Fan shroud", (0, -.28, .60), (.78, .29, .73), dark, head)
        for i in range(4):
            box("Fan slit", (0, -.432, .39+i*.127), (.51, .037, .038), steel, head, .009)
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=.045, radius2=.155, depth=.26)
        nozzle = bpy.context.object
        nozzle.name, nozzle.parent, nozzle.location = "Nozzle tip", head, (0, 0, .13)
        nozzle.data.materials.append(gold)

    if index == 0:
        box("Printer base", (0, .6, -.365), (6.7, 5.05, .25), dark)
        for x in (-3.01, 3.01):
            box("Vertical frame", (x, .99, 2.23), (.29, .51, 4.55), dark)
        box("Upper frame", (0, .99, 4.48), (6.27, .51, .27), dark)
        for z in (2.53, 2.76):
            box("X rail", (0, .60, z), (6.05, .11, .10), steel, radius=.048)
        box("Rear carriage", (0, .44, 1.14), (1.05, .34, .48), dark, head)
        box("Printer base accent", (2.26, -1.89, -.27), (1.35, .36, .21), orange)
        box("Display", (2.26, -2.09, -.23), (.66, .055, .115), steel)

    def stands(x_gap, y=0, slabs=15, center=0):
        for side in (-1, 1):
            for layer in range(slabs):
                width = .88
                box("Layered shoulder", (center+side*(x_gap/2+width/2), y, (layer+.5)*.1),
                    (width, 1.38, .105), teal, part, .028)
        box("Layered base", (center, y, .13), (x_gap+1.76, 1.38, .27), teal, part)

    if index in (0, 1, 2, 3, 5, 9):
        stands(2.58)
        if index in (0, 9):
            for layer in range(9):
                box("Angled phone back", (0, .58+layer*.075, .31+layer*.145),
                    (4.34, .44, .15), teal, part, .035)
        if index == 1:
            for i in range(5):
                box("Bead rests on prior layer", (-1.64, -.49+i*.22, 1.5), (.59, .16, .078),
                    teal, part)
    views = [
        ((6.8,-10,6.1),(0,.36,2.05),8.2), ((2.2,-9,3.45),(0,0,1.05),5.45),
        ((1.45,-8,2.7),(0,0,1.12),5.2), ((2.8,-7,5.4),(0,0,1.1),5.2),
        ((.2,-11,4.55),(0,0,1.08),10.1), ((.15,-9,4.4),(0,0,1.23),5.8),
        ((.15,-2.3,11),(0,0,.42),8.25), ((3.6,-8,5.3),(0,0,1.15),5.8),
        ((.33,-7,5.0),(0,0,1.05),6.3), ((2.7,-8,4.0),(0,-.13,1.04),5.9),
    ]
    eye, focus, width = views[index]
    lens = bpy.data.cameras.new("Inspection camera")
    lens.type, lens.ortho_scale = "ORTHO", width
    cam = bpy.data.objects.new("Inspection camera", lens)
    scene.collection.objects.link(cam)
    scene.camera = cam
    area(scene, "Soft box", (-4,-5,8), (0,0,1), 980, (5.0, 5.0), (1,.88,.74))
    area(scene, "Edge strip", (3,4,6), (0,0,1.1), 1170, (4.0, 4.0), (.61,.82,1))
    area(scene, "Fill", (4,-4,4), (0,0,1), 410, (3.5, 3.5))

    lanes = []
    if index in (0, 2, 3, 5, 9):
        for lane in range(7 if index in (0, 3, 9) else 1):
            y = -.61+lane*.195
            obj, knots = cable(f"Bridge strand {lane}", fresh, .09,
                               [(-1.43, y, 1.526)]*32, part)
            lanes.append((obj, knots, y))
    if index == 4:
        for center, span, droop, mat in ((-3.1,1.45,.12,fresh),(1.72,4.2,.65,amber)):
            stands(span, center=center)
            for off in (-.39, -.13, .13, .39):
                cable("Schematic sag", mat, .055,
                      [(center-span/2-.17+(span+.34)*i/36,off,1.531-droop*sin(pi*i/36))
                       for i in range(37)], part)
    airflow = []
    if index == 5:
        for i in range(6):
            obj, _ = cable("Airflow diagram", sky, .025,
                           [(0,0,0),(.032,-.04,.04),(.07,-.115,.086)], head)
            airflow.append(obj)
    oriented = []
    if index == 6:
        for center, vertical, material in ((-2.03,False,amber),(2.03,True,fresh)):
            for side in (-1,1):
                box("Rectangular opening end", (center+side*1.54,0,.29), (.28,1.87,.56), teal, part)
                box("Rectangular opening side", (center,side*.82,.29), (2.92,.25,.56), teal, part)
            for j in range(8):
                a,b = ((center-1.45,-.63+.18*j,.60),(center+1.45,-.63+.18*j,.60))
                if vertical:
                    a,b = ((center-1.30+.37*j,-.81,.60),(center-1.30+.37*j,.81,.60))
                obj, _ = cable("Orientation changes the span", material,.051,[a,b],part)
                oriented.append((obj,j))
    steps = []
    if index == 7:
        for layer in range(19):
            steps.append(box("Overhang layer with partial overlap", (layer*.105,0,.075+layer*.101),
                (1.61,1.57,.108), teal if layer%4 else fresh, part, .028))
    if index == 8:
        for layer in range(21):
            h = .055+layer*.087
            for j, (x,y,sx,sy) in enumerate(((-1.47,0,.52,2.13),(1.47,0,.52,2.13),
                                            (0,-.89,2.43,.34),(0,.89,2.43,.34))):
                obj = box("Contour around upright opening", (x,y,h), (sx,sy,.091),
                         fresh if j%2 else teal, part, .028)
                steps.append(obj)
    brace = group("Removable lattice", parent=part)
    if index == 9:
        for i in range(5):
            for j in range(3):
                box("Sacrificial support column", (-.96+i*.48,-.4+j*.4,.87),
                    (.075,.075,1.32), amber, brace, .014)
        for level in (.43,.84,1.24):
            for j in range(3):
                box("Sacrificial support lattice", (0,-.4+j*.4,level),
                    (2.20,.08,.073), amber, brace,.014)

    def pose(t):
        progress = clamp(t/3.75)
        seq = progress*6.999 if index in (0,3) else progress
        draw = 0.
        for i, (obj, knots, y) in enumerate(lanes):
            draw = clamp(seq-i) if index != 9 else 1
            obj.hide_render = draw <= .0001
            obj["extent"] = draw
            for j, knot in enumerate(knots):
                u = draw*j/(len(knots)-1)
                knot.co = (-1.43+2.86*u,y,1.526-.064*sin(pi*u)*sin(pi*j/(len(knots)-1)),1)
        active = min(int(seq),len(lanes)-1)
        if lanes:
            y = lanes[active][2]
            d = clamp(seq-active)
            head.location = (-1.43+2.86*d,y,1.526)
        if index == 1:
            head.location = (-1.65,-.55+1.10*progress,1.54)
        if index == 9:
            head.location = (2.9,.6,2.2)
            brace.location.y = -2.1*clamp((t-.45)/2.4)
        for i, obj in enumerate(airflow):
            drift = (t*2.9+i/6)%1
            obj.location = ((i-2.5)*.068, -.37+.38*drift, .45-.42*drift)
        for obj, i in oriented:
            obj.hide_render = progress*9 < i+1
        for i, obj in enumerate(steps):
            obj.hide_render = progress*(len(steps)+1) < i+1
        cam.location = Vector(eye)+Vector((.18,-.08,.12))*progress
        cam.rotation_euler = (Vector(focus)-cam.location).to_track_quat("-Z","Y").to_euler()
        scene["progress"] = progress
    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot)
    if "check_mechanics" in globals():
        def sample(_):
            return {"progress": scene["progress"]}
        if check_mechanics(scene, pose, count, sample, model=lambda _: None):
            return
    scene.render.resolution_percentage = 42 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 6
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    rendered = {}
    for frame in range(0, count, 4 if args.preview else 1):
        result = folder / f"{frame:05d}.jpg"
        phase = min(frame, 129 if args.shot==5 else 115)
        if not result.exists():
            if phase in rendered:
                result.hardlink_to(rendered[phase])
            else:
                pose(phase/30)
                scene.render.filepath = str(result)
                bpy.ops.render.render(write_still=True)
        rendered[phase] = result


if __name__ == "__main__":
    main()
