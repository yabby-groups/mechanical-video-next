"""Original Blender geometry using the drivetrain pitch-line dimensions."""

from math import cos, pi, sin, tau

import bpy
import numpy as np
from mathutils import Vector

from cinematic import surface
from motion import FRONT, LINKS, PITCH, TEETH, plane, radius


def palette():
    return {
        "frame": surface("Marine teal enamel", (.023, .112, .137), .65, .29),
        "cage": surface("Graphite anodized alloy", (.072, .104, .127), .67, .29),
        "bright": surface("Ground nickel steel", (.50, .59, .62), .79, .26),
        "silver": surface("Stamped steel", (.29, .34, .37), .79, .33),
        "dark": surface("Molded pulley composite", (.042, .052, .060), .16, .37),
        "tire": surface("Tire rubber", (.021, .028, .037), .03, .61),
        "floor": surface("Slate cyclorama", (.047, .074, .113), .14, .62),
        "gold": surface("Amber chain outer plates", (.65, .285, .064), .64, .28),
        "inner": surface("Nickel bronze inner plates", (.42, .205, .082), .71, .31),
        "cyan": surface("Ceramic blue inspection highlights", (.045, .71, .77), .35, .24),
        "ghost": surface("Pale steel reference lines", (.28, .57, .67), .49, .37),
        "spring": surface("Spring steel copper finish", (.72, .325, .08), .72, .29),
    }


