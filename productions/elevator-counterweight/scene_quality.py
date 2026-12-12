"""Original sectional model of one 1:1 traction lift."""
import argparse
import json
import runpy
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, render_settings, studio_world, surface

RADIUS = 1.14
AXLE = 4.13
TRAVEL = 4.06
CAR_START = -2.63
WEIGHT_START = 1.68
FLOORS = (-3.51, -1.48, .55)
LANES = (-.15, -.05, .05, .15)


def ease(value):
    value = max(0, min(1, value))
    return value * value * (3 - 2 * value)


def attach(name, mesh, material, at, parent=None):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = at
    if material is not None:
        obj.data.materials.append(material)
    return obj


def box(name, at, size, material, parent=None, edge=.025):
    x, y, z = (axis / 2 for axis in size)
    vertices = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = attach(name, mesh, material, at, parent)
    if edge:
        bevel = obj.modifiers.new("Machined edge", 'BEVEL')
        bevel.width, bevel.segments = edge, 2
        obj.modifiers.new("Corner normals", 'WEIGHTED_NORMAL')
    return obj


def cylinder(name, at, radius, depth, material, parent=None, along_y=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=depth)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location = name, parent, at
    if along_y:
        obj.rotation_euler.x = pi / 2
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def cable(name, coords, thickness, material):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth, curve.bevel_resolution = thickness, 3
    spline = curve.splines.new('POLY')
    spline.points.add(len(coords) - 1)
    for point, coord in zip(spline.points, coords):
        point.co = (*coord, 1)
    return attach(name, curve, material, (0,0,0))


