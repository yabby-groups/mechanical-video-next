"""Original 3D reconstruction and enlarged servo diagrams for ST31000528AS."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

COMMON = runpy.run_path(str(Path(__file__).parents[1] / "quarter-turn-faucet" / "scene.py"))
material, ring, block, cylinder, pipe, group, surface, bevel, setup, camera, ease = (
    COMMON[name] for name in
    ("material", "ring", "block", "cylinder", "pipe", "group", "surface", "bevel", "setup", "camera", "ease")
)
CENTER = Vector((-.17, 1.70, 0))
PIVOT = Vector((2.47, -2.32, 0))
TIP = Vector((-1.26, 3.66, 0))
OUTER, MIDDLE, INNER, PARK = -.50, -.17, .14, .25
TOP = 1.16

# The length and width reproduce the outline ratio in the Seagate manual.
VIEWS = (
    ((.25,.36,.48), (.12,-.24,1), 13.8),
    ((.38,.86,.90), (.02,-.16,1), 11.8),
    ((0,.15,.55), (.78,-.71,.84), 14.5),
    ((1.08,.89,.94), (.88,-.42,.31), 8.8),
    ((2.45,-2.38,1.16), (.32,-.76,.83), 6.4),
    ((1.70,-1.17,1.12), (.13,-.40,1), 11.0),
    ((0,1.35,.74), (.13,-.17,1), 10.2),
    ((.95,.97,1.08), (.12,-.28,1), 8.9),
    ((0,0,0), (0,0,1), 10.8),
    ((.53,.20,.76), (.26,-.36,1), 11.4),
    ((1.48,1.07,1.16), (.55,-.84,.19), 5.2),
    ((.55,.45,.85), (.23,-.44,1), 11.8),
    ((.17,.4,.74), (.45,-.62,1), 13.0),
)


def sector(name, lo, hi, z, thickness, start, end, finish, parent, sides=14):
    return ring(name, ((lo,z),(hi,z),(hi,z+thickness),(lo,z+thickness)),
                finish, parent, start=start, end=end, sides=sides)


def polygon(name, points, z, height, finish, parent, rounding=.04):
    count = len(points)
    vertices = [(x,y,level) for level in (z,z+height) for x,y in points]
    faces = [tuple(reversed(range(count))), tuple(range(count,2*count))]
    faces += [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
    return bevel(surface(name, vertices, faces, finish, parent), rounding)


def arc_arrow(name, center, r, a, b, z, finish, parent):
    points = [(center[0]+r*cos(a+(b-a)*i/18),center[1]+r*sin(a+(b-a)*i/18),z)
              for i in range(19)]
    pipe(name, points, .035, finish, parent)
    end = Vector(points[-1])
    direction = (end-Vector(points[-2])).normalized()
    lateral = Vector((-direction.y,direction.x,0))
    triangle = [end+direction*.22,end-direction*.12+lateral*.14,
                end-direction*.12-lateral*.14]
    surface(name+" head", triangle, [(0,1,2)], finish, parent)


def finishes():
    finishes = {
        "ground": material("Dark navy stage", (.023,.045,.078), roughness=.40),
        "shell": material("Die cast graphite aluminium", (.058,.082,.105), .65,.35),
        "steel": material("Brushed stainless", (.46,.52,.58), .73,.28),
        "arm": material("Satin aluminum", (.42,.51,.59), .62,.29),
        "disc": material("Mirror gray coating", (.27,.36,.46), .74,.27),
        "edge": material("Platter rim", (.54,.65,.73), .72,.27),
        "black": material("Damping polymer", (.035,.050,.058), .18,.42),
        "magnet": material("Nickel plated magnet", (.20,.28,.35), .77,.25),
        "copper": material("Copper winding", (.81,.32,.08), .63,.23),
        "flex": material("Amber flex", (.48,.15,.035), .30,.34),
        "paper": material("Drive label", (.84,.87,.90), .03,.41),
        "gray": material("Printed ink", (.044,.071,.095), .05,.36),
        "green": material("Controller board", (.042,.20,.145), .21,.54),
        "cyan": material("Target track", (.03,.79,.98), .17,.23,.60),
        "yellow": material("Reading head marker", (1,.52,.06), .16,.23,.53),
        "purple": material("Servo marks", (.51,.24,.83), .05,.31,.45),
        "marks": material("Track overlay", (.17,.45,.56), .20,.37,.16),
    }
    for name, color in (("cyan",(.012,.43,.72)),("yellow",(.92,.24,.014)),
                        ("purple",(.40,.084,.68)),("marks",(.075,.20,.27))):
        nodes = finishes[name].node_tree.nodes
        emission = nodes.new("ShaderNodeEmission")
        emission.inputs["Color"].default_value = (*color,1)
        finishes[name].node_tree.links.new(emission.outputs[0],nodes["Material Output"].inputs["Surface"])
    return finishes


def annotated_radius(angle):
    x = PIVOT.x + TIP.x*cos(angle) - TIP.y*sin(angle)
    y = PIVOT.y + TIP.x*sin(angle) + TIP.y*cos(angle)
    return (Vector((x,y,0))-CENTER).length


def track_overlay(f, shot, spindle, actuator):
    overlay = group("Explanatory overlays", (*CENTER[:2],0))
    if shot in (0,1,6,7,9,12):
        for index, radius in enumerate((.94,1.21,1.50,1.77,2.07,2.36,2.65,2.93,3.20,3.48,3.68)):
            sector(f"Teaching track {index}",radius-.010,radius+.010,TOP+.006,.005,
                   0,tau,f["marks"],overlay,sides=96)
        target_radius = annotated_radius(INNER if shot == 0 else MIDDLE)
        sector("Target track centerline",target_radius-.037,target_radius+.037,TOP+.016,.008,
               0,tau,f["cyan"],overlay,sides=112)
        block("Head highlight", (*TIP[:2],TOP+.50), (.29,.25,.12), f["yellow"], actuator,.02)
    if shot in (0,1,6,7,9,11,12):
        # Moving arcs distinguish the rotation of the media from the radius in space.
        tick_group = group("Rotating media reference", parent=spindle)
        for index in range(5):
            a = index*tau/5+.13
            for radius, span in ((3.78,.31),(3.62,.17)):
                sector("Rotation reference",radius-.047,radius+.031,TOP+.030,.011,
                       a,a+span,f["cyan"],tick_group)
    wedges = group("Rotating servo overlay",parent=spindle)
    if shot in (7,9):
        for i in range(9):
            a = i*tau/9
            for j in range(9):
                radius = .90+j*.31
                sector("Magnetization pattern",radius,radius+.24,TOP+.019,.009,
                       a,a+.075,f["purple"],wedges,sides=3)
    if shot == 11:
        sector("Inner landing area",.72,1.07,TOP+.010,.009,0,tau,f["yellow"],overlay,sides=112)
    return wedges


def drive(f, shot):
    base = group("Drive housing")
    block("Machined base plate", (0,0,-.27), (8.12,11.75,.48), f["shell"],base,.16)
    for x in (-3.93,3.93):
        block("Cast side wall", (x,-.04,.60), (.25,11.36,1.46), f["shell"],base,.058)
    for y in (-5.72,5.72):
        block("Cast end wall", (0,y,.60), (7.88,.26,1.46), f["shell"],base,.07)
    for x in (-3.53,3.53):
        for y in (-5.22,-.40,5.14):
            boss = group("Chassis screw boss",(x,y,0),base)
            cylinder("Screw boss",.257,.54,.30,f["shell"],boss,32)
            sector("Thread edge",.074,.155,.57,.047,0,tau,f["steel"],boss,32)
    block("Controller board", (-.38,-2.55,-.55),(6.86,5.3,.12),f["green"],base,.12)
    block("SATA connector", (-.40,-5.79,.04),(4.62,.45,.37),f["black"],base,.04)
    for i in range(23):
        x = -2.44+i*.177+(.21 if i>6 else 0)
        block("SATA contact",(x,-6.035,.08),(.085,.11,.09),f["copper"],base,.009)
    lid = group("Steel lid")
    block("Stamped lid",(0,0,1.47),(8.14,11.73,.24),f["steel"],lid,.22)
    block("Stamped panel",(.06,-.09,1.61),(7.50,10.96,.095),f["steel"],lid,.18)
    block("White identification label",(-.44,.15,1.674),(5.32,7.28,.025),f["paper"],lid,.11)
    for y,w in ((2.88,3.95),(2.55,3.16),(1.91,1.57),(1.73,2.71),(1.46,2.49),(-1.35,3.35),(-1.58,2.9)):
        block("Abstracted label typography",(-.72,y,1.695),(w,.06,.016),f["gray"],lid,.006)
    for i in range(37):
        width = (.022,.039,.071,.031,.046)[i%5]
        block("Barcode ink",(-2.73+i*.094,-2.13,1.694),(width,.48,.012),f["gray"],lid,0)
    spindle = group("Spindle",(*CENTER[:2],0),base)
    for index,z in enumerate((.62,1.10)):
        cylinder(f"Platter {index+1}",3.81,.12,z,f["disc"],spindle,120,.015)
        sector(f"Platter turned edge {index+1}",3.798,3.813,z-.044,.088,0,tau,
               f["edge"],spindle,120)
    cylinder("Spindle clamp",.73,.235,1.22,f["steel"],spindle,64,.035)
    cylinder("Spindle center cap",.24,.085,1.37,f["arm"],spindle,40,.018)
    for i in range(6):
        a = i*tau/6
        mount = group("Clamp screws",(.49*cos(a),.49*sin(a),0),spindle)
        cylinder("Clamp screw",.097,.041,1.353,f["black"],mount,12,.008)
        cylinder("Screw recess",.038,.011,1.379,f["steel"],mount,6,0)
    pivot_base = group("Actuator axle",(*PIVOT[:2],0),base)
    cylinder("Fixed actuator bearing",.53,1.36,.81,f["steel"],pivot_base,56,.030)
    cylinder("Pivot screw",.172,.10,1.54,f["black"],pivot_base,20,.012)
    rotor = group("Actuator",parent=pivot_base)
    four = ((1.24,False),(.96,True),(.78,False),(.48,True))
    for index,(z,lower) in enumerate(four):
        polygon(f"E-block arm {index+1}",
                [(-.54,-.34),(.48,-.21),(.49,.48),(-.56,2.48),(-1.20,2.81),
                 (-1.40,2.42),(-.78,.23)],z,.070,f["arm"],rotor)
        polygon(f"Suspension {index+1}",
                [(-1.33,2.52),(-.90,2.58),(-1.11,3.58),(-1.30,3.70),(-1.41,3.59)],
                z+.016,.047,f["steel"],rotor,.012)
        block(f"Head {index+1}",(*TIP[:2],z+(.038 if lower else -.028)),
              (.175,.229,.041),f["black"],rotor,.015)
    polygon("Coil frame", [(-.43,-.06),(.44,.16),(1.12,-.34),(1.18,-1.09),
                            (.57,-1.42),(-.32,-1.11)],.90,.14,f["black"],rotor)
    coil_loop = [(-.20,-.45,.997),(.42,-.21,.997),(.99,-.49,.997),(.96,-1.06,.997),
                 (.42,-1.25,.997),(-.19,-.97,.997),(-.20,-.45,.997)]
    for i in range(6):
        pipe("Voice coil winding" if i == 0 else f"Winding {i}",
             [(x*(1-i*.039),-.74+(y+.74)*(1-i*.075),z+(i%2)*.026)
              for x,y,z in coil_loop],.035,f["copper"],rotor,bezier=True)
    # The stationary yoke straddles the coil, with air clearance during travel.
    yoke_shape = [(-1.03,-.52),(-.78,-1.66),(.23,-2),(1.25,-1.85),
                  (1.49,-1.20),(1.38,-.28),(.65,-.22),(-.24,-.43)]
    polygon("Fixed lower magnet yoke",yoke_shape,.55,.21,f["magnet"],pivot_base,.075)
    upper = polygon("Fixed upper magnet yoke",yoke_shape,1.23,.22,f["magnet"],pivot_base,.075)
    for i in (-1,1):
        post = group("Yoke post", (1.13 if i == 1 else -.73, -1.66,0),pivot_base)
        cylinder("Yoke post steel",.16,.57,1.01,f["steel"],post,26,.02)
    pipe("Flex cable",[(.04,-.33,.83),(-.32,-.71,.93),(-.71,-1.14,.70),
                      (-.56,-1.57,.40),(-.13,-1.79,.40)],.071,f["flex"],pivot_base,bezier=True)
    return base,lid,spindle,rotor,upper


def servo_diagram(f):
    root = group("Unwrapped disk patch")
    block("Diagram backing", (0,0,-.08), (8.9,5.2,.14),f["shell"],root,.16)
    for y in (-1.48,0,1.48):
        block("Enlarged track boundary", (0,y,.04),(8.6,.042,.032),f["marks"],root,.006)
    for x in (-2.9,0,2.9):
        block("Upper servo burst", (x,.38,.08),(.69,.63,.060),f["purple"],root,.05)
        block("Lower servo burst", (x+.68,-.38,.08),(.68,.63,.060),f["purple"],root,.05)
    block("Target track centerline", (0,0,.105),(8.62,.053,.034),f["cyan"],root,.004)
    head = block("Diagram head", (.35,.96,.34),(.52,.39,.16),f["yellow"],root,.07)
    correction = group("Radial correction arrow")
    pipe("Correction shaft",[(.35,.73,.37),(.35,.18,.37)],.044,f["yellow"],correction)
    surface("Correction arrow tip",[(.35,.05,.37),(.19,.26,.37),(.51,.26,.37)],
            [(0,1,2)],f["yellow"],correction)
    return head,correction


def flyby_diagram(f):
    root = group("Magnified head and air gap")
    block("Magnified disk cross section", (0,0,.18),(8.5,4.2,.36),f["disc"],root,.13)
    block("Magnified disk coating", (0,0,.374),(8.48,4.2,.032),f["steel"],root,.008)
    block("Magnified slider", (.00,.00,1.04),(2.63,1.33,.43),f["arm"],root,.068)
    block("Magnified suspension", (1.62,.05,1.43),(4.12,.62,.13),f["steel"],root,.039)
    block("Head at slider's trailing edge", (-1.22,0,.785),(.19,.65,.09),f["yellow"],root,.016)
    airflow = group("Airflow direction")
    for i in range(3):
        obj = group("Flow marker",(.7*i,-.35+.32*i,0),airflow)
        pipe("Air beneath slider",[(.80,0,.56),(-.76,0,.56)],.033,f["cyan"],obj)
        surface("Flow arrow tip",[(-.96,0,.56),(-.68,.105,.56),(-.68,-.105,.56)],
                [(0,1,2)],f["cyan"],obj)
    return airflow


def drive_pose(shot, time):
    step = lambda start,end: ease(time,start,end)
    angle = MIDDLE
    if shot == 0:
        angle = OUTER+(INNER-OUTER)*step(.27,1.49)
    elif shot == 1:
        angle = INNER+(MIDDLE-INNER)*step(.55,1.76)
    elif shot == 4:
        angle = MIDDLE
    elif shot == 5:
        angle = INNER+(OUTER-INNER)*step(.56,2.18)+(MIDDLE-OUTER)*step(3.52,5.23)
    elif shot == 7:
        angle = OUTER+(MIDDLE-OUTER)*step(.64,2.47)
    elif shot == 9:
        angle += .108*step(.35,1.13)-.108*step(1.75,2.86)
        angle += -.058*step(3.47,4.06)+.058*step(4.61,5.68)
    elif shot == 11:
        angle += (PARK-MIDDLE)*step(1.56,3.37)
    elif shot == 12:
        angle = OUTER+(MIDDLE-OUTER)*step(.55,2.54)
    rotation = 2.73*time
    if shot in (2,3,4):
        rotation = 0
    if shot == 11:
        stop_start, stop_end = 2.55,4.39
        fraction = min(1,max(0,(time-stop_start)/(stop_end-stop_start)))
        rotation = 2.73*(min(time,stop_start)+(stop_end-stop_start)*(fraction-.5*fraction**2))
    return angle,rotation


def build(shot):
    scene, cam = setup(shot)
    scene.eevee.taa_render_samples = 8
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .48
    for light in bpy.data.lights:
        light.energy *= .63
    f = finishes()
    block("Studio surface", (0,0,-.83), (120,120,.16), f["ground"],edge=0)
    target,direction,scale = VIEWS[shot]
    if shot == 8:
        head,arrow = servo_diagram(f)

        def pose(time):
            camera(cam,(0,-.06,0),(0,-.0001,1),10.15)
            head.location.y = .96*(1-ease(time,2.49,4.08))
            arrow.hide_render = time < 1.23 or time > 3.91
            for obj in arrow.children:
                obj.hide_render = arrow.hide_render

        def measure(graph):
            return {"offset": head.evaluated_get(graph).matrix_world.translation.y}

    elif shot == 10:
        flow = flyby_diagram(f)

        def pose(time):
            camera(cam,(.23,-.34,.54),(.06,-.99,.29),8.9-.48*ease(time,0,5.6))
            flow.location.x = .44-.84*((time%1.6)/1.6)

        def measure(graph):
            return {"flow":flow.evaluated_get(graph).matrix_world.translation.x}
    else:
        base,lid,spindle,actuator,upper = drive(f,shot)
        track_overlay(f,shot,spindle,actuator)
        flow_arrows = group("Bidirectional coil torque indicators")
        arc_arrow("Inward torque",(PIVOT.x,PIVOT.y),1.27,-1.76,-1.08,1.47,
                  f["yellow"],flow_arrows)
        arc_arrow("Outward torque",(PIVOT.x,PIVOT.y),1.27,-1.08,-1.76,1.47,
                  f["cyan"],flow_arrows)
        for obj in lid.children:
            obj.hide_render = shot not in (2,3)
        upper.hide_render = shot == 5
        heads = [bpy.data.objects[f"Head {index}"] for index in range(1,5)]
        head_heights = [head.location.z for head in heads]

        def pose(time):
            progress = ease(time,0,6)
            location = Vector(target)
            if shot in (2,3,4,5,6,10,11,12):
                location += Vector((.15*progress,.10*progress,0))
            camera(cam,location,direction,scale-(.5*progress if shot in (2,3,4,5,11,12) else 0))
            angle,rotation = drive_pose(shot,time)
            actuator.rotation_euler.z = angle
            spindle.rotation_euler.z = rotation
            lid.location = (-2.45*ease(time,1.64,5.1),.90*ease(time,1.64,5.1),2.85*ease(time,.54,2.07)) if shot == 2 else (-3.35,1.8,3.0)
            lid.rotation_euler.y = -.22*ease(time,1.63,4.50) if shot == 2 else -.22
            if shot == 4:
                upper.location.z = 1.12*ease(time,.80,2.58)
                upper.location.x = -.77*ease(time,2.17,4.42)
            if shot == 3:
                for wall in bpy.data.objects:
                    if wall.name.startswith(("Cast side wall","Cast end wall")):
                        wall.hide_render = True
            if shot == 11:
                landing = ease(time,3.97,4.47)
                for head,z,travel in zip(heads,head_heights,(-.0315,.0015,-.0515,.0215),strict=True):
                    head.location.z = z+travel*landing
            for obj in flow_arrows.children:
                outward = obj.name.startswith("Outward")
                obj.hide_render = shot != 5 or (not .58 <= time <= 2.27 if outward else not 3.42 <= time <= 5.32)

        def measure(graph):
            return {"actuator_angle":actuator.evaluated_get(graph).rotation_euler.z,
                    "disk_angle":spindle.evaluated_get(graph).rotation_euler.z}
    return scene,pose,measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene,pose,measure = build(args.shot)
    if "check_mechanics" in globals():
        if check_mechanics(scene,pose,count,measure,model=lambda graph: None,substeps=2):
            return
    scene.render.resolution_percentage = 38 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 7
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(exist_ok=True)
    for frame in range(0,count,4 if args.preview else 1):
        path = directory / f"{frame:05}.jpg"
        if not path.is_file():
            scene.frame_set(frame)
            pose(frame/30)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
