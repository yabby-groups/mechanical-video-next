"""Original macro photography, stress diagrams and glass-workshop reconstructions."""
from math import cos, pi, sin, sqrt
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "music-box-cylinder"))
from stage import aim, area, joint, line, material, mesh, render, setup, shape, smooth, tube

SHOTS = ("hammer", "snap", "slow", "fall", "cool", "stress", "compare", "fork",
         "quench", "layers", "drill", "wrong", "door")
# Section centers are fixed along x. The curved neck shares rings with the bulb.
PROFILE = [
    (-1.52, 0, .025), (-1.49, 0, .25), (-1.39, 0, .46), (-1.20, 0, .62),
    (-.95, 0, .70), (-.66, 0, .72), (-.35, 0, .67), (-.08, 0, .55),
    (.17, 0, .41), (.41, .01, .28), (.61, .04, .20), (.80, .08, .148),
    (1.01, .15, .11), (1.23, .23, .083), (1.45, .32, .063), (1.67, .40, .049),
    (1.89, .46, .038), (2.10, .47, .028), (2.29, .435, .019),
    (2.46, .37, .012), (2.62, .295, .005),
]
HEIGHT = 1.34
TIP = Vector((2.52, 0, HEIGHT+.34))
GLASS_SAMPLES = 12
RING_STEPS = 64
PROFILE_SUBDIVISIONS = 4


def ease(p, start, end):
    return smooth((p-start)/(end-start))


def glass(name, color, *, opacity=(.38, .84), roughness=.16):
    mat = material(name, color, metallic=.12, roughness=roughness)
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = True
    mat.use_transparent_shadow = False
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = .60
    weight = nodes.new("ShaderNodeLayerWeight")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .06
    ramp.color_ramp.elements[0].color = (opacity[0],) * 3 + (1,)
    ramp.color_ramp.elements[1].position = .75
    ramp.color_ramp.elements[1].color = (opacity[1],) * 3 + (1,)
    links.new(weight.outputs["Fresnel"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], shader.inputs["Alpha"])
    return mat


def profile_slopes(column):
    secants = [(b[column]-a[column])/(b[0]-a[0]) for a,b in zip(PROFILE, PROFILE[1:])]
    # Preserve the profile's contact height and avoid overshoot between rings.
    return [secants[0], *(2*a*b/(a+b) if a*b > 0 else 0
                          for a,b in zip(secants, secants[1:])), secants[-1]]


def smooth_sections():
    slopes = [profile_slopes(1), profile_slopes(2)]
    sections = []
    for index, (start, end) in enumerate(zip(PROFILE, PROFILE[1:])):
        width = end[0] - start[0]
        section = []
        for sample in range(PROFILE_SUBDIVISIONS + 1):
            t = sample / PROFILE_SUBDIVISIONS
            values, tangents = [], []
            for column, slope in enumerate(slopes, 1):
                a, b = start[column], end[column]
                left, right = width*slope[index], width*slope[index+1]
                c = 3*(b-a)-2*left-right
                d = 2*(a-b)+left+right
                values.append(a+t*(left+t*(c+t*d)))
                tangents.append((left+t*(2*c+3*t*d))/width)
            section.append((start[0]+width*t, *values, *tangents))
        sections.append(section)
    return sections


SECTIONS = smooth_sections()
SMOOTH_PROFILE = [ring for section in SECTIONS for ring in section[:-1]] + [SECTIONS[-1][-1]]


def ring_mesh(name, profile, mat, *, offset=HEIGHT, steps=RING_STEPS):
    vertices = [(x, r*cos(2*pi*k/steps), offset+z+r*sin(2*pi*k/steps))
                for x,z,r,_,_ in profile for k in range(steps)]
    faces = [tuple(j*steps+(k+m)%steps+n*steps for m,n in ((0,0),(1,0),(1,1),(0,1)))[::-1]
             for j in range(len(profile)-1) for k in range(steps)]
    last = (len(profile)-1)*steps
    faces.extend((tuple(reversed(range(steps))), tuple(range(last,last+steps))))
    obj = mesh(name,vertices,faces,mat)
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    return obj


