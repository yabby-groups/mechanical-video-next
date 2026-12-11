"""Original sectioned nozzle and filler neck. Coordinates are illustrative."""
import argparse
import json
from math import cos, pi, sin, sqrt
from os import link
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, render_settings, studio_world, surface

PORT = Vector((3.14, -.14, -.92))
FUEL = [(-.86, 0, .37), (-.52, 0, .34), (-.26, 0, .39), (-.26, 0, .56),
        (.11, 0, .56), (.42, 0, .55), (1.7, 0, .55),
        (2.59, 0, .54), (2.86, 0, .37), (3.05, 0, -.03), (3.33, 0, -1.16)]
AIR = [PORT, (3.05,-.15,-.5), (2.9,-.15,.04), (2.67,-.15,.41),
       (1.32,-.15,.35), (.99,-.15,.25), (.66,-.15,.25), (.66,-.15,.48)]
BRANCH = [(.95,-.15,.25), (.92,-.16,.99), (.75,-.16,1.30), (.39,-.16,1.30)]
NECK = [(2.48,0,-.04), (2.76,0,-.47), (3.07,0,-1.33),
        (3.32,0,-1.90), (3.83,0,-2.17), (4.31,0,-2.17)]
TRIP = (.058, None, None, .23, 0, .62, .79)


