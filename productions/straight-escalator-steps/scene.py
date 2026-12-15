"""Original cutaway of the step band of a straight escalator."""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from cinematic import area, studio_world

geo = runpy.run_path(str(ROOT / "productions/quarter-turn-faucet/scene.py"))
block, group, cylinder, pipe, mesh = (
    geo[name] for name in ("block", "group", "cylinder", "pipe", "surface")
)
GRADE = math.pi / 6
LOW = 1.95
TRANSITION = 1.80
ARC = TRANSITION * GRADE
SLOPE = 5.50
HIGH = LOW + ARC + SLOPE + ARC + 1.95
RADIUS = .84
HALF = HIGH + math.pi * RADIUS
LOOP = 2 * HALF
STEP_COUNT = 40
PITCH = LOOP / STEP_COUNT
TRAILING = -.47
TREAD = .235
ROD_WIDTH = 1.21
TRACK_Y = (.56, .72)


def rise(s):
    """Unit-speed geometry from the lower floor to the upper terminal."""
    if s <= LOW:
        return s, 0
    distance = s - LOW
    turn_x = TRANSITION * math.sin(GRADE)
    turn_z = TRANSITION * (1 - math.cos(GRADE))
    slope_x = SLOPE * math.cos(GRADE)
    slope_z = SLOPE * math.sin(GRADE)
    if distance < ARC:
        angle = distance / TRANSITION
        return LOW + TRANSITION * math.sin(angle), TRANSITION * (1 - math.cos(angle))
    distance -= ARC
    if distance < SLOPE:
        return LOW + turn_x + distance * math.cos(GRADE), turn_z + distance * math.sin(GRADE)
    distance -= SLOPE
    if distance < ARC:
        angle = GRADE - distance / TRANSITION
        return (LOW + 2 * turn_x + slope_x - TRANSITION * math.sin(angle),
                2 * turn_z + slope_z - TRANSITION * (1 - math.cos(angle)))
    return LOW + 2 * turn_x + slope_x + distance - ARC, 2 * turn_z + slope_z


END_X, END_Z = rise(HIGH)
TOP_COMB = END_X - 1.10
BOTTOM_COMB = 1.04


def station(s):
    s %= LOOP
    if s < HIGH:
        return (*rise(s), 0)
    if s < HALF:
        a = (s - HIGH) / RADIUS
        return END_X + RADIUS * math.sin(a), END_Z - RADIUS * (1 - math.cos(a)), a
    if s < HALF + HIGH:
        x, z = rise(HALF + HIGH - s)
        return x, z - 2 * RADIUS, math.pi
    a = (s - HALF - HIGH) / RADIUS
    return -RADIUS * math.sin(a), -RADIUS * (1 + math.cos(a)), math.pi + a


def point(s, offset=0, y=0):
    x, z, angle = station(s)
    return Vector((x + offset * math.cos(angle), y, z - offset * math.sin(angle)))


def material(name, color, metallic=0, roughness=.42):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*color, 1)
    result.use_nodes = True
    shader = result.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return result


def prism(name, section, y_span, mat, parent=None):
    count = len(section)
    verts = [(x, y, z) for y in y_span for x, z in section]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    faces.extend((j, (j + 1) % count, (j + 1) % count + count, j + count)
                 for j in range(count))
    return mesh(name, verts, faces, mat, parent)


