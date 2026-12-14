"""Original teaching model of a bent cardan joint and a fixed six-ball CV joint.

Geometry is explanatory, not a production drawing. Axles intersect at the
joint center. Ball centers travel in the plane bisecting the shaft axes.
"""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector, Quaternion

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from cinematic import area, finish, studio_world

geo = runpy.run_path(str(ROOT / "productions/quarter-turn-faucet/scene.py"))
block, group, ring, cylinder, pipe = (geo[n] for n in ("block", "group", "ring", "cylinder", "pipe"))
surface = geo["surface"]
ANGLE = math.radians(30)
OMEGA = 2 * math.pi / 3
BALL_ORBIT = .75
BALL_RADIUS = .19


def sphere(name, radius, material, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius)
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def axis_part(name, parent, length, radius, mat, offset):
    part = cylinder(name, radius, length, offset, mat, parent, sides=48, edge=.025)
    part.rotation_euler.y = math.pi / 2
    part.location = (offset, 0, 0)
    # The primitive's local z was offset in the mesh; make it centered.
    part.location.x = 0
    return part


def rod(name, start, end, radius, mat, parent):
    start, end = Vector(start), Vector(end)
    delta = end - start
    obj = cylinder(name, radius, delta.length, 0, mat, parent, sides=24, edge=.012)
    obj.location = (start + end) / 2
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(delta)
    return obj


def axis_root(name, center, parent=None):
    return group(name, center, parent)


def spherical_cup(parent, material):
    """Sectioned concentric race envelope, with grooves omitted."""
    vertices = []
    steps, rows = 64, 24
    for radius in (.94, 1.08):
        for j in range(rows + 1):
            x = -.57 + 1.14*j/rows
            r = math.sqrt(radius*radius - x*x)
            for i in range(steps + 1):
                a = math.radians(55 + 250*i/steps)
                vertices.append((x, r*math.cos(a), r*math.sin(a)))
    stride = (steps+1)*(rows+1)
    faces = []
    for layer in range(2):
        for j in range(rows):
            for i in range(steps):
                k = layer*stride + j*(steps+1)+i
                face = (k,k+1,k+steps+2,k+steps+1)
                faces.append(face if layer else tuple(reversed(face)))
    for j in (0, rows):
        for i in range(steps):
            k = j*(steps+1)+i
            faces.append((k,k+1,k+1+stride,k+stride))
    for i in (0, steps):
        for j in range(rows):
            k = j*(steps+1)+i
            faces.append((k,k+steps+1,k+steps+1+stride,k+stride))
    return surface("Sectioned outer cup", vertices, faces, material, parent, smooth=True)


def wheel(parent, tire, metal, paint):
    steering = group("Steering knuckle", (2.65, 0, 0), parent)
    rolling = group("Wheel rotation", (0, 0, 0), steering)
    axis_part("Tire sidewall", rolling, .62, 1.18, tire, 0)
    axis_part("Wheel rim", rolling, .65, .72, metal, 0)
    axis_part("Hub", rolling, .72, .23, metal, 0)
    for i in range(5):
        a = 2 * math.pi * i / 5
        rod("Alloy wheel spoke", (.34, .18*math.cos(a), .18*math.sin(a)),
            (.34, .63*math.cos(a), .63*math.sin(a)), .085, metal, rolling)
    block("Wheel motion mark", (.34, 0, .85), (.05, .14, .24), paint, rolling)
    return steering, rolling