def outline(name, profile, mat, depth, weight):
    upper = [(x,depth,HEIGHT+z+r) for x,z,r in profile]
    lower = [(x,depth,HEIGHT+z-r) for x,z,r in reversed(profile)]
    return line(name, upper+lower+[upper[0]],weight,mat)


def ball(name, location, radii, mat, segments=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=12, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = radii
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def arrow(name, origin, vector, mat):
    tail = Vector(origin)
    delta = Vector(vector)
    end = tail+delta
    unit = delta.normalized()
    stem = tube(name, tail, end-unit*.12, .017, mat, vertices=10)
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=.057,depth=.16,location=end-unit*.067)
    head = bpy.context.object
    head.name = name+" head"
    head.rotation_euler = unit.to_track_quat("Z","Y").to_euler()
    head.data.materials.append(mat)
    return stem,head


def label(name, x, z, size, mat, y=-.83, align="CENTER"):
    data = bpy.data.curves.new(name,"FONT")
    data.body = name
    data.align_x = align
    data.size = size
    font = bpy.data.fonts.get("Hiragino Sans GB.ttc")
    if not font:
        font = bpy.data.fonts.load("/System/Library/Fonts/Hiragino Sans GB.ttc")
    data.font = font
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = (x,y,z)
    obj.rotation_euler.x = pi/2
    data.materials.append(mat)
    return obj


def visibility(objects, hidden):
    for obj in objects:
        obj.hide_render = hidden


def stage(kind):
    diagram = kind in {"stress","compare","fork","layers"}
    scene, camera = setup(kind, (.23,.34,.49), .44, background=False)
    scene.render.image_settings.quality = 97
    scene.view_settings.view_transform = "AgX"
    mats = {
        "glass":glass("Sea-green glass",(.065,.58,.46)),
        "drop":material("Polished drop",(.032,.31,.25),metallic=.24,roughness=.15),
        "water":glass("Cool water",(.045,.28,.48),opacity=(.20,.46),roughness=.23),
        "shine":material("Glass edges",(.30,.91,.77),roughness=.22,emission=.41),
        "metal":material("Brushed steel",(.42,.48,.54),.69,.28),
        "dark":material("Blue black anodized metal",(.036,.071,.106),.47,.32),
        "floor":material("Stage slate",(.029,.055,.078),roughness=.68),
        "grid":material("Slate markings",(.075,.16,.22),emission=.16),
        "warm":material("Tension amber",(.97,.24,.062),emission=.57),
        "cold":material("Compression teal",(.036,.66,.62),emission=.45),
        "hot":material("Hot glass",(.98,.175,.037),roughness=.28,emission=1.4),
        "ivory":material("Labels",(.83,.92,.89),emission=.64),
        "crack":material("Luminous fracture front",(1,.75,.30),emission=1.22),
        "wood":material("Ochre hammer handle",(.39,.105,.032),roughness=.40),
    }
    mats["drop"].node_tree.nodes.get("Principled BSDF").inputs["Coat Weight"].default_value = .72
    shape("Stage floor",(0,0,-.17),(50,30,.28),mats["floor"],0)
    if diagram:
        shape("Chart backboard",(0,2.3,2),(40,.12,20),mats["floor"],0)
        for x in range(-8,9):
            line("Vertical ruling",[(x*.42,2.20,-1),(x*.42,2.20,5)],.004,mats["grid"])
        for z in range(-2,14):
            line("Horizontal ruling",[(-5,2.20,z*.28),(5,2.20,z*.28)],.004,mats["grid"])
    area(scene,"Long white softbox",(-2,-4,6),(0,0,1.3),620,5,(.88,.98,1))
    area(scene,"Cyan rim",(3,3,4),(0,0,1),850,4,(.42,.77,1))
    area(scene,"Warm bounce",(3,-2,5),(0,0,1),330,3,(1,.67,.40))
    return scene,camera,mats


