"""Original BVMC-SJX33GT-inspired product surfaces and qualitative sections."""

from math import cos, pi, sin, tau
import random

import bpy
from mathutils import Vector

from cinematic import surface
from motion import CARAFE_SURFACE, FILTER_EXIT, HEATER, INLET, OUTLET, SPOUT, VALVE


def mesh(name, vertices, faces, material, *, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    if material:
        data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    return obj


def bevel(obj, width, segments=3):
    mod = obj.modifiers.new("Moulded edges", 'BEVEL')
    mod.width, mod.segments = width, segments
    obj.modifiers.new("Weighted normals", 'WEIGHTED_NORMAL')
    return obj


def box(name, xyz, size, material, radius=.02):
    x, y, z = (d/2 for d in size)
    vertices = [(a*x, b*y, c*z) for a,b,c in
                [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    obj = mesh(name, vertices, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], material)
    obj.location = xyz
    return bevel(obj, radius) if radius else obj


def lathe(name, xy, profile, material, *, start=0, end=tau, sides=64, pleats=0):
    angles = [start + (end-start)*i/sides for i in range(sides+1)]
    vertices = [(xy[0]+(r+pleats*cos(24*a))*cos(a), xy[1]+(r+pleats*cos(24*a))*sin(a), z)
                for z,r in profile for a in angles]
    n = len(angles)
    faces = [(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i)
             for j in range(len(profile)-1) for i in range(sides)]
    return mesh(name, vertices, faces, material, smooth=not pleats)


def tube(name, coords, radius, material, *, square=False):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions, data.resolution_u, data.bevel_resolution = '3D', 10, 4
    data.bevel_depth = radius
    spline = data.splines.new('POLY' if square else 'BEZIER')
    if square:
        spline.points.add(len(coords)-1)
        for point, xyz in zip(spline.points, coords):
            point.co = (*xyz, 1.)
    else:
        spline.bezier_points.add(len(coords)-1)
        for point, xyz in zip(spline.bezier_points, coords):
            point.co = xyz
            point.handle_left_type = point.handle_right_type = 'AUTO'
    result = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(result)
    data.materials.append(material)
    return result


def channel(name, coords, radius, material, facing, *, fraction=1.):
    """Sweep a rear half-shell along the exact liquid centreline."""
    points = list(map(Vector, coords))
    count = 18
    rings = []
    for i, p in enumerate(points):
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
        origin = Vector(facing)
        back = tangent * origin.dot(tangent) - origin
        if back.length < .001:
            back = Vector((0., 1., 0.)) - tangent * tangent.y
        if back.length < .001:
            back = Vector((1., 0., 0.))
        back.normalize()
        across = tangent.cross(back).normalized()
        rings.append([p + radius * (back*cos(a) + across*sin(a))
                      for j in range(count+1) for a in [(j/count-.5)*tau*fraction]])
    pitch = count+1
    faces = [(i*pitch+j, i*pitch+j+1, (i+1)*pitch+j+1, (i+1)*pitch+j)
             for i in range(len(rings)-1) for j in range(count)]
    return mesh(name, [tuple(p) for ring in rings for p in ring], faces, material, smooth=True)


def glass(name, tint, opacity):
    result = surface(name, tint, .14, .22)
    result.surface_render_method = 'BLENDED'
    nodes, links = result.node_tree.nodes, result.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['IOR'].default_value = 1.44
    fresnel = nodes.new('ShaderNodeFresnel')
    mix = nodes.new('ShaderNodeMixShader')
    alpha = nodes.new('ShaderNodeMath')
    alpha.operation = 'MULTIPLY_ADD'
    alpha.inputs[1].default_value, alpha.inputs[2].default_value = .63, opacity
    links.new(fresnel.outputs[0], alpha.inputs[0])
    links.new(alpha.outputs[0], mix.inputs[0])
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    links.new(shader.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.get('Material Output').inputs[0])
    return result


def materials():
    result = {
        "red": surface("Deep red molded enamel", (.39,.027,.022), .22, .25),
        "black": surface("Fine black polypropylene", (.019,.022,.024), .05, .34,
                         grain=(140,140,140), bump=.01),
        "gun": surface("Brushed charcoal molding", (.075,.080,.084), .45, .34),
        "chrome": surface("Anodized aluminium", (.51,.57,.60), .78, .25,
                          grain=(70,10,120), anisotropy=.28),
        "rubber": surface("Red silicone hose", (.38,.052,.022), .03,.48),
        "stage": surface("Deep indigo studio worktop", (.040,.062,.078), .22,.49),
        "cut": surface("Pale exposed housing", (.19,.28,.33), .38,.35),
        "glass": glass("Rim-lit borosilicate", (.65,.85,.89), .027),
        "polymer": glass("Smoked reservoir volume", (.34,.62,.70), .075),
        "water": surface("Blue liquid in the qualitative section", (.015,.40,.67), .26,.23),
        "cold": glass("Cool reservoir water", (.09,.52,.72), .38),
        "vapour": glass("Pale translucent gas region", (.91,.90,.78), .22),
        "interface": surface("Silvery gas-liquid interface", (.65,.76,.74), .34,.25),
        "drop": surface("Bright wet highlights", (.28,.65,.91), .34,.13),
        "heat": surface("Heat accent at the water passage", (.68,.092,.013), .36,.32),
        "seal": surface("Valve state marker", (.84,.25,.037), .27,.25),
        "paper": surface("Porous bleached filter paper", (.73,.60,.44), .0,.73,
                         grain=(56,56,56), bump=.13),
        "grounds": surface("Fresh wet coffee grounds", (.099,.031,.012), .0,.66,
                            grain=(39,39,39), grain_colors=((.028,.011,.008),(.185,.071,.026)), bump=.20),
        "coffee": surface("Amber coffee", (.22,.052,.012), .13,.16),
    }
    for name, color, strength in (("water",(.01,.42,.75),.31), ("drop",(.18,.59,.89),.45),
                                  ("heat",(.86,.17,.018),.72), ("seal",(.75,.13,.015),.32),
                                  ("coffee",(.33,.063,.014),.25)):
        shader = result[name].node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = (*color,1)
        shader.inputs["Emission Strength"].default_value = strength
    return result


def body(m, section, filter_cut):
    p = (0,-.49)
    box("Counter", (0,0,-.1), (200,200,.16), m["stage"])
    base = box("Machine molded plinth", (0,-.04,.21), (1.97,2.34,.35 if not section else .25), m["black"], .12)
    if section:
        base.location.z = .13
    else:
        box("Red left side of chassis", (-.86,.16,1.57), (.19,1.92,2.91), m["red"], .083)
        box("Red right side of chassis", (.86,.16,1.57), (.19,1.92,2.91), m["red"], .083)
        box("Rear case", (0,1.02,1.57), (1.63,.14,2.86), m["black"], .05)
    if section:
        box("Remaining rear left rail", (-.87,.77,1.69), (.11,.67,2.72), m["red"], .05)
        box("Far rear edge", (-.64,1.03,1.63), (.48,.12,2.58), m["black"], .04)
        box("Remaining back edge of deck", (-.64,.74,2.97), (.45,.69,.16), m["red"], .05)
    else:
        box("Rounded top brow", (0,-.18,2.93), (1.78,1.98,.32), m["black"], .12)
        box("Satin fascia insert", (0,-1.15,2.95), (1.44,.065,.25), m["chrome"], .036)
        box("Control fascia", (0,-1.18,2.947), (1.28,.08,.187), m["black"], .031)
        box("Clock display", (-.28,-1.229,2.957), (.35,.016,.093), m["gun"], .016)
        for x in (.02,.19,.36,.53):
            box("Control key", (x,-1.232,2.95), (.113,.016,.062), m["gun"], .013)
        box("Molded front base lip", (0,-1.19,.24), (1.73,.11,.23), m["red"], .04)
    if not section or filter_cut:
        plate_z = .355
        lathe("Warming plate", p, [(plate_z-.031,.72),(plate_z,.72),(plate_z+.012,.0)], m["gun"])
    else:
        lathe("Warming plate far section", p, [(.45,.71),(.47,.71),(.47,.0)], m["gun"],
              start=.20*pi,end=1.21*pi)
    if section:
        box("Smoked reservoir", (-.28,.71,2.48), (1.0,.61,.72), m["polymer"], .075)
        box("Water in reservoir", (-.28,.71,2.36), (.91,.53,.46), m["cold"], .053)
        for z in (2.24,2.37,2.50,2.63):
            box("Reservoir level marks", (-.57,.396,z), (.10,.018,.012), m["cut"], .003)

    filter_profile = [(2.055,.11),(2.12,.26),(2.26,.48),(2.55,.65),(2.65,.67),(2.675,.65)]
    if filter_cut:
        lathe("Open basket wall",p,filter_profile,m["black"],start=.10*pi,end=1.16*pi)
        lathe("Pleated exposed paper",p,[(2.13,.16),(2.23,.36),(2.56,.61),(2.63,.644)],m["paper"],
              start=.10*pi,end=1.17*pi,sides=100,pleats=.017)
        lathe("Wet coffee bed",p,[(2.34,.34),(2.39,.448),(2.42,.46),(2.435,.37),(2.44,.01)],m["grounds"])
        for x,y in [(0,-.49),(-.15,-.49),(.1,-.39)]:
            lathe("Spray head boss",(x,y),[(2.824,.079),(2.873,.09),(2.889,.00)],m["black"],sides=32)
    else:
        lathe("Basket collar",p,filter_profile,m["black"],start=.10*pi if section else 0,
              end=1.16*pi if section else tau)
    lathe("Basket exit",p,[(2.048,.065),(2.088,.095),(2.111,.097)],m["gun"],sides=32)
    lathe("Glass carafe",p,[(.375,.03),(.375,.53),(.44,.64),(.60,.691),(1.17,.65),
                             (1.55,.51),(1.81,.44),(1.91,.48)],m["glass"],sides=80)
    lathe("Coffee already collected",p,[(.383,.04),(.408,.557),(.57,.647),(.80,.638),
                                         (.82,.630),(.82,.0)],m["coffee"],sides=80)
    if not filter_cut:
        lathe("Carafe collar",p,[(1.79,.444),(1.84,.469),(1.90,.478),(1.95,.43),(1.95,.08)],m["black"])
        tube("Carafe handle", [(-.39,-.64,1.82),(-.75,-.71,1.66),(-.83,-.72,1.28),
                               (-.63,-.68,.88)], .084, m["black"])
    for z in (.92,1.13,1.34):
        tube("Carafe printed graduations",[(.45,-.85,z),(.37,-.93,z)],.008,m["chrome"],square=True)


def plumbing(m, facing, valve_closeup):
    channel("Resequenced view of red inlet", INLET, .111, m["rubber"], facing, fraction=.56)
    channel("Water passage of the curved heater", HEATER, .118, m["chrome"], facing, fraction=.56)
    tube("Heating element below the water passage", [(x,y,z-.11) for x,y,z in HEATER],.051,m["heat"],square=True)
    channel("Rising tube qualitative cutaway", OUTLET, .112, m["cut"], facing, fraction=.53)
    for z in (.75,1.39,2.03,2.65):
        tube("Back half of fixed tube band",[(.66+.117*cos(a),.66+.117*sin(a),z)
             for a in [pi*.56+i*pi/16 for i in range(17)]],.013,m["chrome"])
    for x,y,z in (INLET[-1],OUTLET[0]):
        lathe("Hose clamp", (x,y), [(z-.054,.121),(z-.025,.126),(z,.123)],m["chrome"],sides=28)
    if valve_closeup:
        lathe("Valve sleeve cross section", VALVE[:2], [(.80,.121),(.82,.131),(1.02,.131),(1.04,.121)],
              m["chrome"],start=.43*pi,end=1.41*pi,sides=28)
        disc = lathe("Qualitative open or shut marker", (0, 0),
                     [(-.020,0),(-.021,.083),(.02,.083),(.021,0)],m["seal"],sides=32)
        disc.location.x, disc.location.y = VALVE[:2]
    else:
        disc = None
    return disc


def bean_set(m, rng_seed=57):
    rng = random.Random(rng_seed)
    for i in range(18):
        x, y = rng.uniform(-1.8,-1.1), rng.uniform(-1.2,-.7)
        obj = box("Roasted coffee bean", (x,y,.014), (.079,.049,.034), m["grounds"], .012)
        obj.rotation_euler.z = rng.uniform(-pi,pi)