def make_cv(center, mats, with_wheel=False, boot=False):
    steel, dark, cyan, orange, gold, rubber, tire, paint = mats
    assembly = group("CV assembly", center)
    input_tilt = group("Input axis", (0, 0, 0), assembly)
    input_spin = group("Input rotation", (0, 0, 0), input_tilt)
    axis_part("Input halfshaft", input_spin, 2.9, .16, cyan, -1.8)
    sphere("Inner race spherical envelope", .56, steel, input_spin)
    output_tilt = group("Output axis", (0, 0, 0), assembly)
    output_spin = group("Output rotation", (0, 0, 0), output_tilt)
    axis_part("Output stub", output_spin, 2.2, .18, orange, 1.47)
    # Sectioned outer cup exposes the ball plane. This is a simplified race.
    spherical_cup(output_spin, steel)
    bisector = group("Ball bisector plane", (0, 0, 0), assembly)
    orbit = group("Ball orbit", (0, 0, 0), bisector)
    balls = []
    for i in range(6):
        a = math.tau*i/6
        ball = sphere("Ball %d" % (i+1), BALL_RADIUS, gold if i == 0 else steel, orbit)
        ball.location = (0, BALL_ORBIT*math.cos(a), BALL_ORBIT*math.sin(a))
        balls.append(ball)
    # Open windows in a real cage retain balls. A single narrow annular outline
    # is used here so the teaching model does not invent cage contact geometry.
    cage = ring("Cage outline", ((.72,-.065),(.78,-.065),(.78,.065),(.72,.065)),
                dark, orbit, sides=72)
    cage.rotation_euler.y = math.pi / 2
    # A continuous ring would pass through the balls. Retain it as an editable
    # construction guide but do not present it as the real windowed cage.
    cage.hide_render = True
    if boot:
        bellows = group("Protective rubber boot", (-.78, 0, 0), input_tilt)
        for i in range(6):
            r = .38 + i*.105
            b = ring("Boot fold", ((r-.045,-.065),(r,.0),(r-.045,.065)), rubber, bellows, sides=48)
            b.rotation_euler.y = math.pi / 2
            b.location.x = i*.18
    steering = rolling = None
    if with_wheel:
        steering, rolling = wheel(assembly, tire, steel, paint)
    return assembly, input_tilt, input_spin, output_tilt, output_spin, bisector, orbit, balls, steering, rolling


def make_cross(center, mats):
    steel, dark, cyan, orange, gold, rubber, tire, paint = mats
    assembly = group("Cardan assembly", center)
    inp_tilt = group("Cardan input axis", (0,0,0), assembly)
    inp = group("Cardan input spin", (0,0,0), inp_tilt)
    out_tilt = group("Cardan output axis", (0,0,0), assembly)
    out = group("Cardan output spin", (0,0,0), out_tilt)
    axis_part("Cardan input shaft", inp, 2.2, .14, cyan, -1.35)
    axis_part("Cardan output shaft", out, 2.2, .14, orange, 1.35)
    for s in (-1,1):
        rod("Input fork", (-.48,s*.46,0), (-.05,s*.46,0), .09, cyan, inp)
        rod("Output fork", (.48,0,s*.46), (.05,0,s*.46), .09, orange, out)
    cross = group("Cross trunnions", (0,0,0), assembly)
    rod("Trunnion A", (0,-.55,0), (0,.55,0), .095, steel, cross)
    rod("Trunnion B", (0,0,-.55), (0,0,.55), .095, steel, cross)
    # Thin contrasting marks make the instantaneous phase visible.
    rod("Input phase mark", (-2.25,0,0), (-2.25,0,.48), .045, gold, inp)
    rod("Output phase mark", (2.25,0,0), (2.25,0,.48), .045, gold, out)
    return assembly, inp_tilt, inp, out_tilt, out, cross