def instrument(kind, mats):
    if kind == "hammer":
        pivot = joint("Hammer pivot",(-.75,0,2.30))
        head = shape("Hammer face",(-.75,0,2.30),(.46,.49,.48),mats["metal"],.072)
        shaft = tube("Hammer handle",(-.92,0,2.34),(.82,.4,2.38),.092,mats["wood"])
        for obj in (head,shaft):
            obj.parent = pivot
            obj.location -= pivot.location
        return pivot,head
    jaws = []
    for sign in (-1,1):
        pos = TIP+Vector((0,0,.15*sign))
        jaw = shape("Jaw upper" if sign==1 else "Jaw lower",pos+Vector((.18,0,0)),
                    (.49,.17,.17),mats["metal"],.025)
        handle = tube("Jaw grip",pos+Vector((.37,0,0)),pos+Vector((1.45,0,.21*sign)),
                      .075,mats["dark"])
        jaws.append((sign,jaw,handle,jaw.location.copy(),handle.location.copy()))
    return jaws


def fragments(mats):
    rng = Random(862)
    shards=[]
    for idx, (x,z,r) in enumerate(PROFILE[1:-1],1):
        for k in range(max(2,round(17*r))):
            angle = rng.uniform(0,2*pi)
            radius = r*sqrt(rng.random())*.96
            origin = Vector((x+rng.uniform(-.075,.075),radius*cos(angle),HEIGHT+z+radius*sin(angle)))
            scale = min(.098,.028+.58*r)*rng.uniform(.41,1.22)
            vertices = [(scale*dx,scale*dy,scale*dz) for dx,dy,dz in
                        ((-1,-.77,-.64),(.98,-.71,-.35),(-.17,1,-.30),(.22,.12,.88),(-.58,.09,.26))]
            tile = mesh("Glass fragment",vertices,[(0,1,2),(0,3,1),(1,3,2),(2,3,4),(2,4,0),(0,4,3)],
                        (mats["glass"],mats["shine"],mats["glass"],mats["metal"])[k%4])
            direction = Vector((rng.uniform(-.7,.55),.31*cos(angle),.6*sin(angle)+.1))
            shards.append((tile,origin,direction, rng.uniform(.6,3.7)))
    return shards


