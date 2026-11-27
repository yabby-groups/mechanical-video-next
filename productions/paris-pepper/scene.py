"""Original Blender reconstruction of the Paris u’Select pepper mill."""

import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

SHARED = Path(__file__).resolve().parents[1] / "quarter-turn-faucet/scene.py"
spec = importlib.util.spec_from_file_location("faucet_geometry", SHARED)
geo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geo)

TAU = math.tau
FPS = 30
SECTION = dict(start=-.13, end=math.pi+.13, sides=56)
BODY = (
    (.86,.58),(.89,.64),(.89,.75),(.80,.83),(.92,.92),(.95,1.03),(.90,1.12),
    (.79,1.20),(.80,1.29),(.88,1.45),(.90,1.68),(.86,1.91),(.77,2.20),
    (.64,2.62),(.53,3.00),(.49,3.33),(.50,3.63),(.55,3.90),(.59,4.05),
    (.58,4.25),(.52,4.39),(.38,4.39),(.35,4.24),(.34,3.62),(.33,3.12),
    (.40,2.65),(.53,2.25),(.66,1.85),(.72,1.58),(.72,.95),(.70,.58),
)
CROWN = (
    (.30,4.36),(.50,4.36),(.57,4.42),(.54,4.52),(.65,4.60),(.77,4.76),
    (.82,4.98),(.80,5.19),(.72,5.37),(.58,5.51),(.38,5.61),(.23,5.63),
    (.10,5.63),(.10,4.36),
)
# Display gear proportions are pedagogical, in scene units.
ROTOR = ((0,.18),(.56,.18),(.57,.24),(.53,.46),(.42,.74),(.28,.91),(.105,.95),(0,.95))
STATOR = ((.61,.16),(.78,.16),(.80,.23),(.80,.73),(.76,.90),(.67,.93),
          (.52,.84),(.52,.71),(.575,.43),(.61,.24))


def eased(t, start, end):
    amount = max(0, min(1, (t-start)/(end-start)))
    return amount*amount*(3-2*amount)


def rotation(t, start, stop, turns):
    return turns * TAU * eased(t, start, stop)


