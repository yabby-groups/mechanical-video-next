"""Original workshop glass cutter and enlarged fracture cross sections."""
import argparse
import json
from math import pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "blender"), str(HERE.parents[1])]
from cinematic import area, render_settings, studio_world, surface

RADIUS = .235
TOP = 1.0
DEPTH = .36
RUN = 2.24


def smooth(value):
    t = min(1., max(0., value))
    return t*t*(3-2*t)


def mesh(name, verts, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    item = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(item)
    item.data.materials.append(material)
    return item


def box(name, center, size, material, parent=None, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1)
    item = bpy.context.object
    item.name, item.parent, item.location = name, parent, center
    for vertex in item.data.vertices:
        for i, length in enumerate(size):
            vertex.co[i] *= length
    item.data.materials.append(material)
    if bevel:
        modifier = item.modifiers.new("Machined edge", "BEVEL")
        modifier.width, modifier.segments = bevel, 3
        item.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return item


def cylinder(name, point, radius, depth, material, parent, direction=(1,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=radius, depth=depth)
    item = bpy.context.object
    item.name, item.parent, item.location = name, parent, point
    item.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()
    item.data.materials.append(material)
    for face in item.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return item


def empty(name, parent=None):
    obj = bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def bar(name, a, b, thickness, material, parent=None):
    axis = Vector(b)-Vector(a)
    item = box(name,(Vector(a)+Vector(b))/2,(thickness,thickness,axis.length),material,parent,.012)
    item.rotation_euler = axis.to_track_quat("Z","Y").to_euler()
    return item


def cutter(steel, orange, rubber):
    body = empty("Cutter carriage")
    rotor = empty("Wheel rotor",body)
    # Matching dual cone flanks share a narrow central rim.
    for side in (-1,1):
        bpy.ops.mesh.primitive_cone_add(vertices=72,radius1=RADIUS-.044,
                                        radius2=RADIUS,depth=.050)
        part = bpy.context.object
        part.name = "Carbide bevel"
        part.parent = rotor
        part.location = (side*.025,0,0)
        part.rotation_euler.y = -side*pi/2
        part.data.materials.append(steel)
        for face in part.data.polygons:
            face.use_smooth = len(face.vertices)==4
        box("Wheel inspection mark",(side*.051,0,.125),(.008,.035,.087),
                     rubber,rotor,.004)
    cylinder("Captured wheel pin",(0,0,0),.058,.324,steel,body)
    for side in (-1,1):
        box("Head fork",(side*.117,.035,.157),(.087,.285,.424),steel,body,.035)
    box("Cutter head",(0,.096,.365),(.32,.33,.18),steel,body,.041)
    bar("Metal neck",(0,.09,.37),(0,.39,.79),.19,steel,body)
    grip_a, grip_b = Vector((0,.35,.74)),Vector((0,1.40,2.08))
    axis = grip_b-grip_a
    grip = cylinder("Burnt orange grip",(grip_a+grip_b)/2,.167,axis.length,orange,body,axis)
    bevel = grip.modifiers.new("Grip shoulder", "BEVEL")
    bevel.width, bevel.segments = .06,4
    for i in range(6):
        cylinder("Grip collar",grip_a+axis*(.14+i*.052),.173,.036,rubber,body,axis)
    return body,rotor


def panel(name, side, origin, halfwidth, halfspan, depth, glass, edge):
    # A single cross-section profile extruded along the score direction.
    levels, columns = 24, 22
    profile = [(i/columns,0.) for i in range(columns+1)]
    profile += [(1.,i/levels) for i in range(1,levels+1)]
    profile += [(i/columns,1.) for i in range(columns-1,-1,-1)]
    profile += [(0.,i/levels) for i in range(levels-1,0,-1)]
    size = len(profile)
    faces = [(i,(i+1)%size,(i+1)%size+size,i+size) for i in range(size)]
    faces += [tuple(reversed(range(size))),tuple(range(size,2*size))]
    if side < 0:
        faces = [tuple(reversed(face)) for face in faces]
    obj = mesh(name,[(0,0,0)]*(2*size),faces,glass)
    obj.data.materials.append(edge)
    for face in obj.data.polygons:
        u,v=profile[face.index%size]
        face.material_index = int(face.index>=size or u==1 or u==0 and v>0 and v<1)

    def shape(bend, tip, opening, shift=0., slope=0.):
        for j in range(2):
            for i,(u,v) in enumerate(profile):
                x=halfwidth*u
                z=-depth*v
                # Outer top fibers stretch. Only the region above the advancing
                # tip has a gap at the center until breakthrough.
                local_gap = opening * max(0.,1-v/max(.001,tip))
                x += local_gap*(1-u)**4 + bend*x*(.5-v)*.46 + shift
                z -= bend*u*u + slope*u
                obj.data.vertices[j*size+i].co = (origin[0]+side*x,
                                                   origin[1]+(2*j-1)*halfspan,
                                                   origin[2]+z)
        obj.data.update()
    return shape


def label(scene, camera, words, x, y, material, size=.154):
    data = bpy.data.curves.new(words,"FONT")
    font_path = "/System/Library/Fonts/Hiragino Sans GB.ttc"
    data.font = bpy.data.fonts.get("Hiragino Sans GB.ttc") or bpy.data.fonts.load(font_path)
    data.body, data.size, data.align_x = words,size,"CENTER"
    item = bpy.data.objects.new(words,data)
    scene.collection.objects.link(item)
    item.parent = camera
    item.location = (x,y,-3.0)
    data.materials.append(material)
    return item


def arrow(name, point, direction, material):
    group = empty(name)
    group.location = point
    box("Force shaft",(-.20,0,0),(.42,.044,.042),material,group,.01)
    tip=mesh("Force head",[(.13,0,0),(-.046,-.083,0),(-.046,.083,0),
                           (.13,0,-.04),(-.046,-.083,-.04),(-.046,.083,-.04)],
             [(0,1,2),(5,4,3),(0,3,4,1),(0,2,5,3),(1,4,5,2)],material)
    tip.parent=group
    group.rotation_euler.z = 0 if direction>0 else pi
    return group


def build(index,count):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    render_settings(scene,"BLENDER_EEVEE",1920,1080,6)
    studio_world(scene,(.43,.56,.68),.56)
    steel = surface("Honed carbide and machined steel",(.43,.53,.59),.77,.27)
    orange = surface("Tool grip",(.76,.19,.032),.22,.33)
    rubber = surface("Charcoal grip ferrule",(.037,.046,.06),.16,.46)
    table = surface("Indigo work mat",(.064,.092,.132),.10,.43)
    glass = surface("Cyan slab - explanatory surface",(.24,.67,.73),.25,.19)
    edge = surface("Dense teal glass edge",(.036,.33,.41),.26,.29)
    scar = surface("Warm fracture tracer",(.99,.29,.038),.11,.3)
    warm = surface("Outward tensile arrows",(.98,.21,.034),.11,.33)
    cold = surface("Inward compression arrows",(.07,.55,1.),.13,.31)
    white = surface("Ivory type",(.88,.95,.99),0,.45)
    for mat in (white,scar,warm,cold):
        shader=mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value=mat.diffuse_color
        shader.inputs["Emission Strength"].default_value=.57 if mat==white else .27
    box("Workshop floor",(0,0,-.27),(200,200,.4),table,bevel=0)
    area(scene,"Long shop window",(-4,-3,7),(0,0,1),1570,(3.2,6),(1,.88,.72))
    area(scene,"Rim strip",(3.8,2.5,5),(0,0,1),2100,(1.3,5.1),(.52,.87,1))
    area(scene,"Face wash",(3,-5,4),(0,0,1),1050,(5.5,5),(.72,.85,1))

    comparison=index==3
    trace=index==2
    inspect=index==1
    wide=index in (0,6,7)
    bending=index in (4,5)
    span=RUN if wide or trace else .68
    width=2.50 if wide else 1.72
    depth=.15 if wide else DEPTH
    lens=bpy.data.cameras.new("Orthographic camera")
    lens.type="ORTHO"
    camera=bpy.data.objects.new("Camera",lens)
    scene.collection.objects.link(camera)
    scene.camera=camera
    if comparison:
        eye,focus,scale=(.0,-9,4.2),(0,0,1.0),8.4
    elif inspect:
        eye,focus,scale=(5.9,-5.4,4.0),(0,.31,1.77),3.8
    elif trace:
        eye,focus,scale=(7,-3.3,4.15),(0,-.06,1.13),5.7
    elif bending:
        eye,focus,scale=(1.30,-8,.0),(0,0,.80),4.18
    else:
        eye,focus,scale=(4.8,-6.1,7.1),(0,0,.87),7.30
    lens.ortho_scale=scale
    camera.location=eye
    camera.rotation_euler=(Vector(focus)-camera.location).to_track_quat("-Z","Y").to_euler()

    pieces=[]
    offsets=(-2.05,2.05) if comparison else (0.,)
    for i,x in enumerate(offsets):
        sides=(-1,) if trace else (-1,1)
        for side in sides:
            shape=panel(f"Pane {i} side {side}",side,(x,0,TOP),width,span,depth,glass,edge)
            pieces.append((i,side,shape))
    if wide:
        box("Padded bench",(0,0,.30),(6.10,5.15,.58),rubber,bevel=.085)
        cylinder("Bench fulcrum",(0,0,.72),.13,4.52,steel,None,(0,1,0))
    if bending:
        cylinder("Rounded support",(0,0,.47),.17,1.55,steel,None,(0,1,0))
    if wide or inspect or trace:
        body,rotor=cutter(steel,orange,rubber)
    if inspect:
        for item in scene.objects:
            if item.name.startswith("Pane "):
                item.hide_render=True
    track=box("Surface score",(0,0,TOP+.006),(.023,1,.012),scar,bevel=0)
    track.hide_render = not (wide or trace)
    if trace:
        section=box("Under-surface initial crack",(.007,0,TOP-.038),(.018,1,.077),scar,bevel=0)
        label(scene,camera,"纵向剖面 · 裂纹放大",-1.49,1.29,white)
    if inspect:
        label(scene,camera,"硬质刀轮",-.94,.76,white,.155)
    if comparison or bending:
        for i,x in enumerate(offsets):
            name=("向内压","向外拉")[i] if comparison else "划线一侧受拉"
            heading_y=1.40 if comparison else .83
            label(scene,camera,name,x,heading_y,white,.23 if comparison else .135)
        arrows=[]
        for i,x in enumerate(offsets):
            for side in (-1,1):
                force=arrow("Surface force",(x+side*.8,-.27,1.24),
                            side if i or bending else -side,warm if i or bending else cold)
                arrows.append((i,side,force))
    if index in (0,6,7):
        heading = {0:"玻璃刀",6:"划线  →  弯曲",7:"普通可划切平板玻璃"}[index]
        label(scene,camera,heading,0,1.62,white,.211)

    def pose(seconds):
        progress=min(1.,seconds*30/max(1,count-1))
        score=0.
        bend=0.
        tip=.22
        pull=0.
        split=0.
        if wide:
            score=smooth((progress-.04)/(.15 if index==0 else .36))
            lifted=smooth((progress-(.19 if index==0 else .40))/.026)
            if index==7:
                score=1
                lifted=1
            start={0:.245,6:.57,7:-.55}[index]
            bend=.24*smooth((progress-start)/.17)
            tip=.22+.78*smooth((progress-start-.09)/.12)
            split=smooth((progress-start-.22)/.22)
            pull=.037*smooth((progress-start)/.16)
            body.location=(0,-RUN+2*RUN*score,TOP+RADIUS+lifted*.36)
            body.hide_render=False
            for child in body.children_recursive:
                child.hide_render=score>=.999 and (index==7 or progress>({0:.215,6:.48}.get(index,1)))
            rotor.rotation_euler.x=-2*RUN*score/RADIUS
        elif inspect:
            body.location=(0,-.11+progress*.27,TOP+RADIUS+.18)
            rotor.rotation_euler.x=-2*pi*progress
        elif trace:
            score=smooth((progress-.08)/.63)
            body.location=(0,-RUN+2*RUN*score,TOP+RADIUS+.31*smooth((progress-.80)/.16))
            rotor.rotation_euler.x=-2*RUN*score/RADIUS
        elif comparison:
            pull=.13*smooth((progress-.23)/.34)
            tip=.43
        elif bending:
            bend=.30*smooth((progress-.09)/.55) if index==4 else .30
            pull=.052*smooth((progress-.13)/.50) if index==4 else .052
            tip=(.22+.78*smooth((progress-.19)/.32)) if index==5 else .22
            split=smooth((progress-.54)/.36) if index==5 else 0.

        if wide or trace:
            track.location.y=-RUN+RUN*score
            track.location.z=TOP+.006
            track.scale.y=max(.001,2*RUN*score)
            track.hide_render=score<=0 or split>0 or bend>.02 or index==7
        if trace:
            section.location.y=track.location.y
            section.scale.y=track.scale.y
            section.hide_render=track.hide_render
        for i,side,shape in pieces:
            gap=(max(.004,.018-pull) if i==0 else .018+pull) if comparison else pull
            shape(bend,tip,gap,.41*split,.11*split*(1 if side==1 else .35))
        if comparison or bending:
            for i,side,force in arrows:
                force.location.x=offsets[i]+side*(.77+(.50*pull if i or bending else -.85*pull))
                force.hide_render=index==5 and split>.12
                for child in force.children:
                    child.hide_render=force.hide_render
        scene["depth_ratio"]=tip
        scene["score_fraction"]=score
        scene["bend_drop"]=bend
        scene["released"]=split
    return scene,pose


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    scene,pose=build(args.shot,count)
    if "check_mechanics" in globals():
        if check_mechanics(scene,pose,count,lambda _: {},model=lambda _:None):
            return
    scene.render.resolution_percentage=42 if args.preview else 100
    scene.eevee.taa_render_samples=3 if args.preview else 6
    folder=args.directory/f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    rendered={}
    for frame in range(0,count,4 if args.preview else 1):
        result=folder/f"{frame:05d}.jpg"
        progress=frame/max(1,count-1)
        hold = ((args.shot in (0,5,6) and progress>=.96)
                or (args.shot==3 and progress>=.60)
                or (args.shot==4 and progress>=.69)
                or args.shot==7)
        key="hold" if hold else frame
        if not result.exists():
            if key in rendered:
                result.hardlink_to(rendered[key])
            else:
                pose(frame/30)
                scene.render.filepath=str(result)
                bpy.ops.render.render(write_still=True)
        rendered[key]=result


if __name__=="__main__":
    main()