def lab(kind, scene, camera, mats):
    shape("Anvil base",(-.66,.19,.28),(2.28,1.18,.53),mats["dark"],.12)
    shape("Anvil plate",(-.66,.18,.56),(2.04,.92,.13),mats["metal"],.028)
    for i in range(15):
        x = -1.9+i*.29
        line("Macro scale mark",[(x,-.66,.03),(x,-.88-(.13 if i%5==0 else 0),.03)],.011,mats["grid"])
    if kind == "hammer":
        whole = ring_mesh("Intact drop",SMOOTH_PROFILE,mats["drop"])
        pivot, head = instrument(kind,mats)
        title = label("鲁珀特之泪",-.5,2.88,.26,mats["ivory"],y=.46)
        def pose(p):
            approach = ease(p,.09,.41)
            rebound = ease(p,.41,.64)
            pivot.location.z = 2.83-.53*approach+.47*rebound
            pivot.rotation_euler.y = -.27*(1-approach)+.22*rebound
            title.hide_render = p < .64
            aim(camera,(1.6,-10,4.4),(.32,0,1.54),5.83-.29*ease(p,0,1))
            bpy.context.view_layer.update()
            scene["contact_gap"] = (head.matrix_world @ Vector((0,0,-.24))).z-2.06
            scene["glass_visible"] = float(not whole.hide_render)
        return pose
    drop = ring_mesh("Fracturing drop", SMOOTH_PROFILE, mats["drop"])
    states = [None]
    for section_count in range(1,len(SECTIONS)):
        ring_count = 1+section_count*PROFILE_SUBDIVISIONS
        section = ring_mesh("Fracture state",SMOOTH_PROFILE[:ring_count],mats["drop"])
        states.append(section.data)
        bpy.data.objects.remove(section,do_unlink=True)
    states.append(drop.data)
    bends = [None] + [
        [(v.index,v.co.z,ease(v.co.x,2.14,2.57)) for v in state.vertices if v.co.x > 2.14]
        for state in states[1:]
    ]
    shards = fragments(mats)
    jaws = instrument(kind,mats)
    slow = kind == "slow"
    if slow:
        label("慢放示意",1.94,2.70,.20,mats["ivory"],y=.38)
    start = .19 if slow else .45
    finish = .70 if slow else .53
    marker = ball("Fracture front",(0,0,0),(.060,.061,.061),mats["crack"])
    def pose(p):
        q = min(1,max(0,(p-start)/(finish-start)))
        extent = 2.62-4.25*q
        remaining = len(SECTIONS) if q == 0 else sum(x <= extent for x,_,_ in PROFILE[1:])
        drop.hide_render = remaining == 0
        if remaining:
            drop.data = states[remaining]
        for shard, origin, velocity, spin in shards:
            delay = (2.62-origin.x)/4.25*(finish-start)
            age = p-start-delay
            f = max(0,age)*(2.7 if slow else 5.9)
            shard.hide_render = age<0
            shard.location = origin+velocity*f
            shard.location.z = max(.66 if -.1 > shard.location.x > -1.1 else .11,
                                   shard.location.z-.52*f*f)
            shard.rotation_euler = (.53*f*spin,.77*f*spin,1.25*f*spin)
        grip = ease(p,.03,start*.57)
        bend = -.102*ease(p,start*.53,start)*(1-.32*ease(p,start,.92))
        gap = .10*(1-grip)+.062*ease(p,finish,.92)
        for sign,jaw,handle,base,arm in jaws:
            jaw.location.z = base.z+sign*(gap-.061)+bend
            handle.location.z = arm.z+sign*(gap-.061)+bend
        if remaining and bends[remaining]:
            for vertex_index, height, weight in bends[remaining]:
                drop.data.vertices[vertex_index].co.z = height+bend*weight
            drop.data.update()
        marker.hide_render = not slow or not 0<q<.97
        marker.location = (extent,-.18,HEIGHT+.37*max(0,extent/2.62))
        if slow:
            x = 1.33-1.84*ease(p,.15,.88)
            aim(camera,(x+.07,-10,3.24),(x,0,1.47),3.68+.94*ease(p,.25,.83))
        else:
            aim(camera,(1.88,-10,3.6),(.48,0,1.64),5.08)
        scene["fracture_remaining"] = remaining/len(SECTIONS)
        scene["front_x"] = extent
        scene["jaw_gap"] = gap
    return pose


def cooling(kind, scene, camera, mats):
    hot = ring_mesh("Shaped hot glass",SMOOTH_PROFILE,mats["hot"],offset=0)
    outer = ring_mesh("Glass after quench",SMOOTH_PROFILE,mats["drop"],offset=0)
    liquid = shape("Quench water",(0,0,.95),(4.1,2.24,1.84),mats["water"],.052)
    tube("Vessel lip",(-2.05,-1.12,1.875),(2.05,-1.12,1.875),.022,mats["shine"])
    tube("Vessel edge",(-2.05,-1.12,.04),(-2.05,-1.12,1.875),.022,mats["shine"])
    tube("Vessel edge",(2.05,-1.12,.04),(2.05,-1.12,1.875),.022,mats["shine"])
    liquid.hide_render = kind == "cool"
    ripples=[]
    for i in range(4):
        points=[(cos(j*2*pi/48),sin(j*2*pi/48),0) for j in range(49)]
        ripples.append(line("Water ripple",points,.013,mats["shine"]))
    if kind == "cool":
        shape("Cooling diagram backdrop",(0,2.15,2),(20,.12,10),mats["floor"],0)
        for x in (-2.05,2.05):
            shape("Quench tank pillar",(x,0,.85),(.08,2.24,1.7),mats["dark"],.03)
        shield = outline("Cool shell around molten inside",[ring[:3] for ring in SMOOTH_PROFILE],
                         mats["cold"],-.13,.043)
        shield.location = (-.05,0,.15)
        label("表层先冷却",0,2.73,.26,mats["ivory"],y=.39)
    def pose(p):
        if kind == "fall":
            drop = ease(p,.12,.74)
            for obj in (hot,outer):
                obj.rotation_euler.y = .87-.29*drop
                obj.location = (.16,0,3.22-1.78*drop)
            hot.hide_render = drop > .76
            outer.hide_render = drop <= .76
            aim(camera,(2.8,-9,5.4),(0,0,2.0),6.0-.31*ease(p,.18,.91))
        else:
            hot.location = (-.10,0,1.47)
            hot.scale = (.93,.81,.80)
            outer.location = (0,0,1.42)
            outer.hide_render = True
            # Hot interior fades as the colder shell stays in place.
            hot.scale.y = .81-.15*ease(p,.28,.89)
            hot.scale.z = .80-.12*ease(p,.28,.89)
            core = mats["hot"].node_tree.nodes.get("Principled BSDF")
            core.inputs["Emission Strength"].default_value = 1.6-.98*ease(p,.3,.94)
            shield.hide_render = p < .10
            aim(camera,(.10,-11,2.55),(.40,0,1.72),5.31)
        for i,ripple in enumerate(ripples):
            age = p-.48-i*.078
            radius = max(.055,age*2.10)
            ripple.scale = (radius,radius,1)
            ripple.location = (.94,0,1.897+.002*i)
            ripple.hide_render = kind!="fall" or not 0<age<.40
        scene["hot_center"] = hot.location.z
    return pose