def boxes(name, specs, mat, parent=None):
    verts, faces = [], []
    for (x, y, z), (dx, dy, dz) in specs:
        index = len(verts)
        verts.extend((x + u * dx / 2, y + v * dy / 2, z + w * dz / 2)
                     for u, v, w in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                     (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)))
        faces.extend(tuple(index + j for j in face) for face in
                     ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
    return mesh(name, verts, faces, mat, parent)


def track(name, offset, y, mat):
    span = 380
    section = ((-.036, .128), (.036, .128), (.036, .194), (-.036, .194))
    verts = []
    for i in range(span):
        s = LOOP * i / span
        x, z, a = station(s)
        for dy, drop in section:
            verts.append((x + offset * math.cos(a) - drop * math.sin(a),
                          y + dy, z - offset * math.sin(a) - drop * math.cos(a)))
    faces = [(4*i+j, 4*i+(j+1)%4, 4*((i+1)%span)+(j+1)%4, 4*((i+1)%span)+j)
             for i in range(span) for j in range(4)]
    return mesh(name, verts, faces, mat)


def axle_part(name, radius, length, x, y, mat, parent):
    obj = cylinder(name, radius, length, 0, mat, parent, sides=28, edge=0)
    obj.rotation_euler.x = math.pi / 2
    obj.location = x, y, 0
    return obj


def make_step(name, tread, ribs, frame, roller, chain, pin):
    root = group(name)
    back, nose = -.51, PITCH - .53
    prism("Cast step", ((back,TREAD-.046),(nose,TREAD-.046),(nose,.129),
          (0,-.078),(-.39,-.09),(-.44,-.025)), (-.493,.493), tread, root)
    spacing = .047
    boxes("Longitudinal treads", [(((back+nose)/2, i*spacing, TREAD-.016),
                                  (nose-back, .023, .032)) for i in range(-10,11)], ribs, root)
    boxes("Cleated riser", [((-.478, i*spacing, .138), (.041,.020,.153))
                            for i in range(-10,11)], tread, root)
    for side in (-1, 1):
        prism("Web", ((-.50,.16),(.11,.16),(.075,-.066),(-.03,-.09),
                       (-.43,-.092),(-.525,.026)), (side*.522, side*.493), frame, root)
    for suffix, x, y, color in (("chain",0,TRACK_Y[0],chain),
                                 ("guide",TRAILING,TRACK_Y[1],roller)):
        axle_part("Step axle " + suffix, .035, 2*y+.145, x, 0, frame, root)
        for sign in (-1,1):
            hub = group(f"{name} {suffix} {sign}", (x, sign*y, 0), root)
            axle_part("Roller", .128, .069, 0, 0, color, hub)
            axle_part("Hub cap", .065, .081, 0, 0, pin, hub)
            boxes("Wheel phase", [((.071,sign*.039,0),(.030,.007,.014))], frame, hub)
    return root


def clone_step(template, name):
    root = group(name)
    def clone_children(source, parent):
        for obj in source.children:
            copy = obj.copy()
            copy.name = obj.name.replace(template.name, name)
            bpy.context.collection.objects.link(copy)
            copy.parent = parent
            clone_children(obj, copy)
    clone_children(template, root)
    return root


def smooth(x):
    x = max(0, min(1, x))
    return x*x*(3-2*x)


# Step Band camera and motion settings. Distances are points along the chain loop.
SHOTS = (
    ("exit", HIGH-3.10, HIGH-.73),
    ("cutaway", LOW+.90, LOW+2.65),
    ("slope", LOW+2.65, LOW+ARC+SLOPE-1.23),
    ("flatten", LOW+ARC+SLOPE-1.23, HIGH-1.86),
    ("comb", HIGH-1.86, HIGH-.35),
    ("return", HIGH-.35, HALF+4.92),
    ("entry", .30, LOW+2.25),
)


def build(shot, count):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    scene.render.fps = 30
    scene.view_settings.view_transform = "AgX"
    studio_world(scene, (.10,.14,.20), .65)
    area(scene, "Overhead skylight", (3,-1,9), (5,0,1), 3000, (9,6), (.83,.92,1))
    area(scene, "Warm edge", (7,5,6), (6,0,2), 2200, (7,4), (1,.75,.47))
    area(scene, "Cutaway fill", (5,-6,3), (5,0,1), 1900, (9,5), (.65,.87,1))
    cream = material("Porcelain", (.32,.409,.46), .14, .36)
    seams = material("Tile joints", (.045,.068,.086), .1, .6)
    steel = material("Stainless step", (.30,.35,.39), .68, .32)
    gray = material("Raised treads", (.44,.51,.56), .55, .31)
    dark = material("Castings", (.15,.20,.25), .57, .41)
    black = material("Handrail rubber", (.023,.033,.043), .1, .31)
    light_metal = material("Warm brushed steel", (.62,.58,.43), .66, .35)
    gold = material("Selected step", (.80,.405,.065), .46, .30)
    gold_edge = material("Selected tread", (.98,.623,.19), .35, .28)
    teal = material("Chain wheel and rail", (.046,.57,.65), .37, .32)
    coral = material("Trailing roller and rail", (.71,.22,.125), .29, .35)
    chain_mat = material("Link plates", (.18,.33,.39), .56, .34)
    guards = material("Blue guards", (.077,.256,.32), .4, .27)
    comb_mat = material("Landing comb", (.89,.63,.18), .45, .28)

    cutaway = shot not in (0,6)
    selected = make_step("Selected", gold, gold_edge, dark, coral, teal, gray)
    base = make_step("Step 01", steel, gray, dark, coral if cutaway else dark,
                     teal if cutaway else dark, gray)
    steps = [selected, base] + [clone_step(base, f"Step {i:02d}") for i in range(2, STEP_COUNT)]
    hubs = [[hub for hub in step.children if hub.type == "EMPTY"] for step in steps]

    for side in (-1,1):
        track("Step chain rail", 0, side*TRACK_Y[0], teal if cutaway else dark)
        track("Trailing roller rail", TRAILING, side*TRACK_Y[1], coral if cutaway else dark)
    link_mesh = block("Link plate mesh", (0,0,0), (1,.045,.081), chain_mat, edge=0)
    links = [link_mesh]
    for i in range(4 * STEP_COUNT - 1):
        link = link_mesh.copy()
        bpy.context.collection.objects.link(link)
        links.append(link)

    for x, z in ((0,-RADIUS),(END_X,END_Z-RADIUS)):
        for side in (-1,1):
            # The disk shows the envelope of the omitted drive or idler teeth.
            obj = axle_part("Terminal wheel", .71, .05, 0, side*.526, dark, None)
            obj.location.x, obj.location.z = x, z
            obj = axle_part("Terminal hub", .26, .17, 0, side*.528, light_metal, None)
            obj.location.x, obj.location.z = x, z

    for upper, x, z in ((False,BOTTOM_COMB,0),(True,TOP_COMB,END_Z)):
        sign = 1 if upper else -1
        panel_start = x + sign*.105
        # Long teeth project into the gaps of the deck's longitudinal cleats.
        boxes("Comb teeth", [((x-sign*.073,(i+.5)*.047,z+TREAD-.021),
                              (.162,.014,.030)) for i in range(-10,10)], comb_mat)
        block("Fixed comb root", (x+sign*.04,0,z+TREAD+.035),
              (.106,1.02,.06), comb_mat, edge=.009)
        block("Ribbed landing", (panel_start+sign*.165,0,z+TREAD+.039),
              (.34,1.08,.064), gray, edge=.013)
        if cutaway and upper:
            block("Sectioned landing edge", (x+.78,.96,z+TREAD-.065),
                  (2, .78, .23), cream, edge=.018)
            if shot == 4:
                block("Visible half of floor", (x+.8,.26,z+TREAD+.051),
                      (1.08,.52,.084), cream, edge=.012)
        else:
            start = x+sign*.45
            for ix in range(8):
                boxes("Stone floor", [((start+sign*(.24+ix*.49), k*.49,
                       z+TREAD-.079),(.481,.481,.14)) for k in range(-4,5)], cream)
            block("Joints below tile", (start+sign*1.96,0,z+TREAD-.145),
                  (3.93,4.42,.09), seams, edge=0)

    if cutaway:
        for y in (-.87,.87):
            a = (0,y,-1.80)
            b = (END_X,y,END_Z-1.80)
            pipe("Truss lower chord", [a,(1.6,y,-1.80),
                 (END_X-1.7,y,END_Z-1.80),b], .043, dark)
            for i in range(10):
                x,z = rise(.4+i*(HIGH-.8)/9)
                x2,z2 = rise(.95+i*(HIGH-.8)/9)
                pipe("Diagonal truss member", [(x,y,z-1.78),(x2,y,z2-1.15)],
                     .029, dark)
    if not cutaway:
        for side in (-1,1):
            y = side * .76
            sample = 85
            path = [(*rise(.81+i*(HIGH-1.62)/sample),) for i in range(sample+1)]
            for height, rail_radius, color in ((.31,.10,dark),(1.10,.046,black)):
                pipe("Balustrade rail", [(x,y,z+height) for x,z in path],
                     rail_radius, color)
            if side > 0:
                for i in range(len(path)-1):
                    x,z = path[i]
                    nx,nz = path[i+1]
                    prism("Far balustrade panel", ((x,z+.335),(nx,nz+.335),
                          (nx,nz+1.087),(x,z+1.087)), (y-.012,y+.012), guards)
            for terminal in (0, -1):
                x,z = path[terminal]
                offset = -.29 if terminal == 0 else .29
                pipe("Handrail newel", [(x,y,z+1.10),(x+offset*.8,y,z+1.06),
                     (x+offset*1.33,y,z+.93),(x+offset*1.38,y,z+.71),
                     (x+offset*.94,y,z+.57),(x,y,z+.48)], .046, black)
        for i in range(len(path)-1):
            x,z = path[i]
            nx,nz = path[i+1]
            prism("Skirt panels", ((x,z-.45),(nx,nz-.45),(nx,nz+.13),(x,z+.13)),
                  (-.80,-.72), dark)
        block("Studio", (5,0,-2.13), (28,16,.2), seams, edge=0)

    lens = bpy.data.cameras.new("Escalator camera")
    camera = bpy.data.objects.new("Escalator camera", lens)
    scene.collection.objects.link(camera)
    scene.camera = camera
    lens.type = "ORTHO"

    name, start, end = SHOTS[shot]

    def pose(t):
        u = min(1, t*30/max(1,count-1))
        if name == "return":
            # Walk through the turn first, then let the line of inverted steps travel left.
            phase = start + (end-start) * u
        elif name in ("flatten", "comb"):
            phase = start + (end-start) * (.65*u+.35*smooth(u))
        else:
            phase = start + (end-start) * u
        for i, (step, wheels) in enumerate(zip(steps, hubs, strict=True)):
            s = phase + i * PITCH
            x, z, a = station(s)
            step.location = (x,0,z)
            step.rotation_euler.y = a
            for hub in wheels:
                hub.rotation_euler.y = s / .128 - a
        for i, link in enumerate(links):
            row = i // (2 * STEP_COUNT)
            q = (i % (2 * STEP_COUNT)) * PITCH / 2 + phase
            y = TRACK_Y[0] * (-1 if row == 0 else 1)
            p = point(q, y=y)
            n = point(q+PITCH/2, y=y)
            direction = n-p
            link.location = (p+n)/2
            link.rotation_euler.y = -math.atan2(direction.z, direction.x)
            link.scale.x = direction.length*.98

        x,z,a = station(phase)
        if name == "exit":
            target, shift, zoom = ((END_X-1.97,.05,END_Z+.20),
                   (-2.55+1.1*u,-7.7,4.3-.7*u),5.07-.60*u)
        elif name == "cutaway":
            target, shift, zoom = ((x-.12,-.14,z+.06),(-1.25+u,-7,2.13-1.05*u),3.95-.52*u)
        elif name == "slope":
            target, shift, zoom = ((x-.12,-.23,z+.015),(-.10,-8,.38+.75*u),3.32+.32*u)
        elif name == "flatten":
            target, shift, zoom = ((END_X-2.11,-.02,END_Z-.05),(-.25,-8,1.07-.5*u),4.28)
        elif name == "comb":
            target, shift, zoom = ((TOP_COMB-.11,0,END_Z+.24),(-1.14-.55*u,-6,4.1+.75*u),2.45-.25*u)
        elif name == "return":
            follow = smooth((u-.33)/.62)
            target, shift, zoom = ((END_X-.45+follow*(x-END_X+.45),0,END_Z-.59+follow*(z-END_Z+.40)),
                   (1.45-.95*follow,-8,1.17),3.92+2.85*follow)
        else:
            target, shift, zoom = ((1.88+.66*u,.02,.52+.51*u),(-2.48+1.30*u,-7,4.03),4.61+.21*u)
        target = Vector(target)
        camera.location = target + Vector(shift)
        camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
        lens.ortho_scale = zoom
        bpy.context.view_layer.update()

    def measure(graph):
        selected = scene.objects["Selected"].evaluated_get(graph).matrix_world
        return {"step_x": selected.translation.x, "step_z": selected.translation.z,
                "step_up": selected[2][2]}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot, count)
    pose(0)
    if "check_mechanics" in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 45 if args.preview else 100
    if args.preview:
        scene.eevee.taa_render_samples = 8
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(0, count, 5 if args.preview else 1):
        frame = folder / f"{i:05}.jpg"
        if frame.exists():
            continue
        pose(i / 30)
        scene.render.filepath = str(frame)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