def lighting_material(name, base, shade, scale, roughness, metal=0, bump=.1, stretch=(1,1,1)):
    finish = geo.material(name, base, metal, roughness)
    nodes = finish.node_tree.nodes
    link = finish.node_tree.links.new
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = stretch
    link(coords.outputs["Generated"], mapping.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3
    link(mapping.outputs[0], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .24
    ramp.color_ramp.elements[0].color = (*shade, 1)
    ramp.color_ramp.elements[1].position = .78
    ramp.color_ramp.elements[1].color = (*base, 1)
    link(noise.outputs["Fac"], ramp.inputs[0])
    shader = nodes.get("Principled BSDF")
    link(ramp.outputs[0], shader.inputs["Base Color"])
    normal = nodes.new("ShaderNodeBump")
    normal.inputs["Strength"].default_value = bump
    normal.inputs["Distance"].default_value = .07
    link(noise.outputs["Fac"], normal.inputs["Height"])
    link(normal.outputs["Normal"], shader.inputs["Normal"])
    return finish


def finishes():
    pal = {
        "red": lighting_material("Passion red lacquer", (.40,.021,.027), (.26,.006,.014),
                                13, .23, bump=.055, stretch=(2,2,.22)),
        "wood": lighting_material("Beech near cut", (.73,.45,.24), (.40,.19,.09), 22, .45,
                                 stretch=(3,3,.19)),
        "metal": lighting_material("Machined steel", (.45,.49,.52), (.25,.28,.30), 59, .28,
                                    .75, .09, (1,1,3)),
        "black": geo.material("Black carrier", (.026,.031,.033), 0, .27),
        "cream": geo.material("Ivory mounting ring", (.75,.67,.46), 0, .35),
        "brass": geo.material("Turned metal knob", (.61,.39,.16), .72, .27),
        "teal": lighting_material("Dark slate", (.085,.19,.18), (.036,.089,.08), 21, .54),
        "table": lighting_material("Oak countertop", (.49,.30,.155), (.32,.17,.072), 17, .48,
                                   stretch=(2,13,1)),
        "tile": geo.material("Pale sage ceramic tiles", (.32,.48,.43), 0, .35),
        "grout": geo.material("Grout", (.155,.20,.183), 0, .56),
        "plate": geo.material("Warm glazed porcelain", (.89,.86,.77), 0, .28),
        "rim": geo.material("Pine green glaze", (.044,.18,.16), 0, .27),
        "paper": geo.material("Uncoated sampling paper", (.87,.90,.80), 0, .67),
        "ink": geo.material("Brass setting numerals", (.91,.65,.30), .12, .34),
        "accent": geo.material("Warm amber sample", (.95,.42,.052), 0, .46),
        "guide": geo.material("Mint line", (.11,.69,.60), 0, .35, .17),
        "soup": lighting_material("Pumpkin soup", (.76,.31,.022), (.56,.15,.009), 26, .29),
        "greens": lighting_material("Herb", (.09,.26,.036), (.031,.091,.014), 16, .46),
    }
    colors = {
        "husk": ((.111,.070,.038),(.030,.018,.012)),
        "crumb": ((.52,.30,.13),(.22,.13,.064)),
        "white": ((.74,.61,.40),(.38,.31,.20)),
        "green": ((.31,.38,.10),(.13,.16,.045)),
        "redpepper": ((.47,.135,.061),(.20,.04,.02)),
        "pink": ((.67,.076,.12),(.40,.034,.075)),
        "coriander": ((.59,.42,.21),(.32,.20,.08)),
    }
    for key, (base, dark) in colors.items():
        pal[key] = lighting_material(key, base, dark, 14, .65, bump=.63)
    return pal


def revolve(name, profile, finish, parent=None, cut=False):
    obj = geo.ring(name, profile, finish, parent, **(SECTION if cut else {}))
    return obj


def wood_shell(name, profile, pal, parent=None, cut=False):
    shell = revolve(name, profile, pal["red"], parent, cut)
    shell.data.materials.append(pal["wood"])
    if cut:
        for polygon in shell.data.polygons[-2:]:
            polygon.material_index = 1
    return shell


def mark(name, string, xyz, size, finish, parent=None, angle=0):
    data = bpy.data.curves.new(name, "FONT")
    data.body = string
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.size = size
    data.extrude = .001
    data.materials.append(finish)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = xyz
    obj.rotation_euler = (math.pi/2, 0, angle)
    return obj


def tooth_mesh(name, levels, count, finish, parent, *, start=0, stop=TAU, inward=False):
    vertices, faces = [], []
    for index in range(count):
        angle = index * TAU / count
        if not start <= angle < stop:
            continue
        offset = len(vertices)
        for z, radius, depth, twist in levels:
            for radial, flank in ((0,-.42), (depth,-.12), (depth*.64,.25), (0,.46)):
                a = angle + twist + flank*TAU/count
                r = radius + radial*(-1 if inward else 1)
                vertices.append((r*math.cos(a),r*math.sin(a),z))
        for j in range(len(levels)-1):
            for k in range(4):
                faces.append(tuple(offset + n for n in
                    (4*j+k,4*j+(k+1)%4,4*(j+1)+(k+1)%4,4*(j+1)+k)))
        faces.extend((tuple(offset+i for i in (3,2,1,0)),
                      tuple(offset+4*(len(levels)-1)+i for i in (0,1,2,3))))
    return geo.bevel(geo.surface(name, vertices, faces, finish, parent), .003)


def mill(pal, *, section=False, bottom=False, upper=False, bare=False):
    root = geo.group("Mill at table")
    body = geo.group("Wooden body", parent=root)
    driver = geo.group("Handle drive", parent=root)
    shaft = geo.group("Spindle", parent=root)
    rotor = geo.group("Rotating burr", parent=root)
    stator = geo.group("Stationary burr", parent=body)
    dial = geo.group("Bottom selector", parent=body)
    top_nut = geo.group("Top cap nut", parent=root)
    if not bare:
        if not bottom:
            wood_shell("Painted beech hopper", BODY, pal, body, section or upper)
            wood_shell("Turned red head", CROWN, pal, driver)
            geo.cylinder("Textured brass nut", .177, .16, 5.69, pal["brass"], top_nut, sides=28, edge=.025)
            geo.cylinder("Visible steel tip", .069, .14, 5.63, pal["metal"], shaft, edge=.008)
        if not upper:
            wood_shell("Setting collar", ((.72,.015),(.91,.015),(.95,.06),(.94,.52),
                                         (.89,.56),(.74,.56)), pal, dial, section)
            for i in range(6):
                a = i*.255
                mark("Setting numeral", str(i+1), (.945*math.sin(a),-.945*math.cos(a),.305),
                     .125, pal["ink"], dial, a)
            geo.surface("Fixed index", ((-.054,-.895,.714),(.054,-.895,.714),(0,-.895,.632)),
                        ((0,1,2),),pal["ink"],body)
    if section or upper or bottom or bare:
        geo.cylinder("Steel spindle", .105, 5.05, 3.18, pal["metal"], shaft, sides=28, edge=.008)
        geo.block("Spindle flat", (0,-.101,3.19), (.083,.017,4.80), pal["black"], shaft, edge=.004)
    if not upper and (section or bottom or bare):
        cut = section and not bottom
        revolve("Fixed outer burr metal", STATOR, pal["metal"], stator, cut)
        levels = ((.19,.612,.010,-.08),(.43,.579,.018,0),(.64,.539,.024,.10),(.83,.522,.036,.20))
        tooth_mesh("Fixed burr cutting faces", levels, 26, pal["metal"], stator,
                   start=0, stop=math.pi if cut else TAU, inward=True)
        revolve("Inner burr metal", ROTOR, pal["metal"], rotor)
        tooth_mesh("Inner burr cutting faces",
                   ((.195,.553,.028,0),(.43,.527,.031,.13),(.70,.427,.078,.39),
                    (.89,.284,.125,.65)), 12, pal["metal"], rotor)
        if not bare:
            revolve("Molded carrier boundary", ((.76,.09),(.88,.09),(.88,.68),(.79,.68)),
                    pal["black"], body, cut)
        mount = geo.group("Fixed ivory guide", parent=root)
        revolve("Screw-mounted guide", ((.74,.72),(.885,.72),(.91,.78),(.91,.90),(.72,.90)),
                pal["cream"], mount, cut)
        for x,y in ((-.56,-.57),(.56,.57)):
            screw = geo.cylinder("Opposed screw", .070, .045, .756, pal["metal"], mount,
                                sides=22, edge=.005)
            screw.location.x, screw.location.y = x,y
            geo.block("Screw recess", (x,y,.731), (.074,.012,.008), pal["black"], mount, edge=0)
    return root, body, driver, shaft, rotor, stator, dial, top_nut


def seed_meshes(pal, kind):
    rng = random.Random(kind)
    meshes = []
    for index in range(4):
        sides = 10
        vertices = [(0,0,-.80), (0,0,.91)]
        for row,z in enumerate((-.57,-.12,.34,.69)):
            width = math.sqrt(1-z*z)
            for i in range(sides):
                angle = TAU*(i+row*.24)/sides
                radius = width*rng.uniform(.78,1.13)
                vertices.append((radius*math.cos(angle),radius*math.sin(angle),z+rng.uniform(-.11,.11)))
        faces = []
        for k in range(sides):
            next_k = (k+1)%sides
            faces.extend(((0,next_k+2,k+2),(1,32+k,32+next_k)))
            for row in range(3):
                a,b = 2+row*sides+k, 2+row*sides+next_k
                faces.extend(((a,b,b+sides),(a,b+sides,a+sides)))
        shape = geo.surface("Pepper mesh",vertices,faces,pal[kind],smooth=kind!="crumb")
        if kind == "crumb":
            shape.data.materials.append(pal["husk"])
            for face in shape.data.polygons:
                face.material_index = int(rng.random() < .29)
        meshes.append(shape.data)
        bpy.data.objects.remove(shape,do_unlink=True)
    return meshes


def particle(name, mesh, xyz, radius, rng, parent=None):
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = xyz
    obj.rotation_euler = [rng.uniform(0,TAU) for _ in range(3)]
    obj.scale = (radius,radius*rng.uniform(.72,1.2),radius*rng.uniform(.66,1.02))
    return obj


def particles(pal, x, y, z, width, quantity, size, kind, seed, *, name="Grain"):
    rng = random.Random(seed)
    meshes = seed_meshes(pal,kind)
    result = []
    for i in range(quantity):
        angle = rng.uniform(0,TAU)
        dist = width*rng.random()**.69
        radius = rng.uniform(*size)
        result.append(particle(name, meshes[i%4],
                       (x+math.cos(angle)*dist,y+math.sin(angle)*dist,z+radius*.63),
                       radius,rng))
    return result


def falling(pal, x, y, floor, height, width, count, coarse, start, end):
    rng = random.Random(76 if coarse else 272)
    objects = particles(pal,x,y,floor,width,count,(.025,.075) if coarse else (.010,.024),
                        "crumb",3 if coarse else 37)
    bed = [obj.location.copy() for obj in objects]

    def pose(t):
        for i,(obj,target) in enumerate(zip(objects,bed,strict=True)):
            launch = start+(end-start)*i/count
            progress = max(0,min(1,(t-launch)/.44))
            obj.hide_render = obj.hide_viewport = t<launch
            obj.location.x = x+(target.x-x)*progress
            obj.location.y = y+(target.y-y)*progress
            obj.location.z = target.z+(height-floor)*(1-progress**2)
    return pose


def kitchen(pal):
    geo.block("Countertop", (0,0,-.255), (32,27,.50),pal["table"],edge=.15)
    geo.block("Back wall", (0,5.55,4.0),(32,.17,8.5),pal["grout"],edge=.04)
    for row in range(4):
        for column in range(-7,8):
            x = column*1.76+(.88 if row%2 else 0)
            geo.block("Glazed tile",(x,5.42,.54+row*1.04),(1.73,.11,1.01),pal["tile"],edge=.038)


def plinth(pal, z=-.39):
    geo.block("Slate set", (0,0,z), (50,40,.48),pal["teal"],edge=.1)


def plate(pal,x,y,radius):
    profile = ((0,.026),(.69,.026),(.87,.052),(.98,.18),(1,.225),(.975,.25),
               (.90,.217),(.77,.110),(.60,.078),(0,.078))
    disk = revolve("Glazed dish",[(r*radius,z*radius) for r,z in profile],pal["plate"])
    disk.location.x,disk.location.y=x,y
    lip = revolve("Green line on rim",[(.968*radius,.237*radius),(.986*radius,.229*radius),
                                      (.993*radius,.235*radius),(.977*radius,.244*radius)],
                 pal["rim"])
    lip.location.x,lip.location.y=x,y


def aim(cam, target, direction, width):
    cam.location = Vector(target) + Vector(direction).normalized()*12
    cam.data.ortho_scale = width
    geo.look(cam,target)


def food(pal):
    plate(pal,-2.05,0,1.63)
    bowl = revolve("Soup surface",((0,.189),(1.08,.189),(1.23,.225),(0,.225)),pal["soup"])
    bowl.location.x = -2.05
    plate(pal,2.00,0,1.65)
    rng = random.Random(75)
    for i in range(19):
        x,y = (rng.uniform(-1.04,1.04) for _ in range(2))
        wedge = geo.block("Roasted squash",(2+x,y,.27),(.47,.23,.19),pal["soup"],edge=.048)
        wedge.rotation_euler.z = rng.uniform(-2.4,2.4)
    for x in (-2.05,2):
        particles(pal,x,0,.23,1,19,(.035,.078),"green",29,name="Chopped herb")


def gap_pair(pal):
    # Two open test slots. The pieces only describe the effective exit clearance.
    samples = []
    overlay = []
    for x,gap,color in ((-1.43,.27,"guide"),(1.43,.79,"accent")):
        for side in (-1,1):
            geo.block("Gap surface", (x+side*(gap/2+.38),0,.62),(.76,.85,1.24),pal["metal"],edge=.026)
            geo.block("Gap color marker",(x+side*gap/2,-.461,1.30),(.047,.054,.26),pal[color],edge=.009)
        overlay.append(geo.block("Clearance line", (x,-.49,1.32),
                                 (gap,.019,.025),pal[color],edge=0))
        if x > 0:
            overlay.append(geo.block("Exit line", (x,-.49,.13),
                                     (gap,.019,.025),pal[color],edge=0))
        obj = particles(pal,x,0,2.10,0,1,(.22,.22),"crumb",707,
                        name="Narrow-slot fragment" if x < 0 else "Wide-slot fragment")[0]
        obj.rotation_euler = (0,0,0)
        obj.scale = (.24,.21,.22)
        samples.append(obj)

    def pose(t):
        height = 2.13 - 2.45 * eased(t, 2.8, 5.65)
        samples[0].location.z = max(1.46, height)
        samples[1].location.z = height
        for line in overlay:
            line.hide_render = t < 5.2
    return pose


def build(shot):
    scene,cam=geo.setup(shot)
    pal=finishes()
    scene.eevee.taa_render_samples=6
    scene.eevee.shadow_ray_count=2
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.42
    if shot in (0,1,13,14,15,16,19,21,22,23,24):
        kitchen(pal)
    elif shot == 11:
        plinth(pal, -.81)
    elif shot not in (7,10):
        plinth(pal, -1.6 if shot in (8,9) else -.34)

    if shot in (0,1):
        plate(pal,-1.70,0,1.41)
        plate(pal,1.70,0,1.41)
        particles(pal,-1.70,0,.116,.74,135,(.012,.027),"crumb",633)
        particles(pal,1.70,0,.120,.74,52,(.042,.101),"crumb",452)
        root,_,driver,*_=mill(pal)
        root.location=(1.7,0,1.48)
        shower=falling(pal,1.70,0,.12,1.50,.72,39,True,-.25 if shot==0 else 0,1.75)

        def pose(t):
            if shot==0:
                aim(cam,(0,0,.62),(0,-7,5.0),6.85)
                shower(t)
                driver.rotation_euler.z=rotation(t,-.20,2.1,.54)
            else:
                aim(cam,(0,0,.20),(.001,-1.9,10),7.10)
                shower(2.25)
                root.location.z=1.48+4*eased(t,0,1.2)
        return scene,pose

    if shot==11:
        animate=gap_pair(pal)
        aim(cam,(0,0,.91),(0,-8,3.8),6.34)
        return scene,animate

    if shot in (13,14,15,22):
        for x in (-2.05,2.05):
            sheet=geo.block("Sampling paper",(x,0,.028),(2.58,2.3,.028),pal["paper"],edge=.01)
            sheet.rotation_euler.z = .052 if x<0 else -.084
        if shot==14:
            geo.block("First-grind side paper",(0,.08,.032),(1.12,1.37,.03),pal["paper"],edge=.008)
        if shot in (15,22):
            particles(pal,-2.05,0,.045,.79,165,(.012,.032),"crumb",88)
            particles(pal,2.05,0,.045,.72,51,(.034,.112),"crumb",54)
            def pose(t):
                factor=eased(t,.3,3.1)
                if shot==22:
                    aim(cam,(1.98,0,.04),(.4,-7+2*factor,5.7),2.65-.35*factor)
                else:
                    aim(cam,(0,0,.19),(0,-3.6+1.8*factor,9),7.65-.44*factor)
            return scene,pose
        root,_,driver,*_=mill(pal)
        root.location=(-2.05,0,1.7)
        left=falling(pal,-2.05,0,.041,1.7,.68,88,False,.24,1.77)
        right=falling(pal,2.05,0,.041,1.7,.61,48,True,2.0,4.3)
        first=falling(pal,0,.08,.05,1.7,.35,16,True,.55,2.25)

        def pose(t):
            if shot==14:
                aim(cam,(0,0,.73),(0,-6,6.0),8.2)
                first(t)
                root.location.x=2.05*eased(t,3.15,4.35)
                left(-1)
                right(t-2.85)
            else:
                aim(cam,(0,0,.67),(0,-7,4.9),8.0)
                root.location.x=-2.05+4.1*eased(t,1.85,2.27)
                left(t)
                right(t if t>=2.28 else -1)
                first(-1)
            driver.rotation_euler.z=rotation(t,0,4.6,1.4)
        return scene,pose

    if shot in (16,23):
        food(pal)
        a=falling(pal,-2.05,0,.228,1.22,1.05,84,False,.11,2.5)
        b=falling(pal,2.05,0,.255,1.30,1.0,30,True,3.0,5.8)
        root,_,driver,*_=mill(pal)
        root.location=(-2.05,0,1.25)

        def pose(t):
            if shot==23:
                aim(cam,(2.0,0,.44),(2.1,-6,4.0),4.38)
            else:
                aim(cam,(-1.26,0,1.0),(-.3,-5,6.9),5.50)
            a(t)
            b(t)
            root.location.x=-2.05+4.10*eased(t,2.55,3.0)
            driver.rotation_euler.z=rotation(t,0,6.1,1.80)
        return scene,pose

    if shot in (17,18):
        kinds=("husk","white","green","redpepper","coriander") if shot==17 else ("husk","pink")
        for i,kind in enumerate(kinds):
            x=(i-(len(kinds)-1)/2)*(1.47 if shot==17 else 2.65)
            plate(pal,x,0,.65 if shot==17 else .86)
            particles(pal,x,0,.075,.41 if shot==17 else .55,24 if shot==17 else (52 if i==0 else 9),
                      (.052,.093),kind,31+i)
        direction=(.2,-3.1,9.5)
        aim(cam,(0,0,.07),direction,8.3 if shot==17 else 6.2)

        def pose(t):
            phase=eased(t,.35,3.12)
            aim(cam,(0,0,.10),(.5-.64*phase,-3.1+1.3*phase,9.5),8.3 if shot==17 else 6.2)
        return scene,pose

    if shot==7:
        root,body,_,shaft,rotor,stator,_,_=mill(pal, section=True, bottom=True)
        mount=scene.objects["Fixed ivory guide"]
        # Lift the bottle away from the stationary bottom assembly for observation.
        wood_shell("Detached base of the bottle",((.87,.90),(.97,.92),(.94,1.27),
                   (.77,1.52),(.71,1.49),(.71,.90)),pal,body)
        mount.parent=body
        aim(cam,(0,0,1.15),(2.1,-8.4,-3.1),4.35)

        def pose(t):
            body.location.z=1.46*eased(t,.3,2.65)
            stator.parent=root
            shaft.location.z=-.35
            shaft.scale.z=.36
        return scene,pose

    section=shot in (5,6,8,9,19)
    bottom=shot==10
    upper=shot in (3,4)
    root,body,driver,shaft,rotor,stator,dial,nut=mill(pal,section=section,bottom=bottom,upper=upper, bare=shot==20)
    if shot==20:
        aim(cam,(0,0,1.25),(1.1,-5,4),4.5)
    cameras={
        2:((0,0,.58),(.22,-8,1.65),3.23),
        3:((0,0,4.55),(2,-8,3.65),3.12),
        4:((0,0,4.42),(.4,-3.8,9.2),2.73),
        5:((0,0,2.88),(2.6,-9.3,1.3),10.73),
        6:((0,0,1.28),(-4.3,-8,3.7),5.75),
        8:((.22,0,.77),(2.4,-8.6,3.3),2.75),
        9:((.09,0,.47),(-1.25,-8,1.0),2.25),
        10:((0,0,.12),(1.4,-4.9,-6),3.70),
        12:((0,0,.60),(-.15,-8,2.5),3.12),
        19:((0,0,2.75),(-1.6,-8,2.3),9.95),
        21:((0,0,2.83),(.75,-8,1.8),10.75),
        24:((0,0,2.75),(-1.9,-8,1.8),10.60),
    }
    if shot in cameras:
        aim(cam,*cameras[shot])
    if shot in (3,4):
        if shot==3:
            # The opening is visible only after lifting the wooden head.
            extra=particles(pal,0,-.23,5.56,.30,11,(.057,.090),"husk",173)
        else:
            extra=particles(pal,0,-.21,5.30,.20,12,(.056,.087),"husk",245)
        bases=[obj.location.copy() for obj in extra]
    if shot in (5,6,19):
        rng=random.Random(61)
        meshes=seed_meshes(pal,"husk")
        bed=[]
        for i in range(63):
            z=rng.uniform(.99,2.27)
            a=rng.uniform(.11,math.pi-.12)
            r=rng.uniform(.22,.59-.17*max(0,z-1.63))
            bed.append(particle("Whole pepper in hopper",meshes[i%4],
                                (r*math.cos(a),r*math.sin(a),z),rng.uniform(.063,.097),rng))
        incoming=particles(pal,.11,-.22,3.61,.15,8,(.059,.088),"husk",45)
        locations=[obj.location.copy() for obj in incoming]
    if shot in (8,9):
        p=particles(pal,.38,-.12,1.54,0,1,(.104,.104),"husk",23,
                    name="Whole pepper at entry")[0]
        chips=particles(pal,.54,-.17,.75,.065,5,(.026,.047),"crumb",143,
                        name="Reconstructed fragment")
        leads=[obj.location.copy() for obj in chips]
    if shot==10:
        light = bpy.data.lights.new("Outlet softbox", "AREA")
        light.energy, light.size = 520, 3.2
        lamp = bpy.data.objects.new(light.name, light)
        bpy.context.collection.objects.link(lamp)
        lamp.location = (-1.2,-2.8,-3)
        geo.look(lamp, (0,0,.25))
        shower=falling(pal,.56,-.04,-.72,.15,.10,33,True,.35,3.6)

    def pose(t):
        if shot in (2,12,21):
            dial.rotation_euler.z=-1.275*eased(t,.52,2.92)
            if shot==21:
                driver.rotation_euler.z=rotation(t,1.8,4.55,1.05)
        elif shot==24:
            driver.rotation_euler.z=rotation(t,.30,2.7,.81)
            phase=eased(t,.2,3.7)
            aim(cam,(0,0,2.75),(-1.9+1.25*phase,-8,1.8),10.60-.37*phase)
        elif shot==3:
            nut.location.x=-1.02*eased(t,1.20,2.52)
            nut.location.z=.28*eased(t,.22,1.35)
            nut.rotation_euler.z=rotation(t,.12,1.53,1.35)
            driver.location.x=1.18*eased(t,1.48,3.12)
            driver.location.z=.78*eased(t,1.4,3.1)
            for index,obj in enumerate(extra):
                obj.hide_render=obj.hide_viewport=t<3.15
                obj.location=bases[index]
                obj.location.z-=.98*eased(t,3.22+index*.08,4.22+index*.08)
        elif shot==4:
            driver.location=(2.45,0,.80)
            nut.location=(-2.20,0,.45)
            for index,obj in enumerate(extra):
                obj.location=bases[index]
                obj.location.z-=1.23*eased(t,.23+index*.10,1.85+index*.10)
        elif shot in (5,6,19):
            angle=rotation(t,.46,4.85,1.28) if shot!=5 else 0
            driver.rotation_euler.z=shaft.rotation_euler.z=rotor.rotation_euler.z=angle
            if shot==19:
                dial.rotation_euler.z=-1.275*eased(t,.2,1.69)
            for index,obj in enumerate(incoming):
                obj.location=locations[index]
                fraction=eased(t,.13+index*.11,1.72+index*.11)
                obj.location.z-=fraction*(1.36+.03*index)
                obj.location.x+=fraction*.075
        elif shot in (8,9):
            angle=rotation(t,.16,10.42,1.55)
            driver.rotation_euler.z=shaft.rotation_euler.z=rotor.rotation_euler.z=angle
            p.hide_render=p.hide_viewport=t>=4.0
            p.location.z=1.52-.62*eased(t,1.2,4.0)
            p.rotation_euler.y=2.0*eased(t,1.2,4.0)
            for index,obj in enumerate(chips):
                obj.hide_render=obj.hide_viewport=t<4.0
                obj.location=leads[index]
                obj.location.z-=.75*eased(t,4.0+index*.18,9.8+index*.21)
                obj.location.x+=.04*eased(t,7.2,10.1)
        elif shot==10:
            angle=rotation(t,.22,4.65,1.2)
            driver.rotation_euler.z=shaft.rotation_euler.z=rotor.rotation_euler.z=angle
            shower(t)
        elif shot==20:
            angle=rotation(t,.12,3.2,.85)
            driver.rotation_euler.z=shaft.rotation_euler.z=rotor.rotation_euler.z=angle
    return scene,pose


# Single-frame rendering of identical holds keeps 30 fps delivery without
# repeatedly shading the same evaluated geometry and camera.
MOTION = {
    0:(0,2.2),1:(0,1.21),2:(.50,2.94),3:(.10,5.05),4:(.20,3.00),
    5:(.12,2.51),6:(.12,4.87),7:(.29,2.68),8:(.14,10.44),9:(.14,10.44),
    10:(.2,4.67),11:(2.78,5.67),12:(.5,2.94),13:(0,4.77),14:(0,7.64),
    15:(.28,3.12),16:(0,6.26),17:(.34,3.15),18:(.34,3.15),19:(.11,4.88),
    20:(.11,3.22),21:(.50,4.56),22:(.28,3.12),23:(2.90,6.26),24:(.19,3.72),
}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    scene,pose=build(args.shot)
    if "check_mechanics" in globals():
        def authored(graph):
            return {"camera_height":scene.camera.evaluated_get(graph).matrix_world.translation.z}
        if check_mechanics(scene,pose,count,authored,model=lambda graph:None,substeps=2):
            return
    scene.render.resolution_percentage=38 if args.preview else 100
    folder=args.directory/f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    previous_time=previous_path=None
    for frame in range(0,count,5 if args.preview else 1):
        t=frame/FPS
        low,high=MOTION[args.shot]
        render_time=max(low,min(t,high))
        path=folder/f"{frame:05}.jpg"
        if not path.is_file():
            if render_time==previous_time:
                os.link(previous_path,path)
            else:
                scene.frame_set(frame)
                pose(render_time)
                scene.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
        previous_time,previous_path=render_time,path


if __name__=="__main__":
    main()