def section(kind, scene, camera, mats):
    plate = kind == "layers"
    body = [(x,0,.42) for x in (-2.02,-1.85,1.85,2.02)] if plate else PROFILE
    stress_section = False
    if plate:
        shape("Interior under tension",(0,0,HEIGHT),(4.08,.48,.64),mats["warm"],.032)
        for sign in (-1,1):
            shape("Compressed outer face",(0,0,HEIGHT+sign*.383),(4.08,.48,.126),mats["cold"],.035)
    else:
        tint = [((x+.56)*.951-.56,z,r*.74) for x,z,r in body]
        perimeter = [(x,-.39,HEIGHT+z+r) for x,z,r in body]
        perimeter += [(x,-.39,HEIGHT+z-r) for x,z,r in reversed(body)]
        mesh("Compression in section",perimeter,[tuple(range(len(perimeter)))],mats["cold"])
        center = [(x,-.43,HEIGHT+z+r) for x,z,r in tint]
        center += [(x,-.43,HEIGHT+z-r) for x,z,r in reversed(tint)]
        mesh("Tension in section",center,[tuple(range(len(center)))],mats["warm"])
        outline("Persistent drop silhouette",body,mats["shine"],-.46,.012)
    track=[]
    if kind == "fork":
        label("裂纹分叉",-.24,2.81,.25,mats["ivory"],y=-.46)
        route=[(2.55, .34),(2.23,.43),(1.88,.454),(1.45,.34),(1.17,.21),(.83,.09),
               (.43,.05),(.20,-.04),(-.14,.10),(-.38,.02),(-.56,.13),(-.82,.04),
               (-1.05,.21),(-1.27,.14),(-1.44,.02)]
        for i,(first,second) in enumerate(zip(route,route[1:])):
            p,q=((x,-.49,HEIGHT+z) for x,z in (first,second))
            track.append((i,line("Fracture path",[p,q],.014,mats["crack"])))
            if i in (6,8,9,10,11):
                direction=1 if i%2==0 else -1
                track.append((i+1,line("Branch",[q,(q[0]-.14,-.49,q[2]+direction*.17),
                                                   (q[0]-.34,-.49,q[2]+direction*.31)],
                                        .011,mats["crack"])))
    else:
        label("内部受拉",-.68,1.20,.22,mats["ivory"],y=-.60)
        label("表面受压",-.63,2.72,.25,mats["ivory"],y=-.57)
        line("Surface pointer",[(-.62,-.56,2.62),(-.62,-.56,2.06 if not plate else 1.79)],.012,mats["ivory"])
        stress_section = True
    vectors = []
    if stress_section:
        for sign in (-1,1):
            vectors += list(arrow("Interior pulls outward",(sign*.20-.67,-.55,1.55),
                                  (sign*.41,0,0),mats["ivory"]))
            vectors += list(arrow("Surface presses inward",(sign*.83-.67,-.55,1.968 if not plate else 1.723),
                                  (-sign*.42,0,0),mats["ivory"]))
    def pose(p):
        for i,obj in track:
            obj.hide_render = p < .13+.048*i
        visibility(vectors,p<.32)
        width = (5.77 if not plate else 5.65)-.21*ease(p,0,1)
        target = (.24,0,1.64)
        if kind == "fork":
            target = (1.14-1.37*ease(p,.08,.84),0,1.69)
        aim(camera,(target[0],-10,2.63),target,width)
        scene["visible_crack"] = sum(not obj.hide_render for _,obj in track)
    return pose


