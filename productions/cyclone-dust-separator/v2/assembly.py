"""Mating profiles for the workshop equipment and its teaching sections."""

from math import cos, pi, sin, sqrt, tau

import bpy
from mathutils import Vector

VACUUM = (2.72, .13, 0)
VACUUM_PORT = (-.83, .21, 1.26)
PICKUP = (-3.55, -.21, 1.655)
INLET = (-1.40, .77, 2.60)
INLET_HOSE = (PICKUP, (-2.75, -.21, 1.655), (-2.55, .77, 2.60), INLET)
EXHAUST_CREST = (.57, .10, 3.86)
EXHAUST_ARCH = ((0, 0, 3.29), (0, 0, 3.603), (.257, .10, 3.86), EXHAUST_CREST)
EXHAUST_DESCENT = (EXHAUST_CREST, (1.72, .10, 3.86), (.82, .34, 1.26),
                   tuple(a + b for a, b in zip(VACUUM, VACUUM_PORT, strict=True)))
FILTER_RADIUS = .445
FLOOR_Z = -.015


def centerline(controls, t):
    a, b, c, d = map(Vector, controls)
    s = 1 - t
    return s**3*a + 3*t*s*s*b + 3*t*t*s*c + t**3*d


def inlet_center(t):
    return centerline(INLET_HOSE, t)


def exhaust_center(t):
    # The arch and descent share a tangent. Split the clock in proportion
    # to the handles at the join so the moving witness also keeps its speed.
    join = .313 / (.313 + 1.15)
    if t < join:
        return centerline(EXHAUST_ARCH, t / join)
    return centerline(EXHAUST_DESCENT, (t - join) / (1 - join))



def mesh_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def bevel(obj, width):
    edge = obj.modifiers.new("Moulded edge", "BEVEL")
    edge.width, edge.segments = width, 3
    return obj


def hose(geometry, name, center_at, section=False):
    # Both renders use the same centerline and bore. The rear side of each
    # section follows the hose around the bend, then meets the port cut.
    centers = [center_at(i/180) for i in range(181)]
    travel = [0.]
    for start, end in zip(centers, centers[1:]):
        travel.append(travel[-1] + (end - start).length)
    sides = 20 if section else 32
    ring = sides + 1 if section else sides
    vertices, faces = [], []
    for i, center in enumerate(centers):
        axis = (centers[min(180, i+1)] - centers[max(0, i-1)]).normalized()
        back = (Vector((0, 1, 0)) - axis.y * axis).normalized()
        side = back.cross(axis)
        inset = min(travel[i], travel[-1] - travel[i])
        rib = (.5 - .5*cos(travel[i]*tau/.072)) * min(1, max(0, (inset-.11)/.075))
        for radius in (.111, .132 + .017*rib):
            for j in range(ring):
                theta = (pi if section else tau) * j / sides
                vertices.append(center + radius*(cos(theta)*side + sin(theta)*back))
        base = i * ring * 2
        for j in range(sides):
            k = (j + 1) % ring
            for layer in range(2):
                if i:
                    a = base + layer*ring
                    quad = (a+j, a+k, a-2*ring+k, a-2*ring+j)
                    faces.append(quad[::-1] if layer else quad)
            if i in (0, 180):
                quad = (base+j, base+k, base+ring+k, base+ring+j)
                faces.append(quad if i == 0 else quad[::-1])
        if section and i:
            for j in (0, sides):
                quad = (base+j, base+j+ring, base+j-ring, base+j-2*ring)
                faces.append(quad if j else quad[::-1])
    obj = geometry.finish(mesh_object(name, vertices, faces), "dark")
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def axial(geometry, name, profile, material, center, section=False):
    """Turn a socket profile about a horizontal x axis; both cuts keep y >= 0."""
    part = geometry.wall(name, profile, material, section)
    part.rotation_euler.y = pi/2
    part.location = center
    return part