def smooth(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def mesh(name, points, faces, material, root=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = root
    obj.data.materials.append(material)
    return obj


def bevel(obj, width, segments=3):
    mod = obj.modifiers.new("Rounded edges", 'BEVEL')
    mod.width, mod.segments = width, segments
    obj.modifiers.new("Corner normals", 'WEIGHTED_NORMAL')
    return obj


def cube(name, at, size, material, root=None, edge=.035):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location = name, root, at
    for v in obj.data.vertices:
        v.co = tuple(v.co[i]*size[i] for i in range(3))
    obj.data.materials.append(material)
    return bevel(obj, edge) if edge else obj


def profile(name, polygon, y, depth, material, root, edge=.06):
    n = len(polygon)
    points = [(x,side,z) for side in (y-depth/2,y+depth/2) for x,z in polygon]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return bevel(mesh(name,points,faces,material,root),edge)


def tube(name, points, outer, inner, material, root, *, section=False):
    points = list(map(Vector,points))
    steps = 20 if section else 32
    angles = [(pi if section else 2*pi)*i/steps for i in range(steps+1)]
    vertices = []
    for i, p in enumerate(points):
        direction = points[min(i+1,len(points)-1)] - points[max(i-1,0)]
        up = Vector((-direction.z,0,direction.x)).normalized()
        for radius in (outer, inner[i] if isinstance(inner, tuple) else inner):
            for a in angles:
                vertices.append(p + radius*(cos(a)*up+Vector((0,sin(a),0))))
    stride = steps+1
    faces = []
    for i in range(len(points)-1):
        a = 2*stride*i
        for layer in (0,stride):
            for j in range(steps):
                k = a+layer+j
                faces.append((k,k+1,k+1+2*stride,k+2*stride))
        if section:
            for j in (0,steps):
                k = a+j
                faces.append((k,k+stride,k+3*stride,k+2*stride))
    for i in (0, len(points)-1):
        a = 2*stride*i
        for j in range(steps):
            k = a+j
            faces.append((k,k+stride,k+stride+1,k+1))
    obj = mesh(name,vertices,faces,material,root)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def path(name, coords, thickness, material, root):
    data = bpy.data.curves.new(name,"CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", thickness, 2
    line = data.splines.new("POLY")
    line.points.add(len(coords)-1)
    for point, co in zip(line.points,coords):
        point.co = (*co,1)
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.parent = root
    data.materials.append(material)
    return obj


def disk(name, at, radius, depth, material, root, axis=(0,0,1)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=36,radius=radius,depth=depth)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location = name,root,at
    obj.rotation_euler = Vector(axis).to_track_quat('Z','Y').to_euler()
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices)==4
    return obj


def dot(name,radius,material,root):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=radius)
    o = bpy.context.object
    o.name,o.parent = name,root
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def highlight(name, color, strength):
    mat = surface(name,color,.12,.27)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (*color,1)
    shader.inputs["Emission Strength"].default_value = strength
    return mat


def palette():
    return dict(
        teal=surface("Petrol blue moulded rubber",(.012,.22,.225),.12,.35,grain=(24,24,24),bump=.01),
        black=surface("Graphite rubber",(.023,.032,.036),.12,.46),
        metal=surface("Brushed nozzle alloy",(.51,.63,.70),.79,.29,grain=(50,8,50),bump=.012),
        cut=surface("Sectioned housing",(.15,.235,.28),.63,.37),
        red=surface("Rolling elastomer diaphragm",(.59,.045,.021),.16,.32),
        copper=surface("Latch and fasteners",(.56,.35,.12),.72,.32),
        air=highlight("Air tracer",(.03,.64,.92),.56),
        gas=highlight("Fuel tracer",(.96,.35,.018),.48),
        rim=highlight("Fuel gloss",(.75,.30,.025),.18),
        liquid=surface("Amber liquid in filler",(.47,.13,.016),.30,.21),
        back=surface("Dark navy backdrop",(.025,.039,.055),.18,.52),
    )


def air_path(nodes, amount):
    nodes = list(map(Vector,nodes))
    lengths = [(end-start).length for start,end in zip(nodes,nodes[1:])]
    d = amount*sum(lengths)
    for i,length in enumerate(lengths):
        if d <= length:
            return nodes[i].lerp(nodes[i+1],d/length)
        d -= length
    return nodes[-1]


def liquid_tongue(material, root):
    shape = [(-.30,-.08),(-.23,-.16),(-.09,-.21),(.07,-.17),(.19,-.05),
             (.28,.11),(.18,.20),(.065,.14),(-.06,.09),(-.21,.06)]
    obj = profile("Local fuel at the aperture", shape, -.15, .27, material, root, .048)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def backed_up_fuel(liquid, top):
    slope = [(3.14,-.89),(3.07,-1.33),(3.32,-1.90),(3.83,-2.17),(4.31,-2.17)]
    for i, (x, z) in enumerate(slope):
        upper_x, upper_z = slope[max(0, i-1)]
        if z > top:
            z = top
        if i and upper_z > top >= slope[i][1]:
            x += (upper_x-x)*(top-slope[i][1])/(upper_z-slope[i][1])
        elif i == 0:
            x = 3.14 + min(1, (-.92-top)/.41)*(-.07)
        p = liquid.data.splines[0].points[i]
        p.co = (x,-.025,z,1)
        surface_width = .94 if i == 0 else .72
        p.radius = min(1, surface_width + max(0, top-slope[i][1])*3.4)


def nozzle(name, m, *, section, neck, early=False, offset=(0,0,0)):
    root = bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(root)
    root.location = offset
    shell = [(-1.20,.26),(-1.12,1.02),(-.62,1.21),(.14,1.28),(.66,1.16),
             (1.15,.90),(1.58,.70),(1.58,.34),(1.03,.14),(.42,.12),(.19,-.27),
             (-.16,-.35),(-.78,-.17)]
    if section:
        profile("Rear shell",shell,.24,.30,m["teal"],root)
        profile("Longitudinal section edge",shell,.01,.19,m["cut"],root)
        cube("Main gallery",(.23,.06,.53),(2.32,.12,.42),m["black"],root)
    else:
        profile("Grip and valve body",shell,0,.74,m["teal"],root,.15)
        profile("Inset grip", [(-1.02,.26),(-.95,.66),(-.56,.91),(-.12,.93),(-.22,.33),(-.55,.07)],-.36,.085,m["black"],root,.055)
        for i in range(4):
            path("Moulded grip ribs",[(-.85+i*.12,-.423,.25),(-.71+i*.12,-.426,.73)],.016,m["teal"],root)
        for x,z in ((-.89,.89),(.48,.79),(1.16,.49)):
            disk("Recessed fastener",(x,-.404,z),.051,.026,m["metal"],root,(0,1,0))
            cube("Screw slot",(x,-.424,z),(.060,.008,.013),m["black"],root,0)
    path("Fuel hose",[(-1.08,0,.44),(-1.59,0,.39),(-2.02,.035,.15),
                      (-2.43,.10,-.33),(-2.77,.15,-1.16),(-3.0,.23,-2.15)],.178,m["black"],root)
    disk("Hose swivel",(-1.11,0,.43),.24,.35,m["metal"],root,(1,0,0))
    disk("Spout union",(1.54,0,.54),.30,.27,m["metal"],root,(1,0,0))
    tube("Spout",FUEL[6:],.19,.148,m["metal"],root,section=section)
    axis = (0,-1,.05)
    tube("Sensing aperture rim",[tuple(PORT+Vector((0,.014,0))),tuple(PORT+Vector((0,-.043,0)))],
         .063,.037,m["metal"],root)
    disk("Sensing aperture",PORT+Vector((0,-.039,0)),.037,.004,m["black"],root,axis)
    path("Lever guard",[(-.91,.02,.13),(-.90,.02,-.60),(-.63,.02,-.98),
                       (.54,.02,-1.01),(.99,.02,-.70),(1.26,.02,.17)],.102,m["teal"],root)
    pivot = bpy.data.objects.new("Lever fulcrum",None)
    bpy.context.collection.objects.link(pivot)
    pivot.parent,pivot.location = root,(.67,-.19,-.16)
    profile("Squeeze lever",[(.06,.03),(-.17,.04),(-.45,-.15),(-1.27,-.25),
                             (-1.36,-.10),(-.49,.09),(-.24,.22)],0,.15,m["metal"],pivot,.052)
    disk("Fulcrum pin",(.67,-.24,-.16),.091,.12,m["copper"],root,(0,1,0))
    valve = stem = latch = membrane = None
    if section:
        tube("Venturi throat",[(.40,-.11,.55),(.61,-.11,.55),(.83,-.11,.55),
                              (1.13,-.11,.55)],.178,(.142,.076,.076,.142),m["metal"],root,section=True)
        path("Sensing passage", AIR,.066,m["cut"],root)
        path("Diaphragm branch", BRANCH,.063,m["cut"],root)
        path("Signal line",[(x,y-.097,z) for x,y,z in AIR],.019,m["air"],root)
        path("Chamber line",[(x,y-.097,z) for x,y,z in BRANCH],.019,m["air"],root)
        tube("Low-pressure chamber",[(.37,-.14,.98),(.37,-.14,1.36)],.32,.275,m["metal"],root,section=True)
        membrane = disk("Diaphragm",(.37,-.14,1.06),.273,.055,m["red"],root)
        stem = disk("Trip rod",(.37,-.14,.63),.052,.82,m["copper"],root)
        latch = cube("Sliding latch",(.53,-.29,-.02),(.29,.12,.11),m["copper"],root)
        tube("Valve seat",[(-.26,-.20,.3925),(-.26,-.20,.4475)],.156,.100,m["metal"],root)
        valve = disk("Spring-loaded poppet",(-.26,-.20,.72),.131,.083,m["copper"],root)
        disk("Valve stem",(0,0,.24),.050,.55,m["metal"],valve)
        path("Return spring",[(.087*cos(i*pi/8),.087*sin(i*pi/8),.085+i*.0045)
                             for i in range(100)],.019,m["metal"],valve)
    neck_radius = .47
    surface_level = splash = None
    if neck:
        tube("Vehicle filler neck",NECK,neck_radius,neck_radius-.065,m["cut"],root,section=True)
        tube("Filler mouth",[NECK[0],(2.55,0,-.14)],.55,.43,m["metal"],root,section=True)
        profile("Tank rear wall",[(1.83,-3.43),(5.01,-3.43),(5.3,-3.18),(5.3,-2.20),
                (4.93,-1.93),(2.09,-1.93),(1.83,-2.24)],.27,.13,m["cut"],root)
        for x in (1.92,5.18):
            cube("Tank section wall",(x,0,-2.8),(.115,.72,1.04),m["metal"],root,.04)
        cube("Tank floor",(3.55,0,-3.38),(3.26,.72,.13),m["metal"],root)
        surface_level = cube("Fuel in tank",(3.55,-.015,-3.11),(3.11,.64,.5),m["liquid"],root,.025)
        splash = liquid_tongue(m["liquid"], root)
        if not early:
            path("Rising fuel in filler",[(0,0,0)]*5,.20,m["liquid"],root)
    air = [dot(f"Air tracer {i}",.037,m["air"],root) for i in range(15)]
    fuel = [dot(f"Fuel tracer {i}",.050,m["gas"],root) for i in range(21)]
    stream = path("Fuel leaving nozzle",[(3.33,-.09,-1.16),(3.38,-.09,-1.39),
                  (3.48,-.09,-1.67),(3.55,-.09,-1.96)],.067,m["rim"],root)
    for point, radius in zip(stream.data.splines[0].points,(1,.91,.75,.60)):
        point.radius = radius
    return root,pivot,valve,stem,latch,membrane,surface_level,splash,air,fuel,stream


def set_motion(rig, shot, p, seconds, *, compare_early=False):
    root,pivot,valve,stem,latch,membrane,level,splash,air,fuel,stream = rig
    trip = TRIP[shot]
    early = shot in (0,5) or compare_early
    sealed = trip is not None and p >= trip
    # The same event ordering drives both end states. The slide and valve
    # move after the diaphragm, with a short gap legible in the cutaway.
    dt = (p-trip) if trip is not None else -1
    movement = smooth((dt-.008)/.04) if shot == 3 else smooth((dt+.062)/.035)
    if shot == 3:
        movement = smooth((p-.55)/.15)
        slide = smooth((p-.84)/.125)
        closure = 0
    else:
        slide = smooth((dt+.027)/.027)
        closure = smooth(dt/.027)
    if shot == 4:
        sealed = True
        movement = 1
        slide = 1
        closure = smooth((p-.25)/.10)
    if trip is None:
        movement = slide = closure = 0
    if shot in (0,5,6):
        movement = smooth(dt/.012)
        slide = smooth((dt-.012)/.013)
        closure = smooth((dt-.025)/.022)
    pivot.rotation_euler.y = -.17 + closure*.12
    if membrane:
        membrane.location.z = 1.06 + .17*movement
        stem.location.z = .63 + .17*movement
        latch.location.x = .53 + .19*slide
        valve.location.z = .72 - .231*closure
    root["blocked"] = float(sealed)
    root["closure"] = closure
    root["slide"] = slide
    root["trip_sound"] = float(closure > 0)
    if level:
        height = .39 if early else .45 + .91*smooth(p/max(trip or .76,.04))
        level.scale.z = height/.5
        level.location.z = -3.30 + height/2
        # The high liquid in the filler or the short rebound reaches the
        # same sensing port. The low reservoir remains fixed in the replay.
        rise = smooth((dt+.23)/.23)
        sink = smooth((dt-.12)/.12) if early and shot != 6 else 0
        if early:
            rise = smooth((dt+.14)/.14)*(1-sink)
        splash.location.z = -1.78 + .86*rise
        splash.location.x = 3.08 + .06*rise
        if early:
            splash.scale.z = .19 + .81*sqrt(rise)
            splash.scale.x = .38 + .62*rise
            splash.rotation_euler.y = -.68 + .72*rise
        else:
            fill = next(child for child in root.children if child.name.startswith("Rising fuel in filler"))
            backed_up_fuel(fill, splash.location.z + .03)
        splash.hide_render = not early or rise < .025
    moving = closure < .98
    air_route = [PORT+Vector((0,-.34,.07)),
                 *[Vector((x,y-.107,z)) for x,y,z in AIR]]
    for i, tracer in enumerate(air):
        f = (seconds*.58+i/len(air)) % 1
        tracer.location = air_path(air_route,f)
        tracer.hide_render = sealed or not moving or (shot == 0 or (not membrane and f > .19))
    fuel_path = [(x,y-.12,z) for x,y,z in FUEL]
    for i,tracer in enumerate(fuel):
        f = (seconds*.82+i/len(fuel)) % 1
        tracer.location = air_path(fuel_path,f)
        tracer.hide_render = not moving or not membrane
    stream.hide_render = not level or not moving


def build(index,count):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    render_settings(scene,'BLENDER_EEVEE',1920,1080,6)
    scene.render.fps = 30
    studio_world(scene,(.16,.22,.27),.42)
    m = palette()
    cube("Studio background",(1.4,2.00,-.4),(200,.40,100),m["back"],edge=0)
    area(scene,"Long softbox",(-3,-4,6),(1,0,0),1120,(5.1,3.0),(.82,.92,1))
    area(scene,"Warm edge",(5,.4,4),(2,0,-.7),980,(3.5,2.6),(1,.78,.52))
    area(scene,"Front strip",(4,-5,1),(2,0,-.4),520,(3.3,1.5),(.70,.85,1))
    area(scene,"Lower bounce",(-1,-1,-4),(1,0,0),225,(4.1,3.1),(.62,.81,1))
    cam_data = bpy.data.cameras.new("Inspection lens")
    cam = bpy.data.objects.new("Inspection lens",cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"
    rig = nozzle("Nozzle",m,section=index in (2,3,4),neck=index in (0,3,5,6),early=index in (0,5),
                 offset=(-3.9,0,0) if index==6 else (0,0,0))
    if index == 0:
        profile("Vehicle exterior section",[(2.20,2.1),(5.8,2.1),(5.8,-3.43),
                (5.20,-3.43),(5.20,-1.90),(3.73,-1.90),(2.42,-.38),(2.20,-.19)],
                .67,.12,m["metal"],rig[0],.075)
        path("Body shoulder crease",[(2.22,.58,.76),(4.1,.58,.81),(5.78,.58,.87)],
             .010,m["teal"],rig[0])
    pair = nozzle("Early comparison",m,section=False,neck=True,early=True,
                  offset=(3.9,0,0)) if index==6 else None

    def pose(seconds):
        p = min(1,seconds*30/(count-1))
        set_motion(rig,index,p,seconds)
        if pair:
            set_motion(pair,index,p,seconds,compare_early=True)
        pan = smooth(p / (.28, .57, 1, .89, .42, .65, 1)[index])
        aim, width, angle = (
            ((.88+.23*pan,0,-.93),9.0-.40*pan,(.76,-10,1.35)),
            ((1.14+1.96*pan,0,-.07-.87*pan),5.75-3.46*pan,(.45,-9,-2.3*pan)),
            ((1.22-.18*pan,0,.02+.04*pan),5.89-.19*pan,(.20,-10,.66)),
            ((2.25-1.56*pan,0,-.50+.87*pan),5.92-1.95*pan,(.04,-10,.46)),
            ((.33-.17*pan,0,.51),3.16-.18*pan,(.22,-10,.59)),
            ((3.0,0,-1.68),6.2-.06*pan,(.08,-10,.73)),
            ((1.52,0,-1.10),15.6,(.09,-10,.65)),
        )[index]
        cam.location = Vector(aim)+Vector(angle)
        cam.rotation_euler = (Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam_data.ortho_scale = width
    return scene,pose


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    scene,pose=build(args.shot,count)
    if checker := globals().get("check_mechanics"):
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from mechanics_review import model
        measure = None

        def bind(graph):
            nonlocal measure
            measure = model(scene,graph,args.shot)

        if checker(scene,pose,count,lambda graph: measure(graph),model=bind):
            return
    scene.render.resolution_percentage = 50 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 6
    directory=args.directory/f"shot-{args.shot}"
    directory.mkdir(parents=True,exist_ok=True)
    step = 4 if args.preview else 1
    hold = (.30, 1, 1, 1, .44, .89, .86)[args.shot]
    last_motion = min(count-1, int((count-1)*hold + step) // step * step)
    for frame in range(0,count,step):
        file=directory/f"{frame:05d}.jpg"
        if not file.exists():
            if frame > last_motion:
                link(directory/f"{last_motion:05d}.jpg", file)
                continue
            pose(frame/30)
            scene.render.filepath=str(file)
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
