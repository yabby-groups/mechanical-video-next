"""Original meshes for the workshop and the ball-cam principle reconstruction."""

from math import atan2, ceil, cos, pi, sin, sqrt, tau

import bpy
from mathutils import Vector

from cinematic import finish, surface
from product_visuals import loft
from motion import CONTACT, PITCH, TRAVEL

AXIS_Z = 5.02
SOURCE = "Makita TW100D service sheet figs. 1 and 7–11, qualitative reconstruction"


def palette(*, cam_closeup=False):
    result = {}
    for name, family, color, rough in (
        ("steel", "steel", (.40, .51, .57), .38 if cam_closeup else .29),
        ("fixture_plate", "steel", (.32, .40, .46), .58),
        ("edge", "brushed_stainless", (.57, .62, .66), .23),
        ("hammer", "steel", (.56, .40, .24), .29),
        ("ball", "polished_steel", (.70, .77, .83), .21 if cam_closeup else .13),
        ("socket", "anodized_aluminium", (.060, .08, .091), .30),
        ("zinc", "zinc", (.61, .64, .57), .31),
        ("rubber", "hard_rubber", (.025, .036, .043), .47),
        ("teal", "abs", (.022, .24, .24), .35),
        ("red", "abs", (.32, .038, .024), .40),
        ("board", "coated_metal", (.059, .072, .081), .55),
        ("wall", "coated_metal", (.035, .066, .080), .67),
        ("concrete", "ceramic", (.17, .175, .168), .66),
        ("wood", "wood", (.32, .20, .12), .53),
    ):
        bump = .001 if name == "fixture_plate" or (cam_closeup and name in ("steel", "ball")) else .004
        result[name] = finish(name, family, color=color, roughness=rough,
                              grain_mm=(2.8, .42, .6), bump_mm=bump,
                              mm_per_unit=10, illustrative=True)
    for name, rgb in (("white", (.92, .93, .80)), ("cyan", (.035, .62, 1.)),
                      ("orange", (1., .30, .055)), ("amber", (.92, .65, .29))):
        result[name] = surface(name, rgb, .03, .45)
        bsdf = result[name].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = .6 if name == "white" else 1.4
    return result