def saddle(geometry, shell, *, name, center, wall_radius, inner_radius, tube_start,
           sleeve_tip, port_radius, section=False):
    # Bore removes the tube's full external envelope. Extend the socket to
    # the inside curvature and draw its flange against the outside curvature.
    cx, cy, cz = center
    outside, inside = cx + tube_start - .10, cx + .02
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=port_radius+.0018, depth=inside-outside,
        location=((inside+outside)/2, cy, cz), rotation=(0, pi/2, 0),
    )
    cutter = bpy.context.object
    opening = shell.modifiers.new("Machined socket opening", "BOOLEAN")
    opening.object = cutter
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.modifier_apply(modifier=opening.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # Each ring is sampled against the cylinder in its own y coordinate.
    # The two innermost rings form the open-ended tube at the inner wall.
    def mouth(radius, theta, surface_radius):
        y = cy + radius * sin(theta)
        z = cz + radius * cos(theta)
        r = surface_radius(z) if callable(surface_radius) else surface_radius
        return cx - sqrt(r**2 - y**2)

    flange = port_radius + .025
    rings = (
        (port_radius, lambda _r, _t: tube_start),
        (port_radius, lambda r, t: mouth(r, t, wall_radius) - .033),
        (flange, lambda r, t: mouth(r, t, wall_radius) - .033),
        (flange, lambda r, t: mouth(r, t, wall_radius) - .001),
        (port_radius, lambda r, t: mouth(r, t, wall_radius) - .001),
        (port_radius, lambda r, t: mouth(r, t, inner_radius) - .001),
        (.120, lambda r, t: mouth(r, t, inner_radius) - .001),
        (.120, lambda _r, _t: sleeve_tip),
        (.134, lambda _r, _t: sleeve_tip),
        (.134, lambda _r, _t: tube_start),
    )
    vertices, faces = [], []
    for i in range(64):
        theta = tau*i/64
        for radius, x in rings:
            vertices.append((x(radius, theta) - cx, radius*sin(theta), radius*cos(theta)))
        for j in range(len(rings)):
            a, b = i*len(rings), (i+1)%64*len(rings)
            k = (j+1) % len(rings)
            faces.append((a+j, a+k, b+k, b+j))
    obj = geometry.finish(mesh_object(name, vertices, faces), "lip")
    obj.location = center
    bevel(obj, .003)
    # On a cutaway the complete coupling remains if its bore is wholly in
    # the retained half. Both workshop inlet axes meet that condition.
    assert not section or cy >= flange
    return obj


def drum(geometry, section=False, closed=True):
    geometry.wall("Deep drawn collector with rolled rim", [
        (.001,.077), (.635,.077), (.651,.067), (.658,FLOOR_Z),
        (.721,FLOOR_Z), (.735,.077), (.832,1.190), (.868,1.224),
        (.871,1.259), (.847,1.285), (.795,1.285), (.787,1.250),
        (.773,1.212), (.676,.159), (.001,.159),
    ], "plastic", section)
    geometry.sleeve("Rolled bucket rim", .875, .043, 1.227, 1.260, "lip", section)
    if closed:
        geometry.wall("Collector lid with locating skirt", [
            (.226,1.309), (.792,1.300), (.855,1.300), (.877,1.268),
            (.908,1.268), (.906,1.330), (.867,1.353), (.385,1.363),
            (.354,1.362), (.226,1.362),
        ], "plastic", section)
        geometry.sleeve("Compressed bucket rim gasket", .854, .045, 1.285, 1.300, "seal", section)
    for angle in (pi/4, 3*pi/4) if section else (pi/4, 3*pi/4, 5*pi/4, 7*pi/4):
        for name, radius, height, size, mat in (
            ("Latch keeper", .852, 1.198, (.071,.18,.091), "plastic"),
            ("Over-center lever", .909 if closed else .877, 1.245 if closed else 1.137,
             (.046,.119,.130), "lip"),
        ):
            part = geometry.box(name, (radius*cos(angle), radius*sin(angle), height), size, mat, .013)
            part.rotation_euler.z = angle


def cyclone(geometry, section=False, roof=True):
    drum(geometry, section)
    shell = geometry.wall("Cyclone shell", [
        (.154,1.420), (.245,1.420), (.990,2.250), (.990,2.819),
        (1.014,2.832), (1.014,2.880), (.950,2.880), (.950,2.267),
    ], "shell", section, sides=80)
    saddle(geometry, shell, name="Tangential entry collar", center=(0,.77,2.60),
           wall_radius=.990, inner_radius=.950, tube_start=-1.468, sleeve_tip=-1.334,
           port_radius=.151, section=section)
    bevel(shell, .004)
    geometry.wall("Dust outlet", [
        (.140,1.220), (.221,1.220), (.221,1.267), (.224,1.267),
        (.224,1.374), (.301,1.374), (.301,1.420), (.154,1.420),
    ], "lip", section)
    geometry.sleeve("Throat mounting gasket", .298, .072, 1.362, 1.374, "seal", section)
    if roof:
        geometry.wall("Cyclone cover and locating step", [
            (.240,2.881), (.950,2.881), (.972,2.891), (1.019,2.891),
            (1.019,2.940), (.979,2.957), (.338,2.957), (.309,2.974),
            (.240,2.974),
        ], "plastic", section)
        geometry.sleeve("Cyclone cover gasket", 1.008, .057, 2.880, 2.890, "seal", section)
        geometry.sleeve("Exhaust mounting seal", .289, .049, 2.972, 2.987, "seal", section)
    geometry.wall("Vortex finder", [
        (.192,2.450), (.234,2.450), (.234,2.882), (.239,2.882),
        (.239,2.985), (.297,2.985), (.297,3.025), (.220,3.025),
        (.156,3.170), (.156,3.352), (.134,3.352), (.134,3.227),
        (.110,3.227), (.110,3.172), (.192,3.052),
    ], "lip", section)


def pickup(geometry):
    axial(geometry, "Pickup nozzle with formed mouth and hose stop", [
        (.102,-.430), (.119,-.430), (.128,-.187), (.157,-.121),
        (.157,.065), (.134,.065), (.134,-.060), (.111,-.060),
    ], "dark", PICKUP)
    axial(geometry, "Pickup coupling grip ring", [
        (.155,-.054), (.170,-.054), (.170,-.014), (.155,-.014),
    ], "lip", PICKUP)


def vacuum(geometry, center=(0,0,0), section=False, *, intact_cartridge=False):
    x, y, z = center
    before = set(bpy.context.collection.objects)
    canister = geometry.wall("Extractor canister", [
        (.001,.240), (.565,.240), (.627,.291), (.658,1.495),
        (.677,1.533), (.676,1.570), (.621,1.570), (.610,1.493),
        (.588,.311), (.001,.295),
    ], "plastic", section)
    saddle(geometry, canister, name="Extractor dirty-side hose socket", center=(0,*VACUUM_PORT[1:]),
           wall_radius=lambda h: .627 + (h-.291)*(.658-.627)/(1.495-.291),
           inner_radius=lambda h: .588 + (h-.311)*(.610-.588)/(1.493-.311),
           tube_start=-.898, sleeve_tip=-.764,
           port_radius=.151, section=section)
    geometry.sleeve("Extractor rim gasket", .679, .055, 1.563, 1.581, "seal", section)
    head = geometry.wall("Motor head with clean-side opening", [
        (.265,1.551), (.554,1.551), (.615,1.581), (.683,1.581), (.683,1.731),
        (.624,1.797), (.560,1.797), (.551,1.674), (.265,1.674),
    ], "dark", section)
    for row in (.10, .25, .40):
        vent = geometry.box("Motor discharge slot tool", (.613,row,1.719), (.265,.090,.032), "dark", .012)
        slot = head.modifiers.new("Clean air discharge slot", "BOOLEAN")
        slot.object = vent
        bpy.context.view_layer.objects.active = head
        bpy.ops.object.modifier_apply(modifier=slot.name)
        bpy.data.objects.remove(vent, do_unlink=True)
    geometry.wall("Motor dome", [
        (.001,1.787), (.544,1.787), (.545,1.836), (.479,1.913), (.001,1.913),
    ], "plastic", section)
    geometry.sleeve("Canister bumper", .660, .154, .220, .302, "seal", section)
    for wx in (-.44, .44):
        for wy in ((.37,) if section else (-.37,.37)):
            wheel = geometry.sleeve("Extractor caster", .121, .118, -.045, .045, "seal")
            wheel.location = (wx, wy, .123)
            wheel.rotation_euler.x = pi/2
    if section:
        # Dust arrives outside the paper. The blind lower cap forces air
        # through the media before it can reach the hollow central outlet.
        for name, profile, mat in (
            ("Blind lower cartridge end cap", [(.001,.495),(.475,.495),(.475,.552),(.001,.552)], "seal"),
            ("Open upper cartridge end cap", [(.265,1.440),(.475,1.440),(.475,1.493),
                                               (.318,1.493),(.318,1.536),(.265,1.536)], "seal"),
            ("Clean core compression seal", [(.265,1.536),(.318,1.536),(.318,1.551),(.265,1.551)], "lip"),
        ):
            geometry.wall(name, profile, mat, not intact_cartridge)
        verts, faces = [], []
        # The result shot opens the housing but leaves the cartridge intact
        # so its dust-bearing exterior stays visible.
        fold_faces = 160 if intact_cartridge else 80
        rings = fold_faces if intact_cartridge else fold_faces + 1
        for i in range(rings):
            angle = pi*i/80
            radius = FILTER_RADIUS if i%2 == 0 else .376
            verts.extend((radius*cos(angle), radius*sin(angle), h) for h in (.538, 1.453))
        for i in range(fold_faces):
            edge, next_edge = i * 2, ((i + 1) % rings) * 2
            faces.append((edge, next_edge, next_edge + 1, edge + 1))
        media = geometry.finish(mesh_object("Continuous accordion-folded filter media", verts, faces), "paper")
        media.modifiers.new("Filter paper thickness", "SOLIDIFY").thickness = .008
        bevel(media, .004)
        for j in range(40 if intact_cartridge else 21):
            angle = pi*j/20
            bx, by = .344*cos(angle), .344*sin(angle)
            geometry.tube("Cartridge clean-core cage rib", [(bx,by,.548), (bx,by,1.445)], .012, "lip")
    for part in set(bpy.context.collection.objects) - before:
        part.location += Vector((x,y,z))