def compare(scene,camera,mats):
    boards = []
    for sign,color in ((-1,mats["warm"]),(1,mats["cold"])):
        x = sign*1.41
        shape("Comparison field",(x,.15,1.5),(2.42,.19,1.51),mats["dark"],.095)
        label("拉开" if sign<0 else "压紧",x,2.63,.25,color)
        left = mesh("Left half",[(0,0,0),(.78,0,0),(.89,0,.42),(.67,0,.75),(.94,0,1.02),(0,0,1.02)],
                    [(0,1,2,3,4,5)],color)
        right = mesh("Right half",[(.78,0,0),(1.84,0,0),(1.84,0,1.02),(.94,0,1.02),(.67,0,.75),(.89,0,.42)],
                     [(0,1,2,3,4,5)],color)
        origin=Vector((x-.92,-.02,1.01))
        arrows=[]
        for side in (-1,1):
            v = -.42*side*sign
            arrows+=list(arrow("Applied force",(x+side*.31,-.24,2.29),(v,0,0),mats["ivory"]))
        boards.append((sign,left,right,origin,arrows))
    def pose(p):
        for sign,left,right,origin,arrows in boards:
            delta = .020 + (.115*ease(p,.17,.57) if sign<0 else -.019*ease(p,.48,.80))
            left.location = origin-Vector((delta,0,0))
            right.location = origin+Vector((delta,0,0))
            visibility(arrows,p < (.15 if sign<0 else .45))
            scene["opening" if sign<0 else "closing"] = 2*delta
        aim(camera,(0,-10,2.35),(0,0,1.66),6.10)
    return pose


def quench(scene, camera, mats):
    plate = shape("Hot glass sheet",(0,0,1.35),(3.65,1.88,.14),mats["hot"],.025)
    shader = plate.data.materials[0].node_tree.nodes.get("Principled BSDF")
    hot_color = tuple(shader.inputs["Base Color"].default_value)
    cool_color = mats["drop"].diffuse_color
    streams = []
    for side in (-1,1):
        z = 1.35+side*.71
        shape("Air plenum",(0,0,z),(3.9,1.99,.20),mats["metal"],.052)
        for x in (-1.55,-.93,-.31,.31,.93,1.55):
            for y in (-.58,.08,.65):
                a = (x,y,z-side*.15)
                tube("Opposed nozzle",(x,y,z),a,.084,mats["dark"],12)
                streams.append((side,a,arrow("Airflow",a,(0,0,-side*.34),mats["cold"])))
    label("双面风冷",0,2.58,.24,mats["ivory"],y=.38)
    def pose(p):
        cool = ease(p,.36,.89)
        shader.inputs["Base Color"].default_value = tuple(
            hot*(1-cool)+cold*cool for hot,cold in zip(hot_color,cool_color)
        )
        shader.inputs["Emission Strength"].default_value = 1.6*(1-cool)
        visibility([obj for _,_,pair in streams for obj in pair],p<.20)
        for i,(side,_,pair) in enumerate(streams):
            distance = -.084*side*((p*5+(i%3)/3)%1)
            for obj in pair:
                obj.delta_location.z = distance
        aim(camera,(4,-9,4.4),(0,0,1.45),5.7-.22*ease(p,0,1))
    return pose


