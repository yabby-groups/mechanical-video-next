"""Suction cup and release at the edge of a flat surface, in teaching proportions."""
from math import cos, pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "music-box-cylinder"))
from stage import aim, area, joint, line, material, mesh, render, setup, shape, smooth

RADIUS = .83
HEIGHT = 1.93
SEGMENTS = 64
PROFILE = [0, .18, .38, .58, .70, .79, RADIUS]
PEEL_AT = 4.15
CAPTURE_AT = 1.85


def ramp(t, start, end):
    return smooth((t-start)/(end-start))


def angle_at(i, section):
    return pi/2 + pi*i/SEGMENTS if section else 2*pi*i/SEGMENTS


def membrane_vertices(center, offset, peel, section):
    for back in (0, 1):
        for radius in PROFILE:
            for i in range(SEGMENTS+1):
                angle = angle_at(i, section)
                lip_raise = peel*(radius/RADIUS)**9*max(0, sin(angle))**24
                radius = max(.001, radius)
                gap = .008 + center*(1-(radius/RADIUS)**2)**2 + lip_raise
                thickness = .075 - .052*(radius/RADIUS)**4
                yield (offset+gap+back*thickness, radius*cos(angle), HEIGHT+radius*sin(angle))


def cup_mesh(section, mat):
    stride = SEGMENTS+1
    top = len(PROFILE)*stride
    faces = []
    for layer in (0, top):
        for ring in range(len(PROFILE)-1):
            for i in range(SEGMENTS):
                n = layer + ring*stride + i
                quad = (n, n+stride, n+stride+1, n+1)
                faces.append(quad if layer else tuple(reversed(quad)))
    for ring in (0, len(PROFILE)-1):
        for i in range(SEGMENTS):
            n = ring*stride+i
            faces.append((n, n+1, n+1+top, n+top))
    if section:
        for end in (0, SEGMENTS):
            for ring in range(len(PROFILE)-1):
                n = ring*stride+end
                faces.append((n, n+stride, n+stride+top, n+top))
    cup = mesh("Flexible suction membrane", tuple(membrane_vertices(.27, 0, 0, section)), faces, mat)
    for polygon in cup.data.polygons:
        polygon.use_smooth = True
    return cup


def cover(mat, section):
    profile = [(0, .34), (.48, .34), (.66, .31), (.77, .24),
               (.795, .17), (.78, .135), (.64, .14), (0, .26)]
    vertices = [(x, max(.001, r)*cos(angle_at(i, section)), HEIGHT+max(.001, r)*sin(angle_at(i, section)))
                for r, x in profile for i in range(SEGMENTS+1)]
    faces = []
    stride = SEGMENTS+1
    for ring in range(len(profile)-1):
        for i in range(SEGMENTS):
            n = ring*stride+i
            faces.append((n, n+1, n+1+stride, n+stride))
    if section:
        for i in (0, SEGMENTS):
            faces.append(tuple(ring*stride+i for ring in range(len(profile))))
    body = mesh("Rounded polycarbonate cover", vertices, faces, mat)
    for polygon in body.data.polygons:
        polygon.use_smooth = True
    return body


def pressure_arrow(name, x, y, z, length, mat):
    direction = 1 if length > 0 else -1
    tip = (x+length, y, z)
    flare = (tip[0]-.075*direction, y, z)
    return line(name, [(x, y, z), tip, (flare[0], y, z+.045), tip, (flare[0], y, z-.045)], .011, mat)


def cloth_mesh(mat):
    span = 24
    vertices = []
    for row in range(span+1):
        u = row/span
        for column in range(span+1):
            v = column/span
            y = (v-.5)*(.16+.86*u)
            z = 1.22-u*.98 + .06*sin(2*pi*v)*u
            x = .47-.20*u + (.034+.039*u)*cos(v*5*pi+u*2)
            vertices.append((x, y, z))
    stride = span+1
    faces = [(i*stride+j, i*stride+j+1, (i+1)*stride+j+1, (i+1)*stride+j)
             for i in range(span) for j in range(span)]
    cloth = mesh("Folded hand towel", vertices, faces, mat)
    for polygon in cloth.data.polygons:
        polygon.use_smooth = True
    cloth.modifiers.new("Woven cloth thickness", "SOLIDIFY").thickness = .012
    return cloth


