"""Original EEVEE scenes for LCD polarization and reflected glare."""
import argparse
import json
from math import cos, pi, sin
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from cinematic import area, render_settings, studio_world, surface

SHOTS = ("bench", "field", "layers", "projection", "water", "return")
BLUE = (.06, .59, 1)
GOLD = (1, .53, .11)


def smooth(value):
    t = min(1, max(value, 0))
    return t*t*(3-2*t)


def glow(name, color, power=1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Emission Color"].default_value = (*color, 1)
    node.inputs["Emission Strength"].default_value = power
    return mat


def power(mat, value):
    mat.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = value


def box(name, location, size, material, bevel=.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name, obj.dimensions = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        fillet = obj.modifiers.new("Rounded edges", "BEVEL")
        fillet.width, fillet.segments = bevel, 3
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def curve(name, count, thickness, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", thickness, 3
    data.splines.new("POLY").points.add(count-1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    return obj


def points(obj, positions):
    for p, v in zip(obj.data.splines[0].points, positions, strict=True):
        p.co = (*v, 1)


def stroke(name, positions, thickness, material):
    obj = curve(name, len(positions), thickness, material)
    points(obj, positions)
    return obj


def label(name, value, location, size, material, align="LEFT"):
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.size, data.align_x = value, size, align
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler.x = pi/2
    data.materials.append(material)
    return obj


def arrow(name, material, thickness=.034):
    return curve(name, 2, thickness, material), curve(name+" tip", 3, thickness, material)


def aim(arrow_parts, base, tip, normal=(0,1,0)):
    start, end = Vector(base), Vector(tip)
    arm = end-start
    direction = arm.normalized() if arm.length else Vector((0,0,1))
    width = direction.cross(Vector(normal)).normalized()
    head = min(.21, arm.length*.3)
    points(arrow_parts[0], (start, end))
    points(arrow_parts[1], (end-direction*head+width*head*.53, end, end-direction*head-width*head*.53))


def rim(name, center, radius, mat, thickness):
    x, y, z = center
    return stroke(name, [(x+radius*cos(i*pi/40), y, z+radius*sin(i*pi/40))
                         for i in range(81)], thickness, mat)


def angle_for(seconds, span, returning):
    t = seconds / span
    if returning:
        return pi/2*(1-smooth((t-.34)/.36))
    return pi/2*(smooth((t-.14)/.30)-smooth((t-.57)/.29))


def bench(mat, span, returning):
    box("Workbench", (0,.6,-2.47), (14,8,.24), mat["navy"])
    box("Instrument housing", (1.25,.28,0), (3.77,.61,2.61), mat["navy"], .17)
    box("Brushed fascia", (1.25,-.055,0), (3.58,.07,2.44), mat["metal"], .11)
    box("Display recess", (1.25,-.109,.09), (2.92,.065,1.55), mat["dark"], .08)
    face = glow("LCD transmission", (.067,.31,.265), .24)
    digits = glow("LCD characters", (.61,.98,.64), 1.8)
    box("LCD light area", (1.25,-.159,.09), (2.53,.026,1.21), face, .035)
    label("Readout", "23.6", (1.03,-.187,-.16), .61, digits, "CENTER")
    label("Degrees", "°C", (1.87,-.186,-.13), .29, digits)
    label("Display type", "LCD", (1.25,-.107,1.00), .22, mat["cream"], "CENTER")
    label("Instrument name", "DIGITAL THERMOMETER", (1.25,-.106,-1.02), .119, mat["cream"], "CENTER")
    for x in (-.35,2.85):
        box("Fascia screw", (x,-.102,.96), (.087,.039,.087), mat["cream"], .029)
    pivot = bpy.data.objects.new("Eyewear rotation about readout", None)
    bpy.context.collection.objects.link(pivot)
    pivot.location = (1.25,-.31,.09)
    for x in (0,-3.48):
        frame = rim("Polarizing lens frame", (x,0,0), 1.56, mat["frame"], .074)
        trim = rim("Lens bevel", (x,-.028,0), 1.50, mat["metal"], .020)
        for obj in (frame, trim):
            obj.parent = pivot
    connector = stroke("Bridge", [(-1.56,0,.23),(-1.66,.02,.36),(-1.82,.02,.36),(-1.94,0,.23)],
                       .075, mat["frame"])
    connector.parent = pivot
    for side, x in [(-1,-5.04),(1,1.56)]:
        temple = stroke("Temple arm", [(x,0,.17),(x+side*.28,.16,.18),(x+side*.43,1.20,.13)],
                        .073, mat["frame"])
        temple.parent = pivot
    notch = stroke("Lens frame witness mark", [(-.06,-.077,1.58),(.10,-.077,1.58)], .029, mat["gold"])
    notch.parent = pivot

    def pose(seconds):
        angle = angle_for(seconds, span, returning)
        pivot.rotation_euler.y = angle
        transmission = cos(angle)**2
        # Absorptive attenuation is illustrated directly on the covered screen.
        power(face, .006+.44*transmission)
        power(digits, .008+2.40*transmission)
        for matl, color in ((face, (.067,.31,.265)), (digits, (.61,.98,.64))):
            shader = matl.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*(c*(.012+.988*transmission) for c in color), 1)
    return pose


def field(mat, span):
    base = (-3.18,0,.35)
    aim(arrow("Propagation",mat["cream"],.022),base,(3.62,0,.35))
    label("Propagation label", "LIGHT TRAVEL", (1.70,0,.06), .208, mat["cream"])
    axis = arrow("Local field",mat["blue"],.047)
    wave = curve("Field trace",91,.024,mat["blue_dim"])
    for x in (-2.75, -1.65, -.55, .55, 1.65, 2.75):
        stroke("Sampling plane tick", [(x,0,.19),(x,0,.51)], .013, mat["metal"])
    stroke("Electric field vertical guide", [(-.55,0,-1.35),(-.55,0,2.08)], .014, mat["rail"])
    label("Field label", "E", (-.94,-.02,1.66), .32, mat["blue"])

    def pose(seconds):
        phase = 2*pi*smooth((seconds/span-.24)/.54)*1.7
        def height(x):
            return 1.20*sin(2*pi*(x+.60)/3.9-phase)
        points(wave, [(x,.05,.35+height(x)) for x in (-3.1+6.5*i/90 for i in range(91))])
        aim(axis,(-.55,-.09,.35),(-.55,-.09,.35+height(-.55)))
    return pose


def layers(mat, span):
    plates = []
    for name, material in [("Backlight", "cream"), ("Rear polarizer", "metal"),
                           ("Liquid-crystal panel", "navy"), ("Front polarizer", "frame")]:
        plate = box(name, (.04,0,.19), (.15,2.36,2.68), mat[material])
        plates.append(plate)
    axis = arrow("LCD output axis",mat["blue"],.056)
    sunglass = bpy.data.objects.new("Sunglasses optical axis", None)
    bpy.context.collection.objects.link(sunglass)
    rim("Single sunglass lens", (0,0,0), 1.25, mat["frame"], .068).parent = sunglass
    pass_axis = arrow("Sunglass pass direction", mat["gold"], .047)
    for part in pass_axis:
        part.parent = sunglass
    aim(pass_axis,(0,0,-.87),(0,0,.90))
    aim(arrow("Output path",mat["cream"],.019),(-3.35,0,.17),(3.42,0,.17))
    label("Origin", "LCD", (-3.0,0,-1.85), .25, mat["cream"])

    def pose(seconds):
        opening = smooth((seconds/span-.08)/.35)
        for index, plate in enumerate(plates):
            plate.location.x = -1.24 + index*(.21 + .27*opening)
        x = plates[-1].location.x+.89
        aim(axis,(x,-.03,-.69),(x,-.03,1.06))
        sunglass.location = (2.69,-.1,.20)
        sunglass.rotation_euler.y = .26-.26*smooth((seconds/span-.62)/.26)
    return pose


def projection(mat, span):
    center = Vector((-1.60,0,.30))
    tip = center+Vector((0,0,1.6))
    aim(arrow("Incoming E field",mat["blue"],.085),center,tip)
    axis = curve("Polarizer axis",2,.025,mat["gold_dim"])
    guides = [curve(f"Projection guide {i}",2,.013,mat["cream"]) for i in range(14)]
    result = arrow("Transmitted E field",mat["gold"],.035)
    rim("Angle reference",center,1.91,mat["rail"],.014)
    box("Radiance display", (2.11,.1,.23),(1.86,.16,2.14),mat["navy"],.12)
    power_mat = glow("Transmitted intensity", (.97,.54,.18), 2)
    box("Optical output", (2.11,-.017,.23),(1.55,.059,1.81),power_mat,.08)
    label("Transmitted field label", "E", (-3.78,0,1.60), .33, mat["blue"])
    label("Brightness label", "LIGHT OUT", (2.11,0,-1.19), .25, mat["cream"], "CENTER")
    pencil = bpy.data.objects.new("Pencil turns towards the viewer",None)
    bpy.context.collection.objects.link(pencil)
    pencil.location = (2.11,-.08,1.65)
    shaft = box("Pencil barrel",(-.15,0,0),(1.21,.13,.13),mat["gold"],.024)
    bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=.068,radius2=0,depth=.25,
                                  location=(.58,0,0),rotation=(0,pi/2,0))
    point = bpy.context.object
    point.name = "Pencil point"
    point.data.materials.append(mat["cream"])
    for part in (shaft,point):
        part.parent = pencil

    def pose(seconds):
        t = seconds/span
        angle = pi/4*(smooth((t-.18)/.20)+smooth((t-.48)/.18))
        u = Vector((sin(angle),0,cos(angle)))
        projected = center+u*(1.6*cos(angle))
        points(axis,(center-1.87*u, center+1.87*u))
        center_front = center+Vector((0,-.07,0))
        aim(result,center_front,projected+Vector((0,-.07,0)))
        for i, line in enumerate(guides):
            v = projected-tip
            points(line,(tip+v*(i/14),tip+v*((i+.52)/14)))
            line.hide_render = v.length < .023
        for part in result:
            part.hide_render = (projected-center).length < .023
        pencil.rotation_euler.z = -pi/2*smooth((t-.77)/.17)
        for part in (shaft,point):
            part.hide_render = t < .69
        power(power_mat,.012+2.65*cos(angle)**2)
        power_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
            .04+.46*cos(angle)**2, .02+.25*cos(angle)**2, .01+.04*cos(angle)**2, 1)
    return pose


def water(mat, span):
    randomizer = random.Random(19)
    box("River bed", (0,0,-.73),(12,9,.26),mat["river"],.13)
    for index in range(37):
        x,y = randomizer.uniform(-5,5),randomizer.uniform(-2.8,2.8)
        if index == 0:
            x,y = .5,-.4
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x,y,-.58))
        obj = bpy.context.object
        scale = .79 if not index else randomizer.uniform(.17,.44)
        obj.scale = (scale,scale*randomizer.uniform(.77,1.17),scale*.35)
        obj.data.materials.append(mat["pebble"] if index%3 else mat["warm_rock"])
    streaks = []
    for i in range(82):
        u = randomizer.uniform(-4.35,4.35)
        v = randomizer.gauss(.35,.97)
        length = randomizer.uniform(.14,.61)
        streaks.append((curve(f"Glare ripple {i}", 9, randomizer.uniform(.018,.052),mat["glare"]),u,v,length))
    axis = arrow("Vertical analyzer",mat["gold"],.042)
    aim(axis,(-3.31,-1.75,.15),(-3.31,-1.75,1.48),(0,1,0))
    axis_bar = curve("Glare polarization component",2,.052,mat["cream"])

    def pose(seconds):
        t = seconds/span
        dim = smooth((t-.56)/.25)
        for ribbon, u, v, length in streaks:
            phase = .85*t
            points(ribbon, [(u + length*(i/8-.5)+.13*sin(phase+v),
                             v+.060*sin(i*pi/8+u+phase), -.14)
                            for i in range(9)])
        power(mat["glare"],.12+3.8*(1-dim))
        glare_node = mat["glare"].node_tree.nodes.get("Principled BSDF")
        glare_node.inputs["Base Color"].default_value = (
            .05+.50*(1-dim),.17+.47*(1-dim),.19+.49*(1-dim),1)
        points(axis_bar,((-3.31-.68*(1-dim),-1.75,.81),(-3.31+.68*(1-dim),-1.75,.81)))
        axis_bar.hide_render = dim > .97
        for ribbon, *_ in streaks:
            ribbon.hide_render = dim > .99
    return pose