def parent_at(name, at=(0, 0, 0), owner=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = owner
    obj.location = at
    return obj


def bevel(obj, width):
    if width:
        modifier = obj.modifiers.new("Machined edge radius", "BEVEL")
        modifier.width = width
        modifier.segments = 2
        obj.modifiers.new("Weighted face normals", "WEIGHTED_NORMAL")
    return obj


def mesh(name, vertices, faces, material, owner=None, width=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = owner
    return bevel(obj, width)


def box(name, at, dims, material, owner=None, width=.05):
    x, y, z = (d / 2 for d in dims)
    verts = [(i*x, j*y, k*z) for i, j, k in
             ((-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
              (-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1))]
    faces = ((3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7))
    obj = mesh(name, verts, faces, material, owner, width)
    obj.location = at
    return obj


def turned(name, profile, material, owner=None, *, angle=0., sweep=tau, sides=80,
           width=.022, groove=None):
    """Revolve a closed radial section about X. Open sectors have solid cut faces."""
    closed = abs(sweep - tau) < 1.e-6
    total = sides if closed else sides + 1
    verts = []
    for x, radius in profile:
        for j in range(total):
            a = angle + sweep * j / sides
            r = groove(x, a, radius) if groove else radius
            verts.append((x, r*cos(a), r*sin(a)))
    faces = []
    for ring in range(len(profile)):
        a, b = ring * total, (ring + 1) % len(profile) * total
        for j in range(sides):
            k = (j + 1) % total
            faces.append((a+j, b+j, b+k, a+k))
    if not closed:
        faces += [tuple(i * total for i in range(len(profile))),
                  tuple(i * total + sides for i in reversed(range(len(profile))))]
    obj = mesh(name, verts, [face[::-1] for face in faces], material, owner, width)
    for polygon in obj.data.polygons:
        polygon.use_smooth = closed and sides > 12
    return obj


def tube(name, left, right, outer, inner, material, owner=None, **options):
    return turned(name, [(left, inner), (left, outer), (right, outer), (right, inner)],
                  material, owner, **options)


def sphere(name, at, radius, material, owner):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius)
    obj = bpy.context.object
    obj.name = name
    obj.parent = owner
    obj.location = at
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def line(name, points, radius, material, owner=None):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for dst, xyz in zip(spline.points, points):
        dst.co = (*xyz, 1)
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = owner
    return spline.points


def arrows(name, points, material, owner=None, radius=.029):
    line(name, points, radius, material, owner)
    start, end = map(Vector, points[-2:])
    direction = (end - start).normalized()
    side = direction.cross(Vector((0, 1, .68))).normalized()
    bottom = end - direction * (radius * 6)
    for sign in (-1, 1):
        line(name + " tip", [end, bottom + sign * radius * 3 * side], radius, material, owner)


def spring(owner, material):
    segments = 180
    # Winding sits outside the drive spindle, supported at both ends by washers.
    points = line("Compression spring", [(0., 0., 0.)] * (segments + 1), .054, material, owner)
    def wind(travel):
        for index, point in enumerate(points):
            u = index / segments
            angle = u * 5.2 * tau
            point.co = (-2.43 + u * (1.40 - travel), 1.10*cos(angle), 1.10*sin(angle), 1.)
    return wind


def socket(owner, m):
    profile = [(2.88,.482,4), (2.36,.482,4), (2.36,.92,0), (2.49,.97,0),
               (2.97,.97,0), (3.13,1.10,0), (4.43,1.10,0), (4.48,1.05,0),
               (4.48,.735,6), (3.54,.735,6), (3.54,.491,0), (2.88,.491,0)]
    segments = 96
    vertices = []
    for x, r, faces in profile:
        for i in range(segments):
            a = tau*i/segments
            # Align the drive square with the machined flats. The hex well
            # shares its angular datum with the nut on the screw.
            phase = 0. if faces == 4 else pi/6
            radius = r/cos((a-phase+pi/faces) % (tau/faces) - pi/faces) if faces else r
            vertices.append((x,radius*cos(a),radius*sin(a)))
    faces = []
    for k in range(len(profile)):
        lo, hi = k*segments, (k+1)%len(profile)*segments
        for j in range(segments):
            n = (j+1) % segments
            faces.append((lo+j,lo+n,hi+n,hi+j))
    mesh("Square and six-point recess in impact socket", vertices, faces, m["socket"], owner,.022)
    for x in (3.21, 4.38):
        tube("Socket machining line", x, x+.025, 1.102, 1.098, m["steel"], owner, width=0)
    # The paint stripe lives on the outside of the socket and shares its rotation.
    a = 2.15
    tube("White paint on socket", 3.27, 4.33, 1.107, 1.102, m["white"], owner,
         angle=a-.065, sweep=.13, sides=4, width=0)
    # Fixed datum behind the paint stripe is attached to the bench, not the housing.


def housing(owner, m):
    loft("Moulded motor housing", [(-10.4,0,0,.91,.9,.91), (-10.12,0,0,1.59,1.39,1.33),
         (-9.4,0,0,1.88,1.50,1.56), (-7.40,0,0,1.99,1.48,1.60),
         (-5.10,0,0,1.87,1.66,1.59), (-3.78,0,0,1.68,1.52,1.49)],
         m["teal"], parent=owner, source=SOURCE)
    box("Grip with rubber overmold", (-7.75,0,-2.10), (2.65,2.06,3.22), m["rubber"], owner, .55)
    box("Lower grip collar", (-7.94,0,-3.50), (2.98,2.30,.69), m["teal"], owner, .30)
    box("Battery case", (-7.86,0,-4.20), (3.82,2.57,.98), m["rubber"], owner, .29)
    box("Trigger", (-6.44,0,-1.46), (.75,1.08,.71), m["rubber"], owner, .17)
    box("Reversing slide", (-6.08,-1.60,-.66), (.58,.37,.23), m["red"], owner, .07)
    for side in (-1, 1):
        for row in range(5):
            box("Motor vent", (-9.48 + row*.32, side*(1.84+row*.023), .57+row*.017),
                (.16,.15,.59), m["rubber"], owner, .055)
        box("Housing panel seam", (-7.05,side*1.95,.02), (2.31,.09,.065), m["rubber"], owner, .025)


def cam_groove(x, angle, radius):
    # Swept rounded recess around the two symmetric ball paths.
    a = abs((angle + pi/2) % pi - pi/2)
    nearest = min((x + .22 + TRAVEL * i / 26)**2 + (.68*(a - .415*i/26))**2
                  for i in range(27))
    return radius - .18 * sqrt(max(0., 1 - nearest/.25**2))


def hammer_groove(x, angle, radius):
    if radius > 1.:
        return radius
    a = abs((angle + pi/2) % pi - pi/2)
    nearest = min((x + .22)**2 + (.92*(a - CONTACT - .415*i/26))**2 for i in range(27))
    return radius + .13 * sqrt(max(0., 1 - nearest/.29**2))


def mechanism(owner, m, mode):
    drive = parent_at("Motor spindle", owner=owner)
    hammer = parent_at("Slotted hammer", owner=owner)
    anvil = parent_at("Anvil and socket drive", owner=owner)
    if mode == "outer":
        housing(owner, m)
        turned("Cast metal gear and hammer case", [(-3.80,1.32), (-3.80,1.76),(-1.42,1.77),
               (.55,1.70), (1.53,1.36), (2.08,1.04), (2.18,.86), (2.18,.73),
               (.52,.66), (-2.64,1.49), (-3.80,1.49)], m["edge"], owner)
        tube("Elastomer nose guard", 1.6, 2.2, 1.10, .85, m["rubber"], owner)
    else:
        if mode == "cut":
            housing(owner, m)
            turned("Sectioned front case", [(-3.80,1.60), (-3.80,1.76),(-1.42,1.77),
                   (.55,1.70), (1.53,1.36), (2.08,1.04), (2.18,.86), (2.18,.73),
                   (1.90,.73), (.52,1.52), (-2.64,1.55)], m["edge"], owner,
                   angle=-1.14, sweep=pi*.68, sides=40)
        tube("Front sleeve bearing", 1.43, 2.17, .73, .52, m["zinc"], owner)
        axials = [-2.51 + (2.91*i/77) for i in range(78)]
        outer = [(x, .69) for x in axials] if mode == "cam" else [(-2.51,.69),(.40,.69)]
        profile = [(-2.51,.30), *outer, (.40,.30)]
        turned("Spindle with paired cam grooves", profile, m["steel"], drive, sides=100,
               width=0 if mode=="cam" else .036, groove=cam_groove if mode=="cam" else None)
        tube("Gear carrier shoulder", -2.91,-2.47,1.28,.66,m["steel"], drive)
        tube("Return spring rear abutment", -2.52,-2.42,1.34,.69,m["edge"], drive)
        if mode == "cam":
            bore = [(.55-1.57*i/54,.89) for i in range(55)]
            turned("Hammer collar section with internal tracks",
                   [(-1.02,1.47),(.55,1.47),*bore],m["hammer"],hammer,
                   angle=-.67, sweep=pi*.76, sides=65, width=0, groove=hammer_groove)
        else:
            tube("Hammer collar", -1.02,.55,1.47,.985,m["hammer"],hammer)
        tube("Hammer thrust washer", -1.13,-1.06,1.34,.92,m["steel"],hammer)
        for j in range(24):
            a = j * tau/24
            sphere("Thrust bearing ball", (-.92,1.14*cos(a),1.14*sin(a)), .15,m["ball"],hammer)
        for j in range(2):
            angle = j * pi
            tube("Hammer jaw", .52,1.193,1.40,.78,m["hammer"],hammer,
                 angle=angle-.26, sweep=.52, sides=12, width=.015)
            tube("Anvil jaw", .642,1.315,1.26,.77,m["edge"],anvil,
                 angle=angle-.24, sweep=.48, sides=12, width=.015)
        tube("Anvil tail pilot", -.04,1.21,.294,.015,m["edge"],anvil)
        tube("Anvil web", 1.26,1.39,1.26,.011,m["edge"],anvil)
        tube("Anvil neck", 1.35,2.37,.51,.01,m["steel"],anvil)
    box("3/8 inch drive square", (2.51,0,0), (.68,.95,.95),m["edge"],anvil,.033)
    socket(anvil, m)
    balls = [] if mode == "outer" else [
        sphere("4.8 mm cam ball", (0,0,0), .24,m["ball"],owner) for _ in range(2)]
    wind = spring(owner, m["edge"]) if balls else None

    def pose(state, x_offset=0.):
        owner.location.x = state.feed + x_offset
        drive.rotation_euler.x = state.drive
        # Offset the contact plane for the painted socket's natural landing angle.
        hammer.rotation_euler.x = state.hammer
        hammer.location.x = -state.travel
        anvil.rotation_euler.x = state.output
        if balls:
            wind(state.travel)
            for n, ball in enumerate(balls):
                angle = (state.drive + state.hammer + state.side*CONTACT) / 2 + n*pi
                ball.location = (-.22-state.travel, .75*cos(angle), .75*sin(angle))
    return pose, (drive, hammer, anvil, balls)


def plate(name, x0, x1, y, z, hole, material, owner=None, cut=False):
    # Real through-hole between rectangular planar bearing faces.
    sides = 64
    angles = [(pi if cut else 0) + i*(pi if cut else tau)/sides
              for i in range(sides + int(cut))]
    total = len(angles)
    vertices = []
    for x, inner in ((x0, True), (x0, False), (x1, False), (x1, True)):
        for a in angles:
            r = hole if inner else min(y/max(abs(cos(a)),1.e-6), z/max(abs(sin(a)),1.e-6))
            vertices.append((x, r*cos(a), r*sin(a)))
    faces = []
    for ring in range(4):
        i, j = ring*total, ((ring+1)%4)*total
        for n in range(sides):
            k = (n+1)%total
            faces.append((i+n, i+k, j+k,j+n))
    if cut:
        faces += [tuple(i*total for i in range(4)), tuple(i*total+sides for i in reversed(range(4)))]
    return mesh(name, vertices, faces, material, owner, .023)


def thread_radius(x, angle):
    crest_distance = abs(((x-3.30)/PITCH-angle/tau+.5) % 1-.5)
    crest_height = .50 - sqrt(3) * PITCH * max(0, crest_distance-.0625)
    return max(.408, crest_height)


def nut(owner, m, left=4.08, right=4.79, thick=.83, cut=False):
    if cut:
        def section_radius(x, angle, radius):
            if radius < thick:
                return thread_radius(x, angle) + .007
            return thick * cos(pi / 6) / cos(angle % (pi / 3) - pi / 6)

        stations = ceil((right-left) / PITCH * 24)
        bore = [(right-(right-left)*i/stations,.54) for i in range(stations+1)]
        return turned("Section of threaded hex nut", [(left,thick),(right,thick),*bore],
                      m["zinc"],owner,angle=pi,sweep=pi,sides=36,width=0,
                      groove=section_radius)
    return tube("Hex nut", left,right,thick,.54,m["zinc"],owner,sides=6,width=.05)


def thread(owner, mat, start, end, pitch=.155, radius=.52, half=False):
    turns = (end - start) / pitch
    segments = max(1, int(turns * 44))
    path = [(start + (end - start)*j/segments,
             radius*cos(turns*tau*j/segments), radius*sin(turns*tau*j/segments))
             for j in range(segments + 1)]
    if half:
        for j in range(0, segments, 44):
            line("Thread visible at section", path[j:j+23], .027, mat, owner)
    else:
        line("Right-hand helical thread", path, .028, mat, owner)


def joint(m, *, cut=False):
    root = parent_at("Fixed clamp assembly", (0,0,AXIS_Z))
    front = plate("Front clamped steel plate",4.79,5.45,2.40,1.94,.58,m["fixture_plate"],root,cut)
    back = plate("Rear clamped steel plate",5.45,6.20,2.30,1.79,.58,m["edge"],root,cut)
    bolt = parent_at("Bolt shank and head", owner=root)
    if cut:
        start, end = 3.30, 5.62
        stations = ceil((end-start) / PITCH * 24)
        profile = [(start,.001)]
        profile.extend((start+(end-start)*i/stations,.50) for i in range(stations+1))
        profile.extend([(6.21,.50),(6.21,.001)])

        def thread_flanks(x, angle, radius):
            if radius < .49 or x > end:
                return radius
            runout = min(1., (end-x)/PITCH)
            return .50 + (thread_radius(x, angle)-.50)*runout

        turned("Bolt shank with right-hand thread flanks", profile,m["steel"],bolt,
               sides=72,width=0,groove=thread_flanks)
    else:
        tube("Quiet shank",3.30,6.21,.495,.001,m["steel"],bolt)
        thread(bolt,m["edge"],3.32,5.62)
    tube("Bolt head",6.20,6.78,.91,.001,m["steel"],bolt,sides=6, width=.07)
    if not cut:
        box("Bench vise foot", (5.52, 0, .23), (4.25,5.7,.46), m["rubber"],width=.12)
        box("Bench vise body", (5.90, 0, 1.64), (2.75,4.65,2.96), m["board"],width=.14)
        box("Vise jaw guard", (5.79,-2.27,2.76), (3.44,.43,.79),m["steel"],width=.075)
        box("Fixed datum on fixture", (4.71,-1.36,AXIS_Z-.79), (.11,.08,.56),m["amber"],width=.012)
    return root, bolt, front, back


def workshop(m, wide=True):
    box("Industrial worktop", (0,1,-.24), (34,18,.46),m["board"],width=.12)
    box("Warm hardwood edge", (0,-7.98,-.39), (34,.38,.43),m["wood"],width=.07)
    box("Concrete wall", (0,9,4.0), (42,.55,12),m["wall"],width=.035)
    if wide:
        for x in (-15.,-8.,-1.,6.,13.):
            box("Wall joint", (x,8.70,5.4), (.055,.025,12),m["rubber"],width=.003)
        box("Back lit shelf", (-3.,7.6,4.05), (21.,2.1,.29),m["wood"],width=.06)
        for n, (x,r) in enumerate(((-9.5, .89),(-7.15,.68),(1.7,.54),(3.45,.63),(4.98,.9))):
            slug = parent_at("Bench spare socket",(x,5.25+n*.36,r))
            slug.rotation_euler.y = pi/2
            tube("Spare deep socket",-r,r,.60*r,.43*r,m["socket"],slug)
        for x in (-14.2, -2.72, 8.74, 14.25):
            box("Fixture slot",(x,3.0,.006),(.075,3,.016),m["rubber"],width=0)


def ratchet(owner, m):
    handle = parent_at("Click handle and spring housing", owner=owner)
    tube("Ratchet head", -.76,-.19,.84,.15,m["edge"],owner,sides=48)
    tube("Ratchet bezel", -.80,-.75,.73,.18,m["socket"],owner,sides=48)
    box("Square ratchet drive", (-.15,0,0),(.36,.95,.95),m["edge"],owner,.052)
    # Six-point well, with a circular exterior and a recessed square behind it.
    verts = []
    rings = ((-.16,.484,4),(-.16,1.,0),(.77,1.,0),(.77,.735,6),(.10,.735,6),(.10,.484,4))
    for x,r,sides in rings:
        phase = pi/6 if sides == 6 else 0.
        for i in range(96):
            a = i*tau/96
            rad = r/cos((a-phase+pi/sides) % (tau/sides) - pi/sides) if sides else r
            verts.append((x,rad*cos(a),rad*sin(a)))
    faces = [(r*96+i, r*96+(i+1)%96, (r+1)%len(rings)*96+(i+1)%96, (r+1)%len(rings)*96+i)
             for r in range(len(rings)) for i in range(96)]
    mesh("Manual socket and hex well", verts, faces, m["socket"], owner, .017)
    box("Torque wrench hinge", (-.45,0,1.12),(.40,.42,.61),m["edge"],owner,.12)
    box("Calibrated steel handle",(-.45,0,3.65),(.40,.51,4.93),m["edge"],handle,.13)
    box("Grip adjustment sleeve",(-.45,0,6.29),(.73,.85,1.72),m["rubber"],handle,.23)
    for i in range(8):
        box("Handle grip ribs",(-.45,0,5.61+i*.172),(.75,.87,.042),m["socket"],handle,.018)
    return handle