def build(index, _count):
    scene, camera = setup("Glass suction hook", (.23,.38,.42), .51, background=False)
    glass = material("Tinted glass surface", (.105,.29,.32), .17, .23)
    rim = material("Glass edge", (.05,.25,.23), .09, .24)
    polymer = material("Warm white polycarbonate", (.88,.86,.78), roughness=.32)
    rubber = material("Frosted elastomer", (.07,.33,.34), roughness=.53)
    card_mat = material("Amber plastic card", (.84,.269,.066), roughness=.32)
    flow = material("Pressure diagram cyan", (.25,.90,.92), emission=1.35)
    towel = material("Indigo hand towel", (.045,.105,.23), roughness=.91)
    area(scene, "Window", (4,-2,6), (0,0,2), 590, 5, (1,.91,.78))
    area(scene, "Cool edge", (1,4,5), (0,0,1.8), 720, 3.4, (.62,.86,1))
    area(scene, "Low reflector", (3,1,.5), (0,0,1.7), 120, 2.4, (.89,.93,1))
    section = index in (1, 2, 3, 4)
    shape("Glass slab", (-.068, -2.325 if section else -.1, 1.83),
          (.136, 4.65, 4.38), glass, .018)
    shape("Glass polished edge", (-.071, -.018 if section else 2.24, 1.83),
          (.135,.036,4.34), rim, .008)

    membrane = cup_mesh(section, rubber)
    body = joint("Cover and hook", (0, 0, 0))
    cover(polymer, section).parent = body
    hook = line("J shaped hook", [(.29,0,1.77), (.35,0,1.59), (.39,0,1.42),
                (.44,0,1.33), (.55,0,1.32), (.62,0,1.40), (.64,0,1.53)], .066, polymer)
    hook.parent = body
    if index == 0:
        cloth_mesh(towel).parent = body

    card = None
    grip = None
    paths = []
    outside = []
    inside = []
    if index in (4, 5):
        card = shape("Thin release card", (.025,0,0), (.028,.18,.64), card_mat, .010)
    if index == 5:
        glove = material("Indigo work glove", (.063,.12,.23), roughness=.81)
        grip = joint("Hand supporting the released hook", (0,0,0))
        for index_finger, z in enumerate((1.77,1.61,1.45)):
            finger = line(f"Gloved finger {index_finger+1}",
                          [(.52,.96,z+.03), (.50,.54,z), (.45,.28,z), (.37,.14,z+.012)], .068, glove)
            finger.parent = grip
        thumb = line("Gloved thumb", [(.49,.93,1.96), (.44,.52,2.01), (.365,.22,1.98)], .079, glove)
        thumb.parent = grip
        palm = line("Gloved palm", [(.46,.94,1.67), (.48,1.28,1.69), (.45,1.9,1.6)], .206, glove)
        palm.parent = grip
    if index == 4:
        for y in (-.16, -.24):
            paths.append(line("Inflow at lifted edge",
                              [(.044,y,2.99), (.044,y,2.84), (.045,y,2.69),
                               (.085,y,2.52), (.112,y,2.32)], .018, flow))
    if index == 3:
        for z in (1.47, 1.70, 1.93, 2.16, 2.39):
            outside.append(pressure_arrow("External pressure", .85, .018, z, -.36, flow))
        for z in (1.80, 1.93, 2.06):
            inside.append(pressure_arrow("Cavity pressure", .042, .018, z, .12, flow))

    def pose(t):
        center, offset, peel = .27, 0, 0
        if index == 1:
            offset = .13*(1-ramp(t, 1.6, 3.95))
            center -= .16*ramp(t, 1.7, 4.15)
        if index == 2:
            center = .11 + .16*ramp(t, 1.85, 4.03)
        if index == 4:
            peel = .132*ramp(t, PEEL_AT, 4.8) * (1-ramp(t, 6.7, 7.55))
        if index == 5:
            offset = .92*ramp(t, CAPTURE_AT, 3.35)

        for vertex, position in zip(membrane.data.vertices,
                                    membrane_vertices(center, offset, peel, section), strict=True):
            vertex.co = position
        membrane.data.update()
        body.location.x = offset + .84*(center-.27)

        if card:
            approach = ramp(t, 2.7, PEEL_AT)
            open_edge = ramp(t, PEEL_AT, 4.8) * (1-ramp(t, 6.7, 7.55))
            height = 3.42-.326*approach-.102*open_edge if index == 4 else 3.094+.52*ramp(t, 0, .85)
            card.location = (.025, 0, height)
        if grip:
            grip.location = (offset, .82*(1-ramp(t, .07, 1.48)), 0)
        for path in paths:
            path.hide_render = t < PEEL_AT+.50 or t > 6.7
            path.data.bevel_factor_end = ramp(t, 4.65, 5.25)
        for arrow in outside + inside:
            arrow.hide_render = t < (2.2 if arrow in outside else 3.4)

        if index == 0:
            drift = ramp(t, 0, 6.3)
            aim(camera, (5.8,2.7-drift*.35,3.73), (.08,-.08,1.55), 5.46-.48*drift)
        elif index == 5:
            aim(camera, (2.48,5.9,2.72), (.52,.24,1.83), 3.8)
        else:
            targets = {1: (.17,.0,1.87), 2: (.16,.0,1.88), 3: (.28,0,1.93), 4: (.12,0,2.28)}
            aim(camera, (.72,5.9,2.55 if index == 4 else 2.08),
                targets[index], 2.65 if index == 4 else 3.42)
        scene["progress"] = t
        scene["shot_index"] = index
        scene["active_flow"] = any(not path.hide_render for path in paths)

    return scene, pose


if __name__ == "__main__":
    render(build)