def build(kind, span):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene["observation"] = kind
    mats = dict(navy=surface("Deep graphite",(.037,.093,.108),.42,.43),
                metal=surface("Brushed aluminum",(.32,.44,.48),.76,.30),
                frame=surface("Deep russet acetate",(.23,.077,.024),.20,.29),
                dark=surface("Black recess",(.011,.016,.014),.10,.42),
                river=surface("Water colour over the riverbed",(.035,.22,.25),.33,.38),
                pebble=surface("Slate stones",(.10,.25,.27),.14,.51),
                warm_rock=surface("Ochre river stones",(.56,.29,.117),.13,.47),
                cream=glow("Warm white",(.88,.90,.76),.66),
                blue=glow("Source field",BLUE,1.5), blue_dim=glow("Field locus",BLUE,.70),
                gold=glow("Transmission axis",GOLD,1.35), gold_dim=glow("Gold guide",GOLD,.55),
                rail=glow("Construction marks",(.18,.35,.39),.40),
                glare=glow("Variable reflected glare",(.75,.89,1),3.8))
    render_settings(scene,"BLENDER_EEVEE",1920,1080,8)
    studio_world(scene,(.065,.110,.14),.55)
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.015,.037,.056,1)
    builder = {"bench":lambda:bench(mats,span,False), "field":lambda:field(mats,span),
               "layers":lambda:layers(mats,span), "projection":lambda:projection(mats,span),
               "water":lambda:water(mats,span), "return":lambda:bench(mats,span,True)}
    move = builder[kind]()
    location, target, scale = {
        "bench":((-.13,-12,.42),(-.13,0,-.04),8.8),
        "return":((-.12,-11,.66),(-.12,0,.15),8.5),
        "field":((.1,-11,2.0),(.1,0,.48),7.8),
        "layers":((4.6,-12,4.25),(0,0,.12),7.85),
        "projection":((-.06,-12,.80),(-.06,0,.34),8.05),
        "water":((.03,-9,5.3),(.03,0,-.07),10.0),
    }[kind]
    area(scene,"Warm softbox",(-3,-4,6),(0,0,0),1050,(7,5),(1,.84,.64))
    area(scene,"Teal edge",(4,4,5),(0,0,0),1500,(5,4),(.33,.70,1))
    area(scene,"Soft fill",(1,-5,1.8),(0,0,0),230,(5,3),(.62,.87,1))
    camera = bpy.data.cameras.new("Camera")
    camera.type, camera.ortho_scale = "ORTHO",scale
    view = bpy.data.objects.new("Camera",camera)
    scene.collection.objects.link(view)
    scene.camera = view
    view.location = location
    view.rotation_euler = (Vector(target)-view.location).to_track_quat("-Z","Y").to_euler()
    return scene, move


ACTIVE_RANGES = (
    ((.14, .44), (.57, .86)),
    ((.24, .78),),
    ((.08, .88),),
    ((.18, .38), (.48, .66), (.687, .945)),
    ((0, 1),),
    ((.34, .70),),
)


def pose_frame(shot, count, frame):
    source = 0
    for start, end in ACTIVE_RANGES[shot]:
        if frame < int(start * (count - 1)):
            break
        source = min(count - 1, 1 + int(end * (count - 1)), frame)
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    kind = SHOTS[args.shot]
    span = (count-1)/30
    scene, pose = build(kind,span)
    if check := globals().get("check_mechanics"):
        if check(scene,pose,count,lambda _: {},model=lambda _: None):
            return
    scene.render.resolution_percentage = 45 if args.preview else 100
    scene.eevee.taa_render_samples = 4
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    cached = {}
    for frame in range(0,count,4 if args.preview else 1):
        out = folder/f"{frame:05d}.jpg"
        source = pose_frame(args.shot, count, frame)
        if not out.exists():
            if source in cached:
                out.hardlink_to(cached[source])
            else:
                pose(source/30)
                scene.render.filepath = str(out)
                bpy.ops.render.render(write_still=True)
        cached[source] = out


if __name__ == "__main__":
    main()