def pane(name, x, z, width, height, hole_x, hole_z, radius, y, thickness, mat):
    # Connect a circular bore to the outline of the rectangular pane.
    angles = [2*pi*i/64 for i in range(64)]
    for dx in (-width/2,width/2):
        for dz in (-height/2,height/2):
            from math import atan2
            angles.append(atan2(z+dz-hole_z,x+dx-hole_x)%(2*pi))
    angles.sort()
    rings = [[],[],[],[]]
    for angle in angles:
        u,v = cos(angle),sin(angle)
        edge_x = x+width/2*(1 if u>0 else -1)
        edge_z = z+height/2*(1 if v>0 else -1)
        d = min((edge_x-hole_x)/u if abs(u)>1e-8 else 1e9,
                (edge_z-hole_z)/v if abs(v)>1e-8 else 1e9)
        for ring, depth, distance in ((0,y-thickness/2,d),(1,y-thickness/2,radius),
                                       (2,y+thickness/2,radius),(3,y+thickness/2,d)):
            rings[ring].append((hole_x+u*distance,depth,hole_z+v*distance))
    n = len(angles)
    faces = []
    for row in range(4):
        after = (row+1)%4
        for i in range(n):
            j = (i+1)%n
            faces.append((row*n+j,row*n+i,after*n+i,after*n+j))
    return mesh(name,[point for ring in rings for point in ring],faces,mat)


def workshop(kind, scene, camera, mats):
    broken = kind == "wrong"
    x,z = .85,1.48
    shape("Backlit drilling table",(0,.27,1.47),(3.94,.29,2.04),mats["dark"],.064)
    solid = shape("Glass blank",(0,0,1.47),(3.68,.10,1.73),mats["glass"],.029)
    if not broken:
        bored = pane("Bored glass blank",0,1.47,3.68,1.73,x,z,.157,0,.10,mats["glass"])
        edge = line("Bore edge",[(x+.158*cos(i*pi/32),-.054,z+.158*sin(i*pi/32))
                                  for i in range(65)],.009,mats["shine"])
        plug = tube("Cut glass plug",(x,-.057,z),(x,.047,z),.144,mats["glass"])
    handpiece = [
        tube("Diamond core bit",(x,-.04,z),(x,-.31,z),.163,mats["metal"]),
        tube("Drill spindle",(x,-.30,z),(x,-.49,z),.085,mats["metal"]),
        tube("Drill housing",(x,-.46,z),(x,-1.31,z),.25,mats["dark"]),
        tube("Drill collar",(x,-.47,z),(x,-.55,z),.256,mats["shine"]),
    ]
    track, shards = [], []
    if broken:
        rng = Random(571)
        for i in range(12):
            angle = 2*pi*i/12
            path = [(x,-.067,z)]
            for j in range(1,6):
                u,v = cos(angle+j*.07*(-1)**i),sin(angle+j*.07*(-1)**i)
                path.append((max(-1.81,min(1.81,x+u*j*.62)),-.068,
                             max(.62,min(2.31,z+v*j*.31))))
            track.extend((j,line("Glass fracture",path[j:j+2],.011,mats["shine"]))
                         for j in range(5) if path[j]!=path[j+1])
        for row in range(11):
            for col in range(24):
                dx,dz = rng.uniform(-.070,.070),rng.uniform(-.069,.069)
                center = Vector(((col-11.5)*.148+dx,-.04,.69+row*.15+dz))
                width, height = rng.uniform(.042,.096), rng.uniform(.039,.091)
                shard = mesh("Glass granule",[(-width,0,-height),(.66*width,-.017,-.81*height),
                             (width,0,.48*height),(-.21*width,.019,height),(0,.031,0)],
                             [(0,3,2,1),(0,1,4),(1,2,4),(2,3,4),(3,0,4)],mats["glass"])
                shards.append((shard,center,Vector((rng.uniform(-.29,.29),
                                rng.uniform(-.8,-.06),rng.uniform(.06,.64))),
                                rng.uniform(-pi,pi)))
    label("钢化之后",-.45,2.62,.22,mats["ivory"],y=.20) if broken else label(
        "先开孔",-.55,2.62,.24,mats["ivory"],y=.20)
    def pose(p):
        approach = ease(p,.07,.42)
        retreat = ease(p,.54,.92)
        clearance = .74*(1-approach)+.80*retreat
        for part in handpiece:
            part.delta_location.y = -clearance
        if broken:
            age = p-.45
            solid.hide_render = age>.15
            for step,obj in track:
                obj.hide_render = not .023*step<=age<=.16
            for obj,center,velocity,spin in shards:
                q = max(0,age-.14)*4
                obj.hide_render = age<.14
                obj.location = center+velocity*q
                obj.location.z = max(.035,obj.location.z-.78*q*q)
                obj.rotation_euler = (1.3*q,spin+(center.z+1)*q,2.3*q)
        else:
            solid.hide_render = p>=.47
            visibility((bored,edge),p<.47)
            plug.hide_render = not .47<=p<.85
            plug.location.y = -.06-.32*retreat
        aim(camera,(3.7-1.4*ease(p,0,1),-9,4.00),(.15,0,1.54),5.60-.48*ease(p,0,1))
    return pose


