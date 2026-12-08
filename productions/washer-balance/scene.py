"""Original front-loader animation and controlled eccentric-load comparisons."""
import argparse
import importlib
import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "blender"), str(HERE.parents[1])]
from cinematic import area, render_settings, studio_world, surface

bridge = importlib.import_module("productions.3d-print-bridging.scene")
box, group, cable, clamp = bridge.box, bridge.group, bridge.cable, bridge.clamp


def ring(name, outer, inner, front, back, material, parent, segments=72):
    profile = ((outer,front),(outer,back),(inner,back),(inner,front))
    vertices = [(r*cos(tau*i/segments),y,r*sin(tau*i/segments))
                for r,y in profile for i in range(segments)]
    faces = [(j*segments+i,j*segments+(i+1)%segments,
              ((j+1)%4)*segments+(i+1)%segments,((j+1)%4)*segments+i)
             for j in range(4) for i in range(segments)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = face.index//segments in (0, 2)
    edge = obj.modifiers.new("Formed edge", "BEVEL")
    edge.width, edge.segments = min(.027,(outer-inner)/5), 3
    return obj


def towel(name, material, parent, angle=0, width=1.0, radius=.925):
    rows, columns = 14, 15
    vertices = []
    for j in range(rows):
        for i in range(columns):
            u, v = i/(columns-1), j/(rows-1)
            theta = angle + (u-.5)*width+.047*sin(v*tau)*cos(u*pi)
            r = radius + .095*sin(v*4*pi+u*2*pi)*sin(pi*u) + .065*sin(pi*v)
            y = -.74+1.08*v+.10*cos(theta*3+v*tau)
            vertices.append((r*sin(theta),y,-r*cos(theta)))
    faces = [(j*columns+i,j*columns+i+1,(j+1)*columns+i+1,(j+1)*columns+i)
             for j in range(rows-1) for i in range(columns-1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    thickness = obj.modifiers.new("Folded textile thickness","SOLIDIFY")
    thickness.thickness = .057
    return obj


def build(index):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene["shot_index"] = index
    render_settings(scene, "BLENDER_EEVEE", 1920,1080,6)
    studio_world(scene,(.37,.46,.56),.47)
    white = surface("Ceramic white enamel",(.64,.71,.74),.16,.31)
    graphite = surface("Dark gasket",(.034,.045,.064),.18,.42)
    steel = surface("Brushed stainless drum",(.42,.50,.55),.68,.31,
                    grain=(90,8,75),bump=.004)
    amber = surface("Wet gold terry cloth",(.97,.43,.042),.0,.77,grain=(33,29,34),bump=.032)
    acrylic = surface("Control panel",(.014,.028,.051),.46,.23)
    green = surface("Control status",(.03,.67,.61),.18,.28)
    load = surface("Resultant load",(.88,.105,.022),.14,.36)
    blue = surface("Reference",(.055,.46,.85),.27,.31)
    floor = surface("Floor",(.076,.114,.164),.09,.55)
    box("Studio floor",(0,0,-.18),(200,200,.30),floor)
    test = index in (3,4)
    complete = index in (0,5,6,7)
    center_z = 2.02
    assemblies = []

    def fit(center):
        body = group("Fixed appliance", (center,0,center_z))
        tub = group(f"Suspended tub {center}", parent=body)
        rotor = group(f"Inner drum {center}", parent=tub)
        ring("Stainless inner basket",1.12,1.055,-.92,.70,steel,rotor)
        ring("Basket back plate",1.11,.001,.64,.72,steel,rotor)
        ring("Outer tub cutaway",1.20,1.145,-.71,.74,blue,tub)
        for j in range(3):
            angle = j*tau/3
            lifter = box("Laundry lifter",(1.01*sin(angle),-.12,-1.01*cos(angle)),
                         (.17,1.29,.113),white,rotor,.035)
            lifter.rotation_euler.y=-angle
        for row in range(6):
            for j in range(30):
                angle = (j+row*.5)*tau/30
                dot = box("Perforation witness",(1.054*sin(angle),-.82+row*.268,-1.054*cos(angle)),
                          (.043,.055,.011),graphite,rotor,0)
                dot.rotation_euler.y=-angle
        main = group("Wet towel mass",parent=rotor)
        towel("Wet towel central fold",amber,main,width=1.14)
        towel("Wet towel front fold",amber,main,angle=.13,width=.78,radius=.835)
        splits = []
        for j in range(4):
            obj = towel("Redistributed equal cloth witness",amber,rotor,angle=j*tau/4,
                        width=.36,radius=.955)
            splits.append(obj)
        door = group("Door hinge",(-1.22,-1.015,0),body)
        if complete:
            y = -.93
            box("Control fascia",(0,y,1.57),(3.07,.20,.58),white,body,.075)
            box("Black display",(.79,y-.123,1.58),(.97,.050,.19),acrylic,body,.035)
            for j in range(5):
                box("Machine status display",(.50+.13*j,y-.152,1.58),(.062,.016,.028),
                    green,body,.008)
            ring("Program knob",.16,.001,y-.25,y-.06,steel,body).location = (0,0,1.59)
            box("Detergent drawer",(-.91,y-.078,1.59),(.80,.084,.22),white,body,.04)
            for side in (-1,1):
                box("Enamel side column",(side*1.395,y,-.055),(.283,.19,2.81),white,body,.062)
                for corner in (-1,1):
                    box("Enamel fascia corner",(side*1.18,y,corner*1.16),
                        (.55,.175,.59),white,body,.05)
                box("Side cabinet", (side*1.485,.19,.045),(.17,2.32,3.50),white,body,.052)
            box("Cabinet top",(0,.20,1.855),(3.04,2.18,.17),white,body,.034)
            box("Bottom cabinet",(0,-.88,-1.54),(3.08,.25,.59),white,body,.07)
            ring("Front enamel face",1.44,1.23,-1.026,-.82,white,body,segments=80)
            ring("Rubber bellows",1.25,1.17,-1.056,-.92,graphite,body)
            porthole=ring("Door outer chrome",1.245,1.11,-.16,.013,steel,door)
            porthole.location.x=1.22
            trim=ring("Door inner seal",1.12,1.06,-.14,.04,graphite,door)
            trim.location.x=1.22
            box("Door handle",(2.381,-.159,.0),(.15,.106,.26),white,door)
        if index==1:
            ring("Clock face outline",1.35,1.32,-1.035,-.99,blue,body)
            for j in range(12):
                angle=j*tau/12
                tick=box("Clock tick",(1.34*sin(angle),-1.058,1.34*cos(angle)),
                         (.032,.021,.109 if j%3==0 else .052),white,body,.007)
                tick.rotation_euler.y=angle
        hangers, dampers = [], []
        if index==2:
            for side in (-1,1):
                post=(side*1.61,.05,1.58)
                box("Suspension mount",post,(.25,.25,.17),white,body,.03)
                obj,knots=cable("Tension spring",steel,.031,[post]*75,body)
                hangers.append((post,side,knots))
                bottom = Vector((side*1.38,.06,-1.63))
                box("Damper foot",bottom,(.28,.23,.17),white,body)
                cylinder = box("Damper housing",bottom,(.19,.19,1),graphite,body,.025)
                rod = box("Damper rod",bottom,(.10,.10,1),steel,body,.018)
                dampers.append((bottom,side,cylinder,rod))
        gauge = None
        if test:
            box("Force gauge baseline",(0,-1.06,-1.54),(2.42,.105,.09),graphite,body)
            for j in range(5):
                box("Force scale tick",(-1.22+j*.61,-1.16,-1.52),
                    (.022,.052,.16),white,body,.004)
            gauge=box("Measured force graphic",(-1.20,-1.18,-1.63),(1,.091,.14),load,body,.012)
        if index==2:
            gauge=box("Rotating force direction",(0,-1.23,0),(.10,.08,.65),load,rotor,.018)
            gauge.location.z=-.53
        assemblies.append((tub,rotor,main,splits,hangers,gauge,door,dampers))

    for loc in ((-1.75,1.75) if test else (0,)):
        fit(loc)
    views=[
        ((4.5,-10,4.8),(0,0,1.93),6.1), ((0,-10,2.22),(0,0,1.94),4.8),
        ((2.4,-10,4.05),(0,0,1.93),5.8), ((.05,-10,3.34),(0,0,1.91),8.25),
        ((.05,-10,3.34),(0,0,1.91),8.25), ((-.8,-10,3.94),(0,0,1.93),5.8),
        ((3.75,-10,4.3),(0,0,1.96),6.15), ((1.58,-10,3.60),(0,0,1.94),5.8),
    ]
    eye,focus,width=views[index]
    lens=bpy.data.cameras.new("Observation camera")
    lens.type,lens.ortho_scale="ORTHO",width
    camera=bpy.data.objects.new("Observation camera",lens)
    scene.collection.objects.link(camera)
    scene.camera=camera
    area(scene,"Window wash",(-4,-5,8),(0,0,2),960,(5.0,5.0),(1,.92,.83))
    area(scene,"Steel edge light",(3,3,7),(0,0,2),1200,(4.2,4.2),(.58,.78,1))
    area(scene,"Front face fill",(4,-6,4),(0,0,2),580,(4.2,4.2),(.85,.94,1))

    def pose(t):
        progress=clamp(t/4.2)
        for i,(tub,rotor,main,splits,hangers,gauge,door,dampers) in enumerate(assemblies):
            speed=1.10 if index==2 else .78
            if index==3:
                speed=.53*(i+1)
            if index in (0,5):
                phase=min(t,1.2)
                theta=phase*1.15*tau-.62*phase*phase*tau/2
                theta+=max(t-1.2,0)*.27*tau
            elif index==6:
                theta=0
            elif index==7:
                theta=tau*(.14*t+.24*t*t)
            else:
                theta=tau*speed*t
            spread=(index==4 and i==1) or index==7 or (index==5 and progress>.73)
            for towel_part in splits:
                towel_part.hide_render=not spread
            main.hide_render=spread
            rotor.rotation_euler.y=theta
            main.location=(0,0,0)
            if index in (0,5) and t>1.35:
                fall=clamp((t-1.35)/.96)
                rest=Vector((0,0,-.91))
                beneath=rest.copy()
                beneath.rotate(rotor.rotation_euler)
                shift=(rest-beneath)*sin(pi*fall)
                shift.rotate(rotor.rotation_euler.to_quaternion().inverted())
                main.location=shift
            amplitude=(.125 if index==2 else .074)*min(1,t+.12) if not spread and index!=6 else 0
            if index in (0,5):
                amplitude*=1-.9*clamp(t/1.4)
            tub.location=(-amplitude*sin(theta),0,-amplitude*cos(theta))
            for bottom,side,cylinder,rod in dampers:
                top=Vector((side*.79,.06,-.89))+tub.location
                axis=top-bottom
                for item,extent,start in ((cylinder,.66,0),(rod,.55,.45)):
                    item.location=bottom+axis*(start+extent/2)
                    item.scale.z=axis.length*extent
                    item.rotation_euler=axis.to_track_quat("Z","Y").to_euler()
            for post,side,knots in hangers:
                endpoint=Vector((side*.97,.05,.72))+tub.location
                start=Vector(post)
                axis=endpoint-start
                radial=Vector((axis.z,0,-axis.x)).normalized()
                for j,knot in enumerate(knots):
                    fraction=j/(len(knots)-1)
                    angle=fraction*18*pi
                    point=start+axis*fraction+radial*.078*cos(angle)+Vector((0,.078*sin(angle),0))
                    knot.co=(*point,1)
            if test:
                level=(.25*(i+1)**2 if index==3 else (0.72 if i==0 else 0.06))
                length=max(.018,2.42*level*min(1,t/.85))
                gauge.scale.x=length
                gauge.location.x=-1.21+length/2
            if index==6:
                door.rotation_euler.z=-1.18*clamp((t-.5)/1.25)
        camera.location=Vector(eye)+Vector((.14,-.06,.13))*progress
        camera.rotation_euler=(Vector(focus)-camera.location).to_track_quat("-Z","Y").to_euler()
        scene["progress"]=progress
    return scene,pose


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
        if check_mechanics(scene,pose,count,lambda _: {"progress":scene["progress"]},model=lambda _:None):
            return
    scene.render.resolution_percentage=42 if args.preview else 100
    scene.eevee.taa_render_samples=3 if args.preview else 6
    folder=args.directory/f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    rendered={}
    for frame in range(0,count,4 if args.preview else 1):
        result=folder/f"{frame:05d}.jpg"
        # Maintain ongoing rotation at its natural animation rate.
        phase=frame if args.shot!=6 else min(frame,127)
        if not result.exists():
            if phase in rendered:
                result.hardlink_to(rendered[phase])
            else:
                pose(phase/30)
                scene.render.filepath=str(result)
                bpy.ops.render.render(write_still=True)
        rendered[phase]=result


if __name__=="__main__":
    main()
