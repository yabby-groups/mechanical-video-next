"""Original 3D teaching cutaway of a single-pole thermal-magnetic breaker."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from cinematic import area, render_settings, studio_world, surface

CONTACT = Vector((0.28, -0.36, -0.74))
VIEWS = {
    "opening": ((-12,-3.8,3), (-.3,0,.2), 7.0),
    "latch": ((-2,-12,2), (-.51,0,.26), 5.8),
    "bimetal": ((-1.7,-12,1.1), (.57,0,-.29), 5.5),
    "thermal": ((-.7,-13,1.3), (-.36,0,-.10), 5.7),
    "magnet": ((-.7,-13,1.3), (-.36,0,-.10), 5.7),
    "arc": ((-1,-10,.3), (-.25,0,-1.16), 3.7),
    "result": ((-5,-12,3), (-.18,0,.13), 6.25),
}


def clamp(x):
    return max(0., min(1., x))


def ease(x):
    x = clamp(x)
    return x*x*(3-2*x)


def box(name, point, size, material, parent=None, bevel=.035):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    ob.name, ob.parent, ob.location, ob.dimensions = name, parent, point, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(material)
    if bevel:
        mod = ob.modifiers.new("Edge rounds", "BEVEL")
        mod.width, mod.segments = bevel, 3
        ob.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return ob


def pivot(name, point, parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    ob.parent, ob.location = parent, point
    return ob


def rod(name, start, end, radius, material, parent=None):
    start, end = Vector(start), Vector(end)
    delta = end-start
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=delta.length)
    ob = bpy.context.object
    ob.name, ob.parent, ob.location = name, parent, (start+end)/2
    ob.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    ob.data.materials.append(material)
    for polygon in ob.data.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
    return ob


def path(name, points, radius, material, parent=None):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", radius, 2
    spline = data.splines.new("POLY")
    spline.points.add(len(points)-1)
    for dest, point in zip(spline.points, points):
        dest.co = (*point, 1)
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    data.materials.append(material)
    return ob


def profile(name, outline, y0, y1, material):
    size = len(outline)
    vertices = [(x,y,z) for y in (y0,y1) for x,z in outline]
    faces = [tuple(reversed(range(size))), tuple(range(size,2*size))]
    faces += [(i, (i+1)%size, (i+1)%size+size, i+size) for i in range(size)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    mesh.materials.append(material)
    polish = ob.modifiers.new("Molded edges", "BEVEL")
    polish.width, polish.segments = .045, 3
    ob.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return ob


def helix(axis, begin, length, pitch_count, radius):
    return [tuple(Vector(begin) + axis * (length*k/160)
                  + Vector((0,cos(tau*pitch_count*k/160),sin(tau*pitch_count*k/160))) * radius)
            for k in range(161)]


def bimetal(mat):
    layers = []
    for index, material in enumerate((mat["silver"],mat["hot"])):
        vertices = [(0,0,0)] * 88
        faces = [(0,3,2,1), (84,85,86,87)]
        for row in range(21):
            for i in range(4):
                faces.append((4*row+i,4*row+(i+1)%4,4*row+4+(i+1)%4,4*row+4+i))
        mesh = bpy.data.meshes.new(f"Metal layer {index}")
        mesh.from_pydata(vertices, [], faces)
        ob = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.collection.objects.link(ob)
        mesh.materials.append(material)
        layers.append(ob)
    return layers


def heater_pose(layers, bend):
    for index, ob in enumerate(layers):
        for row in range(22):
            u = row / 21
            x, z = .85 - bend*u*u, -1.56 + 2.49*u
            normal = Vector((2.49,0,2*bend*u)).normalized()
            for corner, (width, depth) in enumerate(((0,-.48),(.057,-.48),(.057,-.22),(0,-.22))):
                point = Vector((x,depth,z)) + normal * (width - .057 + index * .057)
                ob.data.vertices[row*4+corner].co = point
        ob.data.update()


def face_mark(text, point, size, material):
    data = bpy.data.curves.new(text, "FONT")
    data.body, data.size, data.align_x = text, size, "CENTER"
    data.materials.append(material)
    mark = bpy.data.objects.new(text, data)
    bpy.context.collection.objects.link(mark)
    mark.location = point
    mark.rotation_euler = Matrix(((0,0,-1),(-1,0,0),(0,1,0))).to_euler()


def enclosure(mat, clean, installed):
    shape = [(1.26,-2.02),(-.95,-2.02),(-.95,-1.02),(-1.53,-.88),
             (-1.53,1.03),(-.96,1.16),(-.96,2.19),(1.26,2.19)]
    profile("Molded back", shape, .19, .63, mat["shell"])
    profile("Bottom shell", [(1.26,-2.02),(-.95,-2.02),(-.95,-1.77),(1.26,-1.77)],
            -.59,.27,mat["shell"])
    profile("Top shell", [(1.26,1.93),(-.96,1.93),(-.96,2.19),(1.26,2.19)],
            -.59,.27,mat["shell"])
    box("Rail-side spine",(1.22,-.03,.1),(.17,1.2,4.15),mat["shell"])
    for z in (-1.87,2.00):
        box("Terminal cage",(-.65,-.23,z),(.42,.70,.25),mat["iron"])
        rod("Terminal screw",(-.88,-.27,z),(-.71,-.27,z),.106,mat["silver"])
        box("Screw slot",(-.887,-.27,z),(.015,.135,.025),mat["dark"],bevel=.004)
    lever = pivot("Toggle",(-1.33,-.34,.60))
    box("Toggle grip",(-.30,0,.14),(.49,.64,.25),mat["knob"],lever)
    box("Toggle grip rib",(-.48,0,.15),(.09,.65,.275),mat["shell"],lever)
    if clean:
        profile("Cover",shape,-.59,.19,mat["shell"])
        box("Toggle recess",(-1.55,-.04,.62),(.08,1.05,.87),mat["dark"])
        box("Red face stripe",(-1.59,-.055,1.12),(.02,.95,.095),mat["red"])
        box("Contact flag bezel",(-1.59,-.03,-.35),(.02,.55,.215),mat["dark"])
        face_mark("C16",(-1.58,-.09,-.74),.22,mat["knob"])
        flag = box("Contact indicator",(-1.607,-.03,-.35),(.015,.40,.135),mat["red"])
    else:
        flag = None
    if installed:
        box("Cabinet back",(1.83,0,.24),(.3,10.4,5.85),mat["cabinet"])
        for z in (-.55,.85):
            box("DIN rail flange",(1.59,0,z),(.15,9.1,.17),mat["silver"])
        for y in (1.28,2.55,-1.34,-2.61):
            profile("Adjacent module",shape,y-.51,y+.51,mat["cabinet_module"])
            box("Adjacent handle",(-1.66,y,.78),(.38,.62,.25),mat["dark"])
        for k,y in enumerate((-.3,1.26,-1.35)):
            path("Insulated lead", [(-.66,y,2.15),(-.64,y,2.6),(-.21,y,2.99),(1.1,y,3.05)],
                 .074,mat["red"] if k==0 else mat["dark"])
    return lever, flag


def contacts(mat):
    anchor = Vector((-.36,-.36,-.04))
    arm = pivot("Moving contact pivot",anchor)
    rod("Contact arm",(0,0,0),CONTACT-anchor,.119,mat["copper"],arm)
    box("Moving contact face",CONTACT-anchor+Vector((0,0,.060)),(.28,.27,.12),mat["silver"],arm,.018)
    box("Fixed contact face",CONTACT+Vector((0,0,-.06)),(.29,.28,.12),mat["silver"],bevel=.018)
    box("Fixed contact strap",(.55,-.35,-.89),(.69,.27,.159),mat["copper"])
    rod("Spring crank",(0,0,0),(-.33,0,.16),.062,mat["iron"],arm)
    rod("Moving spring eye",(-.33,.035,.16),(-.33,-.212,.16),.047,mat["iron"],arm)
    rod("Arm pin",(-.36,.24,-.04),(-.36,-.62,-.04),.107,mat["iron"])
    latch = pivot("Trip lever",(-.10,-.36,.71))
    box("Trip lever web",(.05,0,0),(1.17,.23,.25),mat["amber"],latch)
    box("Thermal receiving tab",(.57,0,.22),(.22,.23,.25),mat["amber"],latch)
    box("Magnetic receiving tab",(-.47,0,-.28),(.23,.22,.175),mat["amber"],latch)
    box("Pawl finger",(-.19,0,-.53),(.16,.23,.96),mat["amber"],latch)
    box("Arm catch",(.02,0,.066),(.25,.23,.16),mat["iron"],arm)
    rod("Trip pin",(-.1,.09,.71),(-.1,-.59,.71),.073,mat["iron"])
    spring = path("Opening spring",[(0,0,0)]*163,.020,mat["silver"])
    rod("Spring anchor",(-1.14,.08,-.37),(-1.14,-.58,-.37),.067,mat["iron"])
    return arm, latch, spring


def solenoid(mat):
    axis = Vector((1,0,0))
    a = (-1.38,-.37,.43)
    path("Solenoid winding",helix(axis,a,.47,8,.162),.032,mat["copper"])
    for x in (-1.42,-.87):
        rod("Coil flange",(x-.05,-.37,.43),(x+.05,-.37,.43),.191,mat["iron"])
    plunger = pivot("Plunger",(-1.24,-.37,.43))
    rod("Armature",(0,0,0),(.36,0,0),.092,mat["silver"],plunger)
    rod("Plunger nose",(.36,0,0),(.48,0,0),.059,mat["silver"],plunger)
    return plunger


def chute(mat):
    for i in range(7):
        z=-.94-i*.113
        box("Arc splitter plate",(-.40,-.34,z),(.71,.52,.052),mat["silver"],bevel=.010)
    box("Arc chute cheek",(-.805,-.34,-1.28),(.08,.64,.9),mat["insulator"])
    box("Arc chute back",(-.41,-.015,-1.28),(.77,.08,.90),mat["insulator"])
    path("Lower arc runner",[(.28,-.36,-.78),(.12,-.36,-.86),(-.05,-.36,-1.64),(-.68,-.36,-1.72)],
         .031,mat["copper"])
    path("Upper arc runner",[(-.55,-.36,-.54),(-.68,-.36,-.72),(-.48,-.36,-.89)],
         .031,mat["copper"])
    long_arc = path("Contact gap arc",[(0,0,0)]*11,.019,mat["arc"])
    short_arcs = [None] * 6
    for i in range(6):
        x = -.31 - .052*i
        z = -.967 - i*.113
        short_arcs[i] = path("Arc segment",[(x,-.39,z),(x-.022,-.41,z-.032),(x+.018,-.41,z-.060)],
                             .021,mat["arc"])
    return long_arc, short_arcs


def build(spec):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    render_settings(scene,"BLENDER_EEVEE",1920,1080,8)
    studio_world(scene,(.11,.17,.23),.46)
    mat = {
        "shell":surface("Porcelain-gray molded plastic",(.63,.67,.67),.02,.31),
        "cabinet":surface("Slate powder coat",(.16,.20,.23),.23,.42),
        "cabinet_module":surface("Matte light mineral plastic",(.34,.38,.40),.02,.46),
        "knob":surface("Charcoal switch grip",(.025,.042,.052),.04,.3),
        "dark":surface("Molded recess",(.012,.020,.026),.09,.4),
        "copper":surface("Copper conductors",(.60,.25,.10),.61,.27),
        "hot":surface("Warm bimetal layer",(.85,.36,.09),.4,.29),
        "silver":surface("Machined steel and contact alloy",(.48,.60,.67),.74,.25),
        "iron":surface("Blackened steel",(.11,.17,.22),.53,.31),
        "amber":surface("Amber trip lever",(.96,.52,.05),.18,.28),
        "red":surface("Red indication",(.79,.083,.047),.06,.27),
        "reference":surface("Cool reference line",(.02,.35,.40),.05,.30),
        "green":surface("Green indication",(.055,.56,.29),.05,.29),
        "insulator":surface("Dark ceramic",(.07,.075,.081),.03,.44),
        "arc":surface("Luminous arc",(.18,.67,1.),.0,.22),
    }
    chip = mat["arc"].node_tree.nodes.get("Principled BSDF")
    chip.inputs["Emission Color"].default_value = (.17,.58,1.,1.)
    chip.inputs["Emission Strength"].default_value = 4.
    kind=spec["id"]
    clean=kind in {"opening","result"}
    lever, flag=enclosure(mat,clean,kind=="opening")
    exterior_objects=set(bpy.context.scene.objects)
    arm,latch,spring=contacts(mat)
    layers=bimetal(mat)
    plunger=solenoid(mat)
    long_arc,short_arcs=chute(mat)
    rod("Bimetal anchor",(.85,-.34,-1.72),(.85,-.34,-1.52),.12,mat["copper"])
    if clean:
        for ob in set(bpy.context.scene.objects)-exterior_objects:
            ob.hide_render=True
    if kind=="bimetal":
        # Isolate the same two-layer strip and place the cold reference just behind it.
        for ob in set(bpy.context.scene.objects)-set(layers):
            ob.hide_render=True
        bpy.data.objects["Bimetal anchor"].hide_render=False
        for i in range(12):
            z=-1.40+i*.208
            rod("Cold reference",(.948,-.42,z),(.948,-.42,z+.104),.019,mat["reference"])
    box("Cabinet floor" if clean else "Workbench", (0,0,-2.24),(42,42,.18),mat["cabinet"])
    area(scene,"Large warm key",(-4,-6,8),(0,0,0),680,(5.0,4.2),(1,.88,.73))
    area(scene,"Cool side fill",(5,-4,3),(0,0,0),610,(4.0,3.5),(.63,.79,1))
    area(scene,"Top rim",(2,4,6),(0,0,0),900,(3.2,2.8),(.65,.81,1))
    area(scene,"Front detail",(-.4,-7,.1),(0,0,-.6),190,(2.8,2.2))
    point,target,scale=VIEWS[kind]
    camera_data=bpy.data.cameras.new("Product camera")
    camera=bpy.data.objects.new("Product camera",camera_data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera_data.type="ORTHO"
    begin,trigger,end=spec["timing"]

    def pose(time):
        close=ease((time-begin)/max(trigger-begin,.05))
        if kind=="latch":
            opened=1-close
        elif kind in {"opening","thermal","magnet","arc"}:
            opened=ease((time-trigger)/.30)
        elif kind=="result":
            opened=1.
        else:
            opened=0.
        # The thermal input creeps and the armature reaches the other lug quickly.
        thermal_phase=ease((time-begin)/max(trigger-begin,.05))
        bend=0.
        released=0.
        press=0.
        if kind=="thermal":
            approach=clamp(thermal_phase/.88)
            released=ease((time-(trigger-.09))/.19)
            # The free end approaches the lug, then drives it as both travel left.
            angle=-.37*released
            tab_right=-.10+.68*cos(angle)+.345*sin(angle)
            bend=(.793-tab_right)*approach
        elif kind=="magnet":
            advance=ease((time-(trigger-.23))/.14)
            released=ease((time-(trigger-.09))/.18)
            angle=-.37*released
            tab_left=-.10-.585*cos(angle)-.368*sin(angle)
            press=(tab_left+.76)*advance
        elif kind in {"arc","opening"}:
            released=ease((time-(trigger-.08))/.18)

        if kind=="bimetal":
            bend=.21*ease((time-begin)/max(end-begin,.05))
        arm.rotation_euler.y=-.89*opened
        lever.rotation_euler.y=-.80*opened
        latch.rotation_euler.y=-.37*released
        plunger.location.x=-1.24+press
        heater_pose(layers,bend)
        anchor=Vector((-1.14,-.54,-.37))
        angle=arm.rotation_euler.y
        takeup=Vector((-.36-.33*cos(angle)+.16*sin(angle),-.54,-.04+.33*sin(angle)+.16*cos(angle)))
        delta=takeup-anchor
        axis=delta.normalized()
        perpendicular=Vector((-axis.z,0,axis.x))
        coils=[anchor+delta*(.10+.80*k/160)+Vector((0,1,0))*.086*cos(tau*8*k/160)
               +perpendicular*.086*sin(tau*8*k/160) for k in range(161)]
        for point_data,xyz in zip(spring.data.splines[0].points,[anchor,*coils,takeup]):
            point_data.co=(*xyz,1)
        if flag:
            flag.data.materials[0]=mat["green"] if opened>.53 else mat["red"]
        long_live=kind=="arc" and trigger+.05 <= time < trigger+5.0
        short_live=kind=="arc" and trigger+4.72 <= time < trigger+7.58
        long_arc.hide_render=not long_live
        if long_live:
            local=CONTACT-Vector((-.36,-.36,-.04))
            angle=arm.rotation_euler.y
            moving=Vector((-.36+cos(angle)*local.x+sin(angle)*local.z,
                           -.41,-.04-sin(angle)*local.x+cos(angle)*local.z))
            drift=ease((time-trigger-3.15)/1.72)
            low=CONTACT.lerp(Vector((-.06,-.41,-1.43)),drift)
            hi=moving.lerp(Vector((-.52,-.41,-.88)),drift)
            for k,dest in enumerate(long_arc.data.splines[0].points):
                u=k/10
                middle=low.lerp(hi,u)+Vector((.048*sin(k*7+time*45)*sin(u*pi),-.065*sin(u*pi),0))
                dest.co=(*middle,1)
        for i, arc in enumerate(short_arcs):
            arc.hide_render=not short_live or time>trigger+7.58-.075*i
        drift=ease((min(time,end)-begin)/max(end-begin,.05))
        camera.location=Vector(point)+Vector((.25,0,.16))*drift
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera_data.ortho_scale=scale*(1-.05*drift)
    return scene,pose


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    spec=json.loads((HERE/"visual-clock.json").read_text())[str(args.shot)]
    scene,pose=build(spec)
    pose(0.)
    bpy.context.view_layer.update()
    if "check_mechanics" in globals() and check_mechanics(
            scene,pose,count,lambda _: {},model=lambda _: None):
        return
    scene.render.resolution_percentage=38 if args.preview else 100
    scene.eevee.taa_render_samples=3 if args.preview else 8
    folder=args.directory/f"shot-{args.shot}"
    folder.mkdir(exist_ok=True,parents=True)
    begin,trigger,end=spec["timing"]
    # Keep movement sampled at native frames and reuse static holds.
    start=round(min(begin,trigger-.15)*30)
    stop=round(max(end,trigger+7.62 if spec["id"]=="arc" else trigger+.31)*30)
    rendered={}
    for frame in range(0,count,4 if args.preview else 1):
        out=folder/f"{frame:05d}.jpg"
        source=min(max(frame,start),stop)
        if not out.exists():
            if source in rendered:
                out.hardlink_to(rendered[source])
            else:
                pose(source/30)
                scene.render.filepath=str(out)
                bpy.ops.render.render(write_still=True)
        rendered[source]=out


if __name__=="__main__":
    main()
