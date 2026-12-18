"""Photo-based Y2A498010 exterior and HB-M8000 installation, in units of 10 mm."""

from math import cos, pi, sin

import bpy
from mathutils import Vector

from cinematic import surface

OPEN = -166*pi/180
CLOSED = -13*pi/180
HIGH_POINT = -21*pi/180
ECCENTRICITY = .086
CAM_RADIUS = .41
CAM_SEAT = -.73
CAM_CONTACT_DEPTH = .30
LEFT_FACE = -5.55
RIGHT_FACE = 5.55
LEFT_CLEARANCE = .058
RIGHT_CLEARANCE = .049
TIP = (.18, -1.23, 5.02)
THREAD_LEAD = .08


def cam_offset(angle):
    return ECCENTRICITY*cos(angle-HIGH_POINT)


def cam_travel(angle):
    return cam_offset(angle)-cam_offset(OPEN)


def skin(name, rings, material, *, open_section=False, close_ends=False, bevel=0, smooth=True):
    width = len(rings[0])
    faces = []
    for ring in range(len(rings)-(0 if close_ends else 1)):
        a = ring*width
        b = (ring+1)*width % (len(rings)*width)
        for i in range(width-int(open_section)):
            j = (i+1) % width
            faces.append((a+i, a+j, b+j, b+i))
    if open_section and close_ends:
        faces.extend([tuple(range(0, len(rings)*width, width)),
                      tuple(reversed(range(width-1, len(rings)*width, width)))])
    elif not close_ends:
        faces.extend([tuple(reversed(range(width))), tuple(range((len(rings)-1)*width, len(rings)*width))])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([vertex for ring in rings for vertex in ring], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    if smooth:
        for face in mesh.polygons[:len(faces)-2]:
            face.use_smooth = True
    if bevel:
        modifier = obj.modifiers.new("Rounded manufacturing edges", "BEVEL")
        modifier.width, modifier.segments = bevel, 3
        obj.modifiers.new("Surface normals", "WEIGHTED_NORMAL")
    return obj


def turned(name, profile, material, *, section=False, harmonic=0, teeth=0, samples=80):
    """Lathe about the axle, with lobes or serrations where reference shows them."""
    sweep = pi if section else 2*pi
    rings = []
    for station in profile:
        x, radius = station[:2]
        relief = station[2] if len(station) > 2 else 0
        ring = []
        for i in range(samples+int(section)):
            a = sweep*i/samples
            r = radius + relief*cos(harmonic*a)
            if teeth:
                r += teeth*(1 if i % 4 in (1, 2) else 0)
            ring.append((x, r*sin(a), r*cos(a)))
        rings.append(ring)
    obj = skin(name, rings, material, open_section=section, close_ends=True, smooth=not teeth)
    for i, station in enumerate(profile):
        if station[0] == profile[(i+1) % len(profile)][0]:
            for face in obj.data.polygons[i*samples:(i+1)*samples]:
                face.use_smooth = False
    return obj


def empty(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    return obj


def wire(name, points, radius, material):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth, data.bevel_resolution = radius, 2
    spline = data.splines.new('POLY')
    spline.points.add(len(points)-1)
    for target, point in zip(spline.points, points, strict=True):
        target.co = (*point, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    return obj


def lettering(name, text, size, position, rotation, material, parent=None):
    font = bpy.data.curves.new(name, 'FONT')
    font.body, font.size = text, size
    font.align_x, font.align_y = 'CENTER', 'CENTER'
    font.extrude = .0005
    obj = bpy.data.objects.new(name, font)
    bpy.context.collection.objects.link(obj)
    obj.parent, obj.location, obj.rotation_euler = parent, position, rotation
    font.materials.append(material)
    return obj


def dropout(side, material, section):
    # Side view follows the open slot on standard 9 mm QR fork ends.
    yz = [(-.61, -.71), (-.475, -.69), (-.475, -.04), (-.43, .15), (-.31, .31),
          (-.15, .423), (0, .454), (.15, .423), (.31, .31), (.43, .15), (.475, -.04),
          (.475, -.69), (.63, -.67), (.84, -.45), (.94, -.17), (.88, .45), (.62, 1.50),
          (-.66, 1.50), (-.89, .55), (-.91, -.35), (-.77, -.59)]
    if section:
        yz = yz[7:18] + [(0, 1.50)]
    xs = (side*5, side*5.55)
    obj = skin("Open fork end", [[(x, y, z) for y, z in yz] for x in xs],
               material, bevel=.035)
    # The small retaining lips are cast into the tips, on the outboard faces.
    for y in (-.66, .66):
        if section and y < 0:
            continue
        wire("Secondary retention lip", [(side*5.56, y, -.57),
             (side*5.58, y*1.08, -.42), (side*5.58, y*1.1, -.23)], .072, material)
    return obj


def wheel_and_fork(coat, dark, steel, hub, section):
    context = []
    for side in (-1, 1):
        context.append(dropout(side, coat, section))
        if not section:
            rings = []
            for z, x, y, rx, ry in [
                (.86, 5.25, .02, .34, .63), (1.58, 5.28, .03, .39, .68),
                (4.80, 5.50, .47, .55, .82), (12, 5.57, 1.9, .81, 1.15),
                (24, 5.37, 4.3, 1.1, 1.43), (33, 4.78, 5.7, 1.27, 1.61),
                (38, 4.02, 5.96, 1.27, 1.63),
            ]:
                rings.append([(side*x+rx*cos(i*pi/16), y+ry*sin(i*pi/16), z) for i in range(32)])
            context.append(skin("Tapered steel fork blade", rings, coat))
        locknut = [(side*3.86, .47), (side*3.87, .79), (side*4.04, .87),
                   (side*4.76, .88), (side*4.80, .79), (side*5, .78),
                   (side*5, .47)]
        context.append(turned("Hub locknut and seal", locknut, steel, section=section))
    profile = [(-3.95, .91), (-3.67, 1.08), (-2.65, 1.38),
               (-2.54, 2.43), (-2.32, 2.43), (-2.18, 1.35), (-1.85, 1.24),
               (2.88, .98), (3.31, 1.20), (3.48, 2.28), (3.71, 2.28),
               (3.78, 1.11), (4.11, .92), (4.11, .69), (-3.95, .69)]
    context.append(turned("HB-M8000 anodized hub shell", profile, hub, section=section))
    context.append(turned("Continuous hollow wheel axle",
                          [(-5.39, .45), (5.39, .45), (5.39, .267), (-5.39, .267)],
                          steel, section=section))
    if section:
        return context
    logo = surface("Hub print", (.61, .65, .68), .15, .38)
    lettering("Hub DEORE marking", "DEORE", .23, (.20, -1.166, .16), (pi/2, 0, 0), logo)
    lettering("Hub XT marking", "XT", .60, (.23, -1.156, -.18), (pi/2, 0, 0), logo)

    rim = [(-1.18, 28.31), (-1.13, 27.87), (-.50, 27.45), (.50, 27.45),
           (1.13, 27.87), (1.18, 28.31), (.93, 28.42), (-.93, 28.42)]
    tire = [(-1.2, 28.25), (-1.9, 29.0), (-2.32, 30.08), (-2.20, 31.1),
            (-1.50, 31.78), (-.66, 31.96), (.66, 31.96), (1.50, 31.78),
            (2.2, 31.10), (2.32, 30.08), (1.90, 29.0), (1.2, 28.25)]
    context.append(turned("559 mm rim", rim, hub, samples=192))
    context.append(turned("Pneumatic tire", tire, dark, samples=192))
    for i in range(112):
        u = i*2*pi/112
        for x, r, k in [(-1.57, 31.62, -.035), (0, 31.98, .045), (1.57, 31.62, -.035)]:
            a = u+(.022 if x else 0)
            context.append(wire("Tire tread", [(x-.12, r*sin(a), r*cos(a)),
                              (x+.12, r*sin(a+k), r*cos(a+k))], .064, dark))
    for side, x, hole in [(-1, -2.42, 2.20), (1, 3.60, 2.05)]:
        for i in range(16):
            u = i*pi/8 + (side+1)*pi/32
            v = u + (-1)**i*.64
            start = (x, hole*sin(u), hole*cos(u))
            end = (side*.18, 27.58*sin(v), 27.58*cos(v))
            context.append(wire("J-bend stainless spoke", [start, (x-side*.19, *start[1:]), end],
                                .093, steel))
            context.append(wire("Spoke nipple", [end, (side*.18, 27.32*sin(v), 27.32*cos(v))],
                                .141, steel))
    context.append(turned("Center Lock rotor lock ring",
                          [(-3.96, 1.99), (-3.73, 1.99), (-3.73, .97), (-3.96, .97)], steel))
    context.append(turned("Stainless disc friction track",
                          [(-3.75, 7.93), (-3.57, 7.93), (-3.57, 6.36), (-3.75, 6.36)], steel))
    for i in range(6):
        a = i*pi/3
        rings = []
        for x in (-3.75, -3.57):
            rings.append([(x, r*sin(a+angle), r*cos(a+angle)) for r, angle in
                          [(1.87, -.21), (4.4, -.21), (6.58, -.01), (6.64, .15),
                           (4.5, .08), (1.87, .21)]])
        context.append(skin("Rotor spider arm", rings, hub, bevel=.032))
    return context


def build(*, mounted=False, section=False, solid_nut=False):
    black = surface("Black anodized lever", (.052, .056, .064), .69, .30,
                    grain=(40, 42, 44), bump=.002)
    cup = surface("Satin black cam cup", (.039, .043, .052), .68, .28)
    steel = surface("Brushed steel", (.56, .60, .65), .82, .29,
                    grain=(6, 170, 180), bump=.003, anisotropy=.23)
    silver = surface("Bare pivot end", (.77, .78, .81), .75, .23)
    polymer = surface("Black adjuster shell", (.024, .027, .033), .08, .35,
                      grain=(29, 26, 26), bump=.004)
    paint = surface("Pale silver print", (.69, .72, .74), .19, .34)
    hub = surface("Black hub shell", (.035, .040, .046), .71, .29)
    coat = surface("Deep blue fork enamel", (.031, .107, .155), .57, .32)
    dark = surface("Tire rubber", (.028, .031, .034), .02, .64,
                   grain=(9, 9, 9), bump=.011)

    pivot = empty("Lever transverse pivot")
    # The flattened paddle bends in two directions. Stations follow the photo silhouette.
    rings = []
    for z, x, y, rx, depth in [
        (-.60, -.02, -.71, .12, .10), (-.51, .00, -.73, .44, .24),
        (-.31, .00, -.78, .65, .35), (0, -.015, -.78, .70, .42),
        (.35, -.07, -.79, .63, .37), (.65, -.18, -.76, .58, .30),
        (1.15, -.28, -.72, .48, .23), (1.95, -.33, -.67, .40, .205),
        (2.90, -.32, -.68, .40, .205), (3.74, -.22, -.78, .464, .224),
        (4.52, -.02, -.95, .52, .245), (4.88, .12, -1.066, .45, .22),
        (5.05, .18, -1.12, .27, .14), (5.10, .19, -1.14, .054, .050),
    ]:
        rings.append([(x+rx*cos(i*pi/24), y+depth*sin(i*pi/24), z) for i in range(48)])
    # In the open cutaway, remove the near boss to expose the transverse pivot.
    blade = skin("Forged XT paddle", rings[5:] if section else rings, black)
    smoothing = blade.modifiers.new("Continuous forged surface", "SUBSURF")
    smoothing.levels = smoothing.render_levels = 2
    blade.parent = pivot

    # Silver tear-shaped pin end nested in the lever boss.
    outline = [(0, -.43), (.28, -.35), (.41, -.13), (.34, .14),
               (.20, .32), (0, .43), (-.22, .31), (-.37, .08), (-.40, -.17), (-.26, -.37)]
    ends = [[(x*scale, y, z*scale-.029) for x, z in outline]
            for y, scale in [(-.99, 1.), (-1.128, 1.), (-1.202, .84), (-1.224, .49)]]
    pin = skin("Silver teardrop pivot end", ends, silver, bevel=.022)
    pin.parent = pivot
    pin.hide_render = section
    lettering("CLOSE side marking", "CLOSE", .26, (-.263, -1.025, 1.39),
              (pi/2, -pi/2, 0), paint, pivot)
    lettering("XT side marking", "XT", .44, (.055, -1.274, 4.40), (pi/2, -pi/2, 0), paint, pivot)

    housing = empty("Cup and left clamping face")
    # Preserve the same exterior section at y=0 and retain the back half.
    cup_body = turned("Enclosed cam cup exterior",
                      [(-2.09, .001), (-2.09, .42), (-2.07, .61), (-1.98, .84), (-1.77, .99),
                       (-1.38, 1.035), (-.69, 1.035), (-.42, 1.00), (-.105, .94),
                       (-.105, .52), (CAM_SEAT, .52), (CAM_SEAT, .73),
                       (-1.84, .73), (-1.96, .54), (-1.96, .001)], cup, section=section)
    cup_body.parent = housing
    if section:
        seat = turned("Cam thrust seat", [(CAM_SEAT, .263), (CAM_SEAT, .52),
                      (-.55, .52), (-.55, .263)], silver, section=True)
        seat.parent = housing
    left_face = turned("Serrated left clamping face", [(-.13, .885), (-.065, .932),
                       (0, .93), (0, .56), (-.13, .56)],
                       steel, teeth=.021, samples=192, section=section)
    left_face.parent = housing

    adjuster = empty("Adjustment nut and right clamping face")
    section_nut = section and not solid_nut
    nut = turned("Tapered lobed adjuster shell",
                 [(.11, .89, .028), (.30, 1.0, .074), (.57, 1.00, .095),
                  (1.03, .91, .108), (1.24, .81, .074), (1.34, .71, .029),
                  (1.36, .08, 0), (1.06, .27, 0), (.30, .27, 0),
                  (.25, .55, 0), (.11, .55, 0)], polymer, harmonic=5, section=section_nut)
    nut.parent = adjuster
    right_face = turned("Serrated right clamping washer", [(0, .90), (.17, .90),
                        (.17, .55), (0, .55)], steel, teeth=.03, samples=144, section=section_nut)
    right_face.parent = adjuster
    rod = turned("5 mm steel skewer", [(-.5, .248), (.5, .248),
                (.5, .001), (-.5, .001)], steel)
    thread = wire("M5 thread on visible end of skewer", [
        (THREAD_LEAD*i/40, .25*cos(2*pi*i/40), .25*sin(2*pi*i/40))
        for i in range(401)], .027, steel)
    for side, parent in [(-1, housing), (1, adjuster)]:
        if mounted:
            continue
        length = .42 if mounted else 1.16
        points = []
        for i in range(160):
            t = i/159
            radius = .55-.255*t
            start = -.21 if mounted else .045
            points.append((-side*(start+length*t), radius*cos(9*pi*t), radius*sin(9*pi*t)))
        wire("Conical centering spring", points, .045, steel).parent = parent
    if section:
        # Section shows the family-level kinematics. Stock cam dimensions are unavailable.
        cam_material = surface("Cam mechanism highlight", (.42, .25, .11), .68, .31)
        cam = turned("Eccentric working journal", [(-.32, .001), (-.32, CAM_RADIUS),
                      (.32, CAM_RADIUS), (.32, .001)], cam_material)
        cam.parent = pivot
        cam.location = (ECCENTRICITY*cos(HIGH_POINT), 0, ECCENTRICITY*sin(HIGH_POINT))
        cam.rotation_euler.z = pi/2
        pin_shaft = turned("Transverse lever shaft", [(-.70, .19), (.56, .19),
                           (.56, .001), (-.70, .001)], steel)
        pin_shaft.parent = pivot
        pin_shaft.rotation_euler.z = pi/2
    if section_nut:
        insert = turned("Threaded steel nut insert", [(.40, .28), (.40, .46),
                        (1.08, .44), (1.08, .28)], steel, section=True)
        insert.parent = adjuster
    if mounted:
        wheel_and_fork(coat, dark, steel, hub, section)
    return pivot, housing, adjuster, rod, thread


def set_pose(parts, angle, *, mounted=True, left_clearance=LEFT_CLEARANCE,
             right_clearance=RIGHT_CLEARANCE):
    """Use the same exterior in assembly and cutaway. Travel is illustrative."""
    pivot, housing, nut, rod, thread = parts
    offset = cam_offset(angle)
    travel = cam_travel(angle)
    if mounted:
        advance = min(travel, left_clearance)
        housing.location.x = LEFT_FACE-left_clearance+advance
        nut.location.x = RIGHT_FACE+right_clearance-min(travel-advance, right_clearance)
    else:
        housing.location.x, nut.location.x = LEFT_FACE, 6.72
    pivot.location.x = housing.location.x+CAM_SEAT-CAM_RADIUS-offset
    pivot.rotation_euler.y = angle
    rod_start = pivot.location.x+.15
    # Advancing the adjuster on the stationary thread changes the protruding length.
    rod_end = nut.location.x+1.26+(RIGHT_CLEARANCE-right_clearance) if mounted else 6.98
    thread.location.x = rod_end-.80
    rod.location.x = (rod_start+rod_end)*.5
    rod.scale.x = rod_end-rod_start
    return travel