def door(scene, camera, mats):
    daylight = material("Bathroom tiles",(.34,.42,.44),roughness=.37)
    seal = material("Grout",(.061,.09,.10),roughness=.84)
    chrome = material("Satin nickel",(.57,.64,.65),metallic=.81,roughness=.19)
    shape("Tile backing",(0,1.44,1.74),(8,.18,4.00),seal,0)
    for col in range(10):
        for row in range(6):
            shape("Porcelain tile",((col-4.5)*.71,1.32,.30+row*.64),(.69,.055,.62),daylight,.011)
    for sign in (-1,1):
        shape("Shower curb",(sign*1.34,.14,.1),(.075,1.49,.19),chrome,.017)
    shape("Shower sill",(0,-.12,.083),(2.76,.21,.17),chrome,.022)
    glass_y = -.16
    handle_x = .86
    bore_z = 1.51
    clear_glass = glass("Clear shower glass",(.20,.59,.51),opacity=(.10,.48),roughness=.12)
    pane("Tempered shower door",0,1.83,2.68,3.28,handle_x,bore_z,.090,glass_y,.060,clear_glass)
    for x in (-1.34,1.34):
        tube("Finished glass edge",(x,glass_y,.19),(x,glass_y,3.47),.015,mats["shine"])
    for z in (.70,2.82):
        shape("Pivot hinge",(-1.32,glass_y-.049,z),(.23,.11,.245),chrome,.032)
    for z in (bore_z,2.11):
        tube("Through bolt",(handle_x,glass_y-.24,z),(handle_x,glass_y+.11,z),.052,chrome)
        tube("Bore trim",(handle_x,glass_y-.047,z),(handle_x,glass_y-.032,z),.083,chrome)
    tube("Pull handle",(handle_x,glass_y-.24,1.47),(handle_x,glass_y-.24,2.15),.049,chrome)
    area(scene,"High window",(-3,-3,5),(0,0,1.7),720,4,(.87,.96,1))
    highlight = line("Mounting hole highlight",[(handle_x+.107*cos(i*pi/32),-.225,
                            bore_z+.107*sin(i*pi/32)) for i in range(65)],.009,mats["shine"])
    def pose(p):
        q = ease(p,.08,.73)
        center = (.72*q,-.15,1.83-.16*q)
        aim(camera,(3.6-1.65*q,-10,3.38-.73*q),center,7.17-4.18*q)
        highlight.hide_render = p < .57
    return pose


def build(index, count):
    kind = SHOTS[index]
    scene,camera,mats = stage(kind)
    if kind in ("hammer","snap","slow"):
        shot_pose = lab(kind,scene,camera,mats)
    elif kind in ("fall","cool"):
        shot_pose = cooling(kind,scene,camera,mats)
    elif kind in ("stress","fork","layers"):
        shot_pose = section(kind,scene,camera,mats)
    elif kind == "compare":
        shot_pose = compare(scene,camera,mats)
    elif kind == "quench":
        shot_pose = quench(scene,camera,mats)
    elif kind in ("drill","wrong"):
        shot_pose = workshop(kind,scene,camera,mats)
    else:
        shot_pose = door(scene,camera,mats)

    def pose(t):
        shot_pose(t*30/count)
        scene["progress"] = t

    return scene,pose


if __name__ == "__main__":
    render(build, samples=GLASS_SAMPLES)