def glow(name, color, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Emission Color'].default_value = (*color, 1)
    shader.inputs['Emission Strength'].default_value = strength
    return material


def materials():
    concrete = surface("Mineral concrete", (.24,.26,.28), 0, .76,
                       grain=(9,9,10), grain_colors=[(.17,.19,.21),(.29,.31,.33)], bump=.009)
    blue_mark = bpy.data.materials.new("Blue rope paint")
    blue_mark.use_nodes = True
    blue_nodes = blue_mark.node_tree.nodes
    blue_nodes.remove(blue_nodes.get('Principled BSDF'))
    pigment = blue_nodes.new('ShaderNodeEmission')
    pigment.inputs['Color'].default_value = (.001,.060,.40,1)
    blue_mark.node_tree.links.new(pigment.outputs[0], blue_nodes.get('Material Output').inputs['Surface'])
    return {
        "concrete": concrete,
        "plaster": surface("Warm limestone", (.48,.41,.31), .08,.64,
                           grain=(6,6,8), grain_colors=[(.31,.26,.20),(.49,.41,.32)], bump=.011),
        "steel": surface("Brushed stainless", (.40,.45,.48), .82,.39,
                         grain=(62,48,3), bump=.0025, anisotropy=.39),
        "gunmetal": surface("Blue steel", (.061,.105,.14), .65,.40),
        "paint": surface("Deep teal enamel", (.011,.255,.266), .28,.36),
        "iron": surface("Cast counterweight iron", (.43,.135,.031), .38,.46,
                       grain=(14,14,14), bump=.005),
        "sheave": surface("Dark machined sheave", (.10,.115,.13), .71,.43),
        "groove": surface("Machined groove shoulders", (.21,.24,.27), .77,.38),
        "yellow": surface("Safety brass", (.82,.39,.064), .44,.31),
        "rope": surface("Wire rope", (.47,.52,.55), .51,.46),
        "floor": surface("Charcoal terrazzo", (.14,.17,.17), .18,.37,
                         grain=(25,25,25), grain_colors=[(.08,.105,.108),(.24,.26,.24)], bump=.008),
        "blue": blue_mark,
        "ivory": glow("Cabin LED", (.85,.95,1), 2.5),
        "amber": glow("Floor readout", (1,.51,.13), 2.3),
        "arrow": glow("Gravity comparison", (.82,.11,.012), .38),
    }


def person(name, parent, at, m):
    root = attach(name, None, None, at, parent)
    box(name+" torso", (0,0,.56), (.20,.135,.30), m["steel"], root, .055)
    box(name+" head", (0,0,.80), (.13,.12,.15), m["yellow"], root, .06)
    for side in (-1,1):
        box(name+" leg", (side*.056,0,.25), (.075,.095,.38), m["gunmetal"], root)
        box(name+" arm", (side*.123,0,.52), (.056,.065,.27), m["steel"], root)
    return root


def arrow(name, parent, at, length, m):
    coords = [(-.065,0,0),(.065,0,0),(.065,0,-length+.18),(.155,0,-length+.18),
              (0,0,-length),(-.155,0,-length+.18),(-.065,0,-length+.18)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coords, [], [list(range(len(coords)))])
    mesh.update()
    return attach(name, mesh, m["arrow"], at, parent)


def rope_position(distance, y):
    if distance < 0:
        return (-RADIUS, y, AXLE + distance)
    if distance > pi * RADIUS:
        return (RADIUS, y, AXLE - (distance - pi * RADIUS))
    theta = distance / RADIUS
    return (-RADIUS * cos(theta), y, AXLE + RADIUS * sin(theta))


def shaft(m, passengers=False, comparison=False):
    for index, floor in enumerate(FLOORS):
        box("Landing slab", (0,1.58,floor-.09), (5.3,.8,.18), m["concrete"])
        box("Concrete back bay", (0,1.26,floor+.96), (5.22,.21,1.93), m["concrete"])
        box("Rear crossbar", (0,1.11,floor+.12), (5.17,.10,.11), m["gunmetal"])
        for x in (-2.15,1.74):
            box("Rail bracket", (x,.59,floor+.67), (.13,1.02,.115), m["steel"])
        if index < 2:
            for x in (-2.39,2.21):
                box("Beam splice", (x,.78,floor+1.14), (.18,.15,.47), m["steel"])
    for x in (-2.41,2.25):
        box("Frame column", (x,.78,.04), (.19,.23,8.16), m["gunmetal"])
    for x,y in ((-2.14,.10),(-.25,.81),(.74,.84),(1.71,.30)):
        box("Guide rail", (x,y,.03), (.073,.092,8.0), m["steel"], edge=.01)
        box("Rail web", (x,y+.066,.03), (.038,.11,8.0), m["gunmetal"], edge=.008)
    for x in (-2.1,2.05):
        box("Top machine beam", (x,.43,3.88), (.23,1.45,.30), m["gunmetal"])
    box("Motor bed", (0,.58,3.82), (3.35,1.09,.25), m["gunmetal"])
    car = attach("Car frame", None, None, (-RADIUS,0,CAR_START))
    for z in (-.95,.93):
        box("Car crosshead", (0,.06,z), (1.93,1.56,.12), m["paint"], car)
    for x in (-.89,.89):
        box("Car upright", (x,.71,0), (.08,.12,1.88), m["paint"], car)
    box("Car interior rear", (0,.76,-.03), (1.76,.095,1.71), m["steel"], car)
    box("Car left side", (-.85,.01,-.04), (.07,1.46,1.71), m["steel"], car)
    box("Tinted right post", (.84,.56,-.04), (.08,.37,1.74), m["steel"], car)
    box("Cabin floor", (0,-.025,-.9175), (1.70,1.47,.075), m["floor"], car)
    box("Interior light", (0,-.03,.848), (1.45,.55,.017), m["ivory"], car)
    box("Handrail", (0,.648,-.29), (1.58,.062,.05), m["gunmetal"], car)
    box("Car door mullion", (.80,-.73,-.01), (.14,.09,1.79), m["steel"], car)
    box("Car door mullion", (-.80,-.73,-.01), (.14,.09,1.79), m["steel"], car)
    panels = [box("Car door panel", (side*.375,-.766,-.02), (.746,.055,1.71), m["paint"], car)
              for side in (-1,1)]
    for y in LANES:
        cylinder("Car rope termination", (0,y,1.075), .039,.23,m["steel"],car)
    for x,y in ((-.49,.28),(.02,.29),(.47,.28),(-.27,-.35),(.24,-.36)):
        if passengers:
            person("Passenger", car, (x,y,-.84), m)

    weight = attach("Counterweight frame", None, None, (RADIUS,0,WEIGHT_START))
    for z in (-.57,.56):
        box("Counterweight crossmember", (0,0,z), (1.07,.56,.12), m["gunmetal"], weight)
    for x in (-.49,.49):
        box("Counterweight stile", (x,0,0), (.085,.49,1.12), m["gunmetal"], weight)
    for number in range(8):
        z = -.46 + number*.128
        box("Slotted cast weight", (0,.005,z), (.87,.46,.116), m["iron"], weight)
        for x in (-.31,.31):
            box("Cast edge detail", (x,-.237,z), (.075,.019,.072), m["yellow"], weight)
    for y in LANES:
        cylinder("Weight rope termination", (0,y,.68), .037,.22,m["steel"],weight)

    cylinder("Traction motor", (0,.50,AXLE), .49,.62,m["paint"],along_y=True)
    for index in range(10):
        theta = 2*pi*index/10
        fin = box("Motor cooling rib", (.48*cos(theta),.51,AXLE+.48*sin(theta)),
                  (.092,.51,.057), m["gunmetal"])
        fin.rotation_euler.y = -theta
    box("Terminal housing", (.39,.52,AXLE+.41), (.35,.35,.19), m["gunmetal"])
    box("Motor base", (0,.60,AXLE-.44), (1.12,.65,.16), m["gunmetal"])
    wheel = attach("Traction sheave", None, None, (0,0,AXLE))
    cylinder("Sheave rim", (0,0,0), RADIUS-.016,.385,m["sheave"],wheel,True)
    for y in (-.21,-.10,0,.10,.21):
        cylinder("Groove shoulder", (0,y,0), RADIUS+.009 if y == -.21 else RADIUS+.021,.041,m["groove"],wheel,True)
    cylinder("Wheel front face", (0,-.24,0), RADIUS-.09,.10,m["sheave"],wheel,True)
    cylinder("Wheel hub", (0,-.325,0), .27,.13,m["steel"],wheel,True)
    for number in range(8):
        theta = 2*pi*number/8
        radius = .56
        cylinder("Recess", (radius*cos(theta),-.296,radius*sin(theta)), .125,.012,m["gunmetal"],wheel,True)
        cylinder("Hub bolt", (.20*cos(theta),-.397,.20*sin(theta)), .027,.026,m["gunmetal"],wheel,True)
    box("Sheave index mark", (-.82,-.298,.13), (.28,.012,.061), m["yellow"],wheel, .006)

    strands = []
    for y in LANES:
        cable("Fixed wrap geometry", [rope_position(pi*RADIUS*i/64,y) for i in range(65)], .023,m["rope"])
        for x in (-RADIUS,RADIUS):
            strands.append(cylinder("Vertical wire rope", (x,y,AXLE), .023,1,m["rope"]))
    marker = cable("Paint mark on one rope", [(0,0,0)]*15, .059,m["blue"])
    if comparison:
        arrow("Cabin gravity", car, (-.48,-.92,.78), 1.17 if passengers else .68, m)
        arrow("Counterweight gravity", weight, (.24,-.36,.47), .92, m)

    def move(progress, opening=0, show_marker=False):
        displacement = TRAVEL * progress
        car.location.z = CAR_START + displacement
        weight.location.z = WEIGHT_START - displacement
        wheel.rotation_euler.y = displacement / RADIUS
        for i, strand in enumerate(strands):
            top_of_rope_end = car.location.z + 1.185 if i % 2 == 0 else weight.location.z + .79
            strand.location.z = (AXLE + top_of_rope_end)/2
            strand.scale.z = AXLE - top_of_rope_end
        for side, panel in zip((-1,1), panels):
            panel.location.x = side*(.375 + .69*opening)
            panel.hide_render = comparison
        marker.hide_render = not show_marker
        for i, point in enumerate(marker.data.splines[0].points):
            point.co = (*rope_position(displacement-.245 + (i-7)*.022, LANES[0]),1)
        marker.data.update_tag()
    return move


def floor_readout(m, parent, floor):
    x, y, z = -1.14, -1.427, floor + 2.29
    box("Floor annunciator", (x,y,z), (.62,.077,.32), m["gunmetal"], parent)
    box("Display glass", (x,y-.047,z), (.53,.018,.24), m["floor"], parent)
    bars = [(0,.069,.086,.016),(.047,.034,.015,.064),(.047,-.034,.015,.064),
            (0,-.069,.086,.016),(-.047,-.034,.015,.064),(-.047,.034,.015,.064),(0,0,.086,.016)]
    digits = []
    for digit, segments in enumerate(((1,2),(0,1,6,4,3),(0,1,6,2,3)), start=1):
        root = attach(f"Readout {digit}", None,None,(x+.068,y-.059,z),parent)
        for segment in segments:
            px,pz,w,h = bars[segment]
            box("LED segment", (px,0,pz),(w,.011,h),m["amber"], root,.003)
        digits.append(root.children[:])
    return digits


def landing(m, floor):
    wall = attach("Sectioned lobby", None,None,(0,0,0))
    for x,width in ((-3.48,3.02),(1.96,4.85)):
        box("Limestone jamb wall", (x,-1.24,floor+1.2), (width,.37,2.40), m["plaster"],wall)
        for z in (.56,1.14,1.72):
            box("Stone joint", (x,-1.431,floor+z), (width,.011,.012),m["gunmetal"],wall,.002)
    box("Header masonry",(-1.14,-1.24,floor+2.22),(1.74,.37,.38),m["plaster"],wall)
    box("Header masonry upper",(-.15,-1.24,floor+2.84),(8.5,.37,.88),m["plaster"],wall)
    box("Terrazzo landing", (0,-3.20,floor-.15),(8.9,3.63,.30),m["floor"],wall)
    box("Landing sill", (-1.14,-1.09,floor-.0135),(1.68,.57,.027),m["steel"],wall,.008)
    for x in (-1.96,-.32):
        box("Brushed jamb", (x,-1.445,floor+.99),(.134,.15,1.98),m["steel"],wall)
    box("Brushed header", (-1.14,-1.44,floor+1.99),(1.75,.15,.145),m["steel"],wall)
    box("Call station", (.22,-1.455,floor+.99),(.20,.064,.36),m["gunmetal"],wall)
    cylinder("Call button", (.22,-1.495,floor+.99), .052,.023,m["amber"],wall,True)
    doors = [box("Landing door",(-1.14+side*.385,-1.388,floor+.973),
                 (.767,.10,1.93),m["steel"],wall) for side in (-1,1)]
    digits = floor_readout(m,wall,floor)

    base = {obj.name: obj.location.copy() for obj in wall.children}

    def set_landing(reveal, opening, digit):
        for obj in wall.children_recursive:
            obj.hide_render = reveal >= .999
        for obj in wall.children:
            origin = base[obj.name]
            if obj.name.startswith(("Terrazzo", "Landing sill")):
                obj.location.z = origin.z - reveal*4
            elif obj.name.startswith(("Header masonry", "Floor annunciator", "Display glass",
                                      "Readout", "Brushed header")):
                obj.location.z = origin.z + reveal*7
            else:
                obj.location.x = origin.x + (-1 if origin.x < -1.14 else 1)*reveal*7
        for side, door in zip((-1,1), doors):
            door.location.x = -1.14 + side*(.385+.76*opening+reveal*7)
        for i, bars in enumerate(digits, start=1):
            for bar in bars:
                bar.hide_render = i != digit or reveal >= .999
    return set_landing


def seesaw(m):
    box("Playground deck", (0,0,-.095), (10,7,.19),m["floor"])
    box("Pivot foot", (0,0,.15),(.53,.83,.30),m["gunmetal"])
    for y in (-.28,.28):
        leg = box("Pivot cheek",(0,y,.58),(.32,.12,.92),m["paint"])
        leg.rotation_euler.y = .12 if y < 0 else -.12
    cylinder("Pivot shaft",(0,0,1.04),.115,.80,m["steel"],along_y=True)
    beam = attach("Seesaw beam",None,None,(0,0,1.04))
    box("Timber beam",(0,0,0),(4.9,.31,.16),m["plaster"],beam,.05)
    for x in (-2.04,2.04):
        box("Seat",(x,0,.12),(.63,.53,.12),m["paint"],beam,.052)
        cylinder("Seat grab handle",(x*.82,0,.32),.033,.35,m["steel"],beam)
    left = person("Left rider",beam,(-2.10,0,.11),m)
    right = person("Right rider",beam,(2.04,0,.11),m)
    right.scale = (1.23,1.23,1.23)

    def move(p):
        angle = -.30 + .53*ease((p-.22)/.54)
        beam.rotation_euler.y = angle
        for figure in (left,right):
            figure.rotation_euler.y = -angle
    return move


def build(index, count):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    render_settings(scene,'BLENDER_EEVEE',1920,1080,8)
    scene.view_settings.exposure = -.24
    studio_world(scene,(.11,.15,.18),.32)
    m = materials()
    area(scene,"Warm lobby key",(-5,-7,5),(0,0,.2),1740,(5,7),(1,.88,.73))
    area(scene,"Cool shaft wash",(4,-3,7),(0,0,0),1560,(4,7),(.76,.87,1))
    area(scene,"Overhead strip",(-1,1.5,8),(0,0,1),1700,(5,2),(.82,.92,1))
    area(scene,"Shaft bottom", (2,-2,-3),(0,0,0),490,(4,2),(.69,.81,1))
    if index == 2:
        area(scene,"Rope separation",(-3,-2,6.7),(0,-.09,4.5),255,(2,.65),(.88,.95,1))
    if index in (0,6):
        area(scene,"Door reflection",(-3,-4,1.4),(-1.1,-1.4,0),170,(.8,4),(1,.91,.8))
    data = bpy.data.cameras.new("Observation camera")
    data.type = 'ORTHO'
    camera = attach("Observation camera", data, None, (0,0,0))
    scene.camera = camera
    rig = None
    hall = None
    lever = None
    if index == 5:
        lever = seesaw(m)
    else:
        rig = shaft(m, passengers=index == 4, comparison=index in (3,4))
        if index in (0,6):
            hall = landing(m, FLOORS[0 if index == 0 else 2])

    def view(target, offset, scale):
        data.ortho_scale = scale
        target = Vector(target)
        camera.location = target + Vector(offset)
        camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()

    def pose(seconds):
        p = min(1,seconds*30/max(1,count-1))
        if index == 0:
            reveal = ease((p-.35)/.36)
            progress = .23*ease((p-.29)/.71)
            rig(progress)
            hall(reveal, 0, 1)
            view((-1.00+reveal*.81,0,-2.43+reveal*2.97), (1.25-reveal*.5,-12,1.25),
                 5.3+reveal*12.85)
        elif index == 1:
            progress = .23 + .77*ease(p/.90)
            rig(progress)
            view((-.17,0,.54),(.75,-12,1.25),18.15-.35*ease(p))
        elif index == 2:
            rig(ease((p-.06)/.81), show_marker=True)
            view((0,-.025,4.26),(.63-.35*ease(p),-5.45,7.3),5.65-.33*ease(p))
        elif index in (3,4):
            progress = ease((p-.19)/.65)
            rig(progress)
            view((-.19,0,-.11),(.75,-12,.64),15.65)
        elif index == 5:
            lever(p)
            view((0,0,.96),(1.80-.45*ease(p),-10,2.14),6.86-.25*ease(p))
        else:
            # At the end the car levels with the third landing before the doors move.
            progress = .82 + .18*ease(p/.38)
            opening = ease((p-.50)/.36)
            reveal = 1 - ease((p-.13)/.34)
            rig(progress,opening)
            hall(reveal,opening,3)
            view((-.17-.97*(1-reveal),0,.54+.94*(1-reveal)),(.75,-12,1.25),
                 18.15-12.75*(1-reveal))
    return scene, pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot,count)
    if checker := globals().get("check_mechanics"):
        names = ("opposed", "opposed", "traction", "empty", "loaded", "lever", "arrival")
        verify = runpy.run_path(str(Path(__file__).with_name("mechanics_review.py")))
        measure = None

        def model(graph):
            nonlocal measure
            measure = verify["RELATIONS"][names[args.shot]](scene, graph)

        if checker(scene, pose, count, lambda graph: measure(graph), model=model):
            return
    scene.render.resolution_percentage = 45 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 8
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True,exist_ok=True)
    ranges = ((.28,1),(0,.90),(0,1),(.19,.84),(.19,.84),(0,1),(0,.86))
    start,end = (round(x*(count-1)) for x in ranges[args.shot])
    rendered = {}
    for frame in range(0,count,4 if args.preview else 1):
        out = directory / f"{frame:05d}.jpg"
        source = min(max(frame,start),end)
        if out.exists():
            rendered[source] = out
            continue
        if source in rendered:
            out.hardlink_to(rendered[source])
        else:
            pose(source/30)
            scene.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)
        rendered[source] = out


if __name__ == "__main__":
    main()