def mesh(name, vertices, faces, material=None, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    if material:
        data.materials.append(material)
    return obj


def pivot(name, location=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = location
    return obj


def bevel(obj, width):
    mod = obj.modifiers.new("Machined edge", "BEVEL")
    mod.width = width
    mod.segments = 2
    mod = obj.modifiers.new("Weighted surface normals", "WEIGHTED_NORMAL")
    mod.keep_sharp = True
    return obj


def profile(name, outline, depth, material, parent=None, y=0., edge=.007):
    size = len(outline)
    vertices = [(x, y+side*depth/2, z) for side in (-1, 1) for x, z in outline]
    faces = [tuple(range(size)), tuple(reversed(range(size, 2*size)))]
    faces.extend((i, i+size, (i+1)%size+size, (i+1)%size) for i in range(size))
    obj = mesh(name, vertices, faces, material, parent)
    return bevel(obj, edge) if edge else obj


def cylinder(name, location, rad, depth, material, parent=None, vertices=32, edge=.004):
    outline = [(rad*cos(tau*i/vertices), rad*sin(tau*i/vertices)) for i in range(vertices)]
    obj = profile(name, outline, depth, material, parent, edge=edge)
    obj.location = location
    return obj


def tube(name, points, rad, material, parent=None, cyclic=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 1
    data.bevel_depth = rad
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(points)-1)
    for vertex, p in zip(spline.points, points, strict=True):
        vertex.co = (*p, 1.)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    data.materials.append(material)
    return obj


def ring(name, center, rad, section, material, parent=None, count=96):
    x, y, z = center
    return tube(name, [(x+rad*cos(tau*i/count), y, z+rad*sin(tau*i/count))
                       for i in range(count)], section, material, parent, True)


def lathe(name, sections, material, parent=None, count=96):
    vertices = [(r*cos(tau*i/count), y, r*sin(tau*i/count))
                for r, y in sections for i in range(count)]
    faces = []
    for j in range(len(sections)):
        a = j*count
        b = (j+1)%len(sections)*count
        for i in range(count):
            n = (i+1)%count
            faces.append((a+i, b+i, b+n, a+n))
    obj = mesh(name, vertices, faces, material, parent)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def tooth_wheel(name, teeth, y, material, parent, hole, *, depth=.017, phase=0.):
    pitch_radius = radius(teeth)
    outline = []
    # Rollers occupy the valleys and the pointed sections fit between adjacent rollers.
    for i in range(teeth):
        for offset, delta in ((.08,-.034), (.28,-.009), (.40,.022), (.64,.022), (.80,-.006), (.94,-.032)):
            angle = tau*(i+offset)/teeth + phase
            outline.append(((pitch_radius+delta)*cos(angle), (pitch_radius+delta)*sin(angle)))
    if hole <= 0:
        return profile(name, outline, depth, material, parent, y=y, edge=.002)
    size = len(outline)
    bore = [(hole*cos(tau*i/size+phase),hole*sin(tau*i/size+phase)) for i in range(size)]
    vertices = [(x,y+s*depth/2,z) for s in (-1,1) for contour in (outline,bore) for x,z in contour]
    faces = []
    for i in range(size):
        n = (i+1)%size
        faces += [(i,n,n+size,i+size), (i+2*size,i+3*size,n+3*size,n+2*size),
                  (i,i+2*size,n+2*size,n), (i+size,n+size,n+3*size,i+3*size)]
    return bevel(mesh(name,vertices,faces,material,parent), .002)


def spokes(name, parent, material):
    vertices, faces = [], []
    for i in range(28):
        a = tau*i/28
        hub = a + (.25 if i%4 in (0,1) else -.25)
        y = .39 if i%2 else -.49
        p = Vector((.22*cos(hub),y,.22*sin(hub)))
        q = Vector((3.14*cos(a),0,3.14*sin(a)))
        x = (q-p).normalized().cross(Vector((0,1,0))).normalized()*.008
        z = (q-p).normalized().cross(x)
        base = len(vertices)
        for point in (p,q):
            for j in range(4):
                vertices.append(point + x*cos(j*pi/2) + z*sin(j*pi/2))
        for j in range(4):
            n = (j+1)%4
            faces.append((base+j,base+n,base+4+n,base+4+j))
    return mesh(name, vertices, faces, material, parent)


def bicycle(m, *, front=True, wheel_visible=True):
    wheel = pivot("Rear wheel")
    cassette = pivot("Cassette stack")
    frame = pivot("Fixed rear axle and bicycle rear triangle")
    chainring = pivot("32T crankset", FRONT)
    if wheel_visible:
        lathe("Rear tire", [(3.10,-.16),(3.19,-.25),(3.38,-.25),(3.52,-.16),(3.56,0),
                            (3.52,.16),(3.38,.25),(3.19,.25),(3.10,.16)], m["tire"], wheel)
        lathe("Alloy rim", [(3.04,-.14),(3.08,-.20),(3.22,-.20),(3.23,.20),
                           (3.08,.20),(3.04,.14)], m["cage"], wheel)
        for y in (-.23,.23):
            ring("Sidewall bead", (0,y,0), 3.29,.014,m["frame"],wheel)
        spokes("Crossed stainless spokes", wheel, m["silver"])
    cylinder("Hub shell", (0,-.08,0), .20, 1.14,m["cage"],wheel)
    for y in (-.50,.40):
        cylinder("Hub flange", (0,y,0),.26,.07,m["silver"],wheel)
    cylinder("Cassette spline core", (0,-.80,0),.212,.44,m["dark"],cassette)
    tooth_rows = []
    for i, teeth in enumerate(TEETH):
        y = plane(i)
        gear = tooth_wheel(f"{teeth} tooth row",teeth,y,m["bright"],cassette,.205,
                           phase=i*.04)
        gear.data.materials.append(m["cyan"])
        tooth_rows.append(gear)
        if i >= 4:
            for j in range(5):
                a = tau*j/5 + i*.17
                ring("Stamped carrier join", (.26*cos(a), y-.013,.26*sin(a)),.047,.012,m["cage"],cassette,20)
    cylinder("Axle end cap", (0,-1.083,0),.105,.165,m["silver"],frame)
    cylinder("Cassette lockring", (0,-1.043,0),.19,.055,m["cage"],cassette)
    ring("Lockring trim", (0,-1.074,0),.145,.008,m["bright"],cassette,48)
    for sign in (-1,1):
        y = sign*.77
        tube("Raised chainstay", [(.06,y,.035),(.57,sign*.82,.018),(1.43,sign*.77,.044),
                                  (2.56,sign*.52,.061),(4.38,sign*.36,.064)], .113,m["frame"],frame)
        tube("Seat stay", [(.08,y,.1),(1.36,sign*.66,1.89),(2.84,sign*.25,4.48)],
             .094,m["frame"],frame)
    tube("Seat tube", [(4.35,0,.06),(3.01,0,5.12)],.21,m["frame"],frame)
    tube("Down tube", [(4.35,0,.06),(7.44,0,3.42)],.251,m["frame"],frame)
    if front:
        tooth_wheel("32T front chainring",32,0,m["silver"],chainring,.45,depth=.026)
        for j in range(4):
            a = tau*j/4
            tube("Chainring spider", [(0,.032,0),(.51*cos(a),.032,.51*sin(a))],.056,m["cage"],chainring)
            cylinder("Chainring boss", (.5*cos(a),-.020,.5*sin(a)),.055,.073,m["bright"],chainring,20)
        tube("Crank arm", [(.0,-.095,0),(.87,-.23,-1.40)],.093,m["cage"],chainring)
        cylinder("Pedal axle", (.87,-.35,-1.4),.05,.31,m["silver"],chainring)
    plate = [(-.15,.13),(.23,.15),(.32,.02),(.22,-.21),(.10,-.43),
             (-.085,-.49),(-.22,-.37),(-.21,-.12)]
    profile("Rear dropout and hanger",plate,.135,m["cage"],frame,y=-.79,edge=.022)
    cylinder("Hanger shoulder", (0,-.89,-.365),.119,.10,m["silver"],frame)
    return wheel, cassette, chainring, frame, tooth_rows


def derailleur(m, reveal=False):
    knuckle = pivot("Lower knuckle and clutch housing")
    cage = pivot("Spring-loaded cage pivot", parent=knuckle)
    guide = pivot("Upper guide pulley")
    lower = pivot("Lower tension pulley", parent=cage, location=(-.115,0,-.84))
    left = pivot("Parallel front link")
    right = pivot("Parallel back link")
    for arm in (left,right):
        profile("Forged parallelogram link",
                [(-.10,0),(-.075,-.90),(-.02,-1.04),(.065,-1.01),(.097,-.90),(.109,0)],
                .106,m["cage"],arm,edge=.024)
        for z in (0,-1):
            cylinder("Link pivot pin", (0,0,z),.105,.137,m["silver"],arm,24)
    outline = [(-.255,.046),(-.201,.183),(-.084,.226),(.124,.202),(.226,.066),
               (.198,-.123),(.096,-.208),(-.081,-.181),(-.231,-.121)]
    profile("Lower knuckle",outline,.24,m["cage"],knuckle,y=.092,edge=.031)
    cover = cylinder("Stabilizer cover", (0,-.151,0),.179,.134,m["dark"],knuckle,48, .014)
    cylinder("Stabilizer cover retaining screw", (.063,-.226,.059),.019,.026,m["silver"],knuckle,16)
    profile("Stabilizer lever", [(.04,.10),(.07,.23),(.17,.25),(.19,.22),
                                (.12,.11)],.035,m["ghost"],knuckle,y=-.234)
    outer = [(-.265,.097),(-.18,.184),(.02,.168),(.139,.05),(.083,-.296),
             (.041,-.627),(.079,-.814),(.046,-.971),(-.067,-1.041),(-.218,-1.023),
             (-.303,-.925),(-.31,-.841),(-.244,-.710),(-.208,-.49),(-.254,-.204)]
    for y, material in ((-.104,m["cage"]),(.104,m["silver"])):
        profile("Long cage side plate",outer,.034,material,cage,y=y,edge=.015)
    for gear, name in ((guide, "Guide"), (lower,"Tension")):
        tooth_wheel(name+" pulley teeth",11,0,m["dark"],gear,0.,depth=.060)
        cylinder(name+" bearing cap", (0,-.128,0),.067,.060,m["silver"],gear,32)
        ring(name+" pulley face", (0,-.039,0),.124,.010,m["ghost"],gear,48)
    cylinder("Cage pivot collar", (0,-.115,0),.105,.12,m["bright"],cage)
    pin = cylinder("Cage pivot shaft", (0,-.32,0),.057,.57,m["bright"],cage)
    clutch = cylinder("Stabilizer one-way clutch drum", (0,-.315,0),.105,.075,m["silver"],cage)
    band_segments = 52
    band = tube("Friction band around the clutch drum",
                [(.117*cos(3*pi/4+1.65*pi*i/(band_segments-1)), -.315,
                  .117*sin(3*pi/4+1.65*pi*i/(band_segments-1))) for i in range(band_segments)],
                .014,m["cyan"],knuckle)
    spring_points = [(.105*cos(tau*4.8*i/110), -.15-.024*i/110-.018*i/4.8,
                      .105*sin(tau*4.8*i/110)) for i in range(111)]
    spring = tube("Cage torsion spring", spring_points,.013,m["spring"],cage)
    cylinder("Spring fixed seat", (0,-.141,0),.137,.035,m["cage"],knuckle)
    for part in (clutch,band,spring,pin):
        part.hide_render = not reveal
    return knuckle, cage, guide, lower, left, right, cover, spring, clutch, band


def link_template(outer):
    vertices, faces, slots = [], [], []

    def solid(outline, y0, y1, slot):
        base = len(vertices)
        size = len(outline)
        vertices.extend((x,y,z) for y in (y0,y1) for x,z in outline)
        faces.extend([tuple(base+j for j in range(size)),tuple(base+size+j for j in reversed(range(size)))])
        for j in range(size):
            n = (j+1)%size
            faces.append((base+j,base+size+j,base+size+n,base+n))
        slots.extend([slot]*(size+2))

    plate = [(-.039,.001),(-.031,.027),(-.015,.039),(.012,.038),
             (.040,.025),(.087,.025),(.115,.038),(.142,.039),(.158,.027),
             (.166,.001),(.159,-.026),(.144,-.038),(.115,-.037),(.087,-.024),
             (.040,-.024),(.012,-.037),(-.015,-.038),(-.030,-.027)]
    half = .035 if outer else .025
    solid(plate,-half-.009,-half,0)
    solid(plate,half,half+.009,0)
    rad = .021 if outer else .035
    roller = [(rad*cos(tau*i/10),rad*sin(tau*i/10)) for i in range(10)]
    for x in (0., .127):
        solid([(a+x,b) for a,b in roller],-half-.013 if outer else -half,
              half+.013 if outer else half,1)
    return np.array(vertices,dtype=np.float32),faces,slots


class Chain:
    def __init__(self, m):
        self.parts = []
        for style in (0,1):
            tmpl, faces, slots = link_template(style == 0)
            count = LINKS//2
            obj = mesh(("Outer","Inner")[style]+" chain plates and rollers",[(0,0,0)]*(count*len(tmpl)),
                       [tuple(j+i*len(tmpl) for j in face) for i in range(count) for face in faces])
            for material in (m["gold"] if style == 0 else m["inner"],m["bright"],m["cyan"]):
                obj.data.materials.append(material)
            for i, face in enumerate(obj.data.polygons):
                face.material_index = 2 if style == 0 and i < len(faces) and slots[i] == 0 else slots[i%len(faces)]
            self.parts.append((obj,tmpl))
        self.marker = pivot("Indexed chain roller")
        self.marker.hide_render = True

    def pose(self, path, feed):
        # Each pin is indexed around the same closed loop. A small tessellation correction
        # keeps the indexed seam closed at every frame.
        points = np.array([path.point(feed + i*path.distances[-1]/LINKS) for i in range(LINKS)],
                          dtype=np.float32)
        self.marker.location = points[0]
        d = np.roll(points,-1,axis=0)-points
        longitudinal = d/PITCH
        normals = np.cross(longitudinal,(0,1,0))
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        lateral = np.cross(normals,longitudinal)
        lateral /= np.linalg.norm(lateral,axis=1)[:,None]
        for i, (obj, tmpl) in enumerate(self.parts):
            axes = np.stack((longitudinal[i::2],lateral[i::2],normals[i::2]), axis=1)
            vertices = np.matmul(tmpl,axes)+points[i::2,None,:]
            obj.data.vertices.foreach_set("co",np.asarray(vertices,dtype=np.float32).reshape(-1))
            obj.data.update()