def build(shot=0, count=240):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = "JPEG"
    scene.render.fps = 30
    studio_world(scene, (.10,.13,.17), .65)
    area(scene, "Large key", (-4,-5,8), (0,0,0), 1450, (7,5), (.79,.88,1))
    area(scene, "Warm rim", (5,4,6), (0,0,0), 1800, (6,4), (1,.72,.45))
    area(scene, "Soft front", (0,-7,3), (0,0,0), 800, (7,5), (.76,.90,1))
    steel = finish("Machined steel", "steel", color=(.52,.58,.63), roughness=.26)
    dark = finish("Recessed track", "steel", color=(.10,.14,.17), roughness=.42)
    cyan = finish("Input shaft cyan", "coated_metal", color=(.035,.43,.53), roughness=.28)
    orange = finish("Output shaft amber", "coated_metal", color=(.85,.30,.055), roughness=.3)
    gold = finish("Selected ball", "steel", color=(1,.66,.12), roughness=.22)
    rubber = finish("Boot rubber", "hard_rubber", color=(.025,.03,.035))
    tire = finish("Tire rubber", "hard_rubber", color=(.024,.028,.032))
    paint = finish("Wheel phase marker", "coated_metal", color=(.90,.83,.45), roughness=.35)
    mats = steel, dark, cyan, orange, gold, rubber, tire, paint
    floor = finish("Stage floor", "coated_metal", color=(.075,.09,.11), roughness=.65)
    block("Floor", (0,0,-1.57), (35,35,.18), floor, edge=.02)
    cv = cross = None
    if shot in (0,2,3,4,6,7):
        cv = make_cv((0,0,0), mats, with_wheel=shot in (0,7), boot=shot in (0,2,6,7))
    if shot == 1:
        cross = make_cross((0,0,0), mats)
    if shot == 5:
        cross = make_cross((0,-2.0,0), mats)
        cv = make_cv((0,2.0,0), mats)
    if shot in (2, 3, 4, 5):
        # Inspection view removes the sectioned cup and its decorative edges
        # so the six moving ball centers are legible from the camera.
        scene.objects["Sectioned outer cup"].hide_render = True
        for obj in scene.objects:
            if obj.name.startswith("Outer track edge"):
                obj.hide_render = True
    if shot == 3:
        # A section marker follows the highlighted ball on the ideal outer
        # spherical envelope. It is not a rendering of a machined groove.
        section = ring("Outer race sectional guide",
                       ((.935,-.045),(.985,-.045),(.985,.045),(.935,.045)),
                       orange, cv[6], start=math.radians(48),
                       end=math.radians(132), sides=28)
        section.rotation_euler.y = math.pi/2
    if shot == 4:
        scene.objects["Inner race spherical envelope"].hide_render = True
    dial_hands = []
    if shot == 5:
        # The dials are fixed in screen space. Their hands follow the shaft
        # angles, making two output phases comparable at a glance.
        for y, mat, name in ((2, orange, "CV"), (-2, gold, "Cardan")):
            dial = group(name + " output dial", (4.45,y,.45))
            points = [(.59*math.cos(math.tau*i/64),
                       .59*math.sin(math.tau*i/64),0) for i in range(65)]
            pipe(name + " dial rim", points, .025, steel, dial)
            for i in range(12):
                a = math.tau*i/12
                rod("Dial tick", (.49*math.cos(a),.49*math.sin(a),0),
                    (.57*math.cos(a),.57*math.sin(a),0), .015, steel, dial)
            hand = group(name + " output hand", (0,0,.03), dial)
            rod(name + " phase pointer", (0,0,0), (.48,0,0), .035, mat, hand)
            dial_hands.append(hand)
    if shot in (0, 7):
        stripe = finish("Road marking", "coated_metal", color=(.6,.57,.43), roughness=.7)
        for y in (-4, -2, 0, 2, 4):
            block("Road marking", (3.5,y,-1.46), (.12,.9,.02), stripe, edge=.01)
    guides = None
    if shot == 4:
        white = finish("Bisector white", "coated_metal", color=(.95,.95,.91), roughness=.3)
        guides = group("Angle bisector guide")
        rod("White bisector", (-2.25,0,.20), (2.25,0,.20), .026, white, guides)
        for x, mat, name in ((-1.6, cyan, "Input axis guide"),
                              (1.6, orange, "Output axis guide")):
            g = group(name)
            rod(name, (0,0,.16), (x,0,.16), .018, mat, g)
            if x > 0:
                output_guide = g
    camdata = bpy.data.cameras.new("Episode camera")
    cam = bpy.data.objects.new("Episode camera", camdata)
    scene.collection.objects.link(cam)
    scene.camera = cam
    camdata.type = "ORTHO"
    views = {
        0: ((8,-4,6),(.3,0,0), 8.1),
        1: ((4,-9,6),(0,0,0), 7.2),
        2: ((3,-7,4),(-.2,0,0), 5.9),
        3: ((8,-1,2.2),(0,0,0), 3.6),
        4: ((0,0,9),(0,0,0), 5.5),
        5: ((0,-1,15),(.3,.4,0), 15.0),
        6: ((3,-7,4),(-.2,0,0), 5.6),
        7: ((8,-4,6),(.3,0,0), 8.1),
    }
    position, target, camdata.ortho_scale = views[shot]
    cam.location = position
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z", "Y").to_euler()
    duration = max(1,count-1)/30

    def pose(t):
        phase = OMEGA*t
        angle = ANGLE
        if shot in (0,7):
            u = min(1,max(0,(t-1)/2))
            angle = ANGLE*u*u*(3-2*u)
        if shot == 4:
            u = min(1,max(0,(t-4)/3))
            angle = ANGLE*(.55+.45*u)
        if cv:
            assembly, input_tilt, input_spin, output_tilt, output_spin, bisector, orbit, balls, steering, rolling = cv
            input_tilt.rotation_euler.z = 0
            output_tilt.rotation_euler.z = angle
            input_spin.rotation_euler.x = phase
            output_spin.rotation_euler.x = phase
            bisector.rotation_euler.z = angle/2
            # For radial track planes on intersecting shaft axes, their
            # intersection with the bisector plane is not uniform in its
            # own polar angle, even though the two shafts turn uniformly.
            orbit.rotation_euler.x = math.atan2(
                math.cos(angle/2)*math.sin(phase), math.cos(phase))
            if steering:
                steering.rotation_euler.z = angle
                steering.location = (2.65*math.cos(angle), 2.65*math.sin(angle), 0)
                rolling.rotation_euler.x = phase
            boot = scene.objects.get("Protective rubber boot")
            if boot and shot == 2:
                u = min(1,max(0,(t-2.5)/2))
                boot.location.x = -.78 - .95*u*u*(3-2*u)
            if guides:
                guides.rotation_euler.z = angle/2
                output_guide.rotation_euler.z = angle
        if cross:
            assembly, inp_tilt, inp, out_tilt, out, trunnions = cross
            out_tilt.rotation_euler.z = angle
            inp.rotation_euler.x = phase
            # u is input fork trunnion direction. v is orthogonal to both
            # u and the output axis. The output fork must follow v.
            u = Vector((0,math.cos(phase),math.sin(phase)))
            out_axis = Vector((math.cos(angle),math.sin(angle),0))
            v = out_axis.cross(u).normalized()
            out_y = Vector((-math.sin(angle),math.cos(angle),0))
            output_phase = math.atan2(-v.dot(out_y), v.z)
            out.rotation_euler.x = output_phase
            trunnions.rotation_mode = 'QUATERNION'
            trunnions.rotation_quaternion = u.to_track_quat('Y','Z')
            # Set full cross frame from orthonormal u,v.
            from mathutils import Matrix
            x = u.cross(v).normalized()
            trunnions.rotation_quaternion = Matrix(((x.x,u.x,v.x),(x.y,u.y,v.y),(x.z,u.z,v.z))).to_quaternion()
            if dial_hands:
                dial_hands[0].rotation_euler.z = phase
                dial_hands[1].rotation_euler.z = output_phase
        bpy.context.view_layer.update()

    def measure(graph):
        result = {}
        if cv:
            result['input_angle'] = cv[2].rotation_euler.x
            result['output_angle'] = cv[4].rotation_euler.x
            result['steer_angle'] = cv[3].rotation_euler.z
            result['bisector_angle'] = cv[5].rotation_euler.z
        if cross:
            result['cross_input'] = cross[2].rotation_euler.x
            result['cross_output'] = cross[4].rotation_euler.x
        return result

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot,count)
    pose(0)
    if 'check_mechanics' in globals() and check_mechanics(scene,pose,count,measure,model=lambda _:None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    if args.preview:
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.show_shadows = False
        scene.display.shading.show_cavity = True
        scene.display.shading.background_type = "WORLD"
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(0,count,5 if args.preview else 1):
        frame = folder / f"{i:05}.jpg"
        if frame.exists():
            continue
        pose(i/30)
        scene.render.filepath = str(frame)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
