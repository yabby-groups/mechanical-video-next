"""A common night-road subject and a traced section through the day/night mirror."""
from math import asin, atan2, cos, sin
from pathlib import Path
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from creative_study_stage import aim, ball, joint, material, mesh, ramp, render, shape, stretch, studio, tube

INDEX = 1.52
WEDGE = .092
INCIDENT = Vector((1, -.20)).normalized()
CENTER = Vector((0, 2.4))


def normal(angle):
    return Vector((cos(angle), sin(angle)))


def reflect(ray, face):
    return ray - 2 * ray.dot(face) * face


def refract(ray, face, ratio):
    tangent = Vector((-face.y, face.x))
    angle = asin(ratio * ray.dot(tangent))
    return face*cos(angle) + tangent*sin(angle)


def trace(pitch):
    front = normal(pitch)
    back = normal(pitch + WEDGE)
    inside = refract(INCIDENT, front, 1/INDEX)
    contact = CENTER + inside * (.155 / inside.dot(back))
    returned = reflect(inside, back)
    exit_point = contact - returned * ((contact-CENTER).dot(front)/returned.dot(front))
    return contact, exit_point, reflect(INCIDENT, front), refract(returned, -front, INDEX)


def at_x(point, direction, x):
    return point + direction * ((x-point.x)/direction.x)


def spatial(point, depth):
    return (point.x, depth, point.y)


def optic_scene(index, duration):
    scene, camera = studio("Prismatic mirror · optical section", (.055, .12, .16))
    amber = material("Back reflection", (1, .355, .043), emission=2.2)
    ice = material("Front reflection", (.04, .65, .94), emission=1.4)
    white = material("Incoming headlamp", (.95, .85, .67), emission=1.9)
    glass = material("Glass section", (.09, .27, .32), .18, .24)
    backing = material("Silvered layer", (.4, .43, .48), .84, .22)
    body = material("Housing", (.045, .06, .078), .14)
    orange = material("Selector", (.9,.26,.075), .22)
    panel = material("Drawing background", (.079, .12, .15))
    shape("Blue-black section stage", (-.6,.95,2.1), (8.2,.12,4.6), panel, .07)
    hinge = joint("Mirror and selector hinge", (0,0,CENTER.y))
    vertices = []
    for y in (-.20,.20):
        for z, x in ((-.96,0),(.96,0),(.96,(.155-.96*sin(WEDGE))/cos(WEDGE)),
                     (-.96,(.155+.96*sin(WEDGE))/cos(WEDGE))):
            vertices.append((x, y, z))
    wedge = mesh("Wedge glass", vertices,
                 [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)], glass)
    wedge.parent = hinge
    reflector = shape("Back metallized coating", (.155,0,0), (.026,.435,1.94), backing, .009)
    reflector.rotation_euler.y = -WEDGE
    reflector.parent = hinge
    shell = shape("Back shell cutaway", (.33,.05,0), (.17,.48,1.98), body, .055)
    shell.parent = hinge
    tab = shape("Day/night tab", (.19,-.02,-1.13), (.13,.27,.45), orange, .038)
    tab.parent = hinge
    head = ball("Headlamp ray source", spatial(at_x(CENTER, INCIDENT,-2.86),-.265), (.079,.079,.079), white)
    _, day_exit, _, day_ray = trace(0)
    eye = at_x(day_exit, day_ray, -2.86)
    pupil = ball("Fixed viewing point", spatial(eye,-.265), (.092,.092,.092), ice)
    ring = tube("Eye aperture surround", (eye.x,-.255,eye.y), (eye.x,-.205,eye.y), .17, body)
    rays = [tube(name,(0,0,0),(0,0,2),.017 if mat==ice else .023,mat,12)
            for name, mat in (("Incident",white),("Glass entry",amber),("Glass return",amber),
                              ("Coating return",amber),("Surface return",ice))]
    front_guide = tube("Glass front extension",(0,0,0),(0,0,2),.009,ice,10)
    back_guide = tube("Coating extension",(0,0,0),(0,0,2),.009,amber,10)
    low, high = 0., .25
    for _ in range(35):
        mid = (low+high)/2
        surface = at_x(CENTER, trace(mid)[2], eye.x)
        if surface.y > eye.y:
            low = mid
        else:
            high = mid
    night = (low+high)/2

    def pose(seconds):
        scene["progress"] = seconds
        progress = seconds/duration
        pitch = night*(ramp(progress,.18,.67) if index == 5 else float(index == 6))
        hinge.rotation_euler.y = -pitch
        contact, exit_point, surface, coated = trace(pitch)
        join = spatial(CENTER,-.268)
        points = [
            (head.location, join),
            (join, spatial(contact,-.268)),
            (spatial(contact,-.268), spatial(exit_point,-.268)),
            (spatial(exit_point,-.268), spatial(at_x(exit_point,coated,eye.x),-.268)),
            (join, spatial(at_x(CENTER,surface,eye.x),-.268)),
        ]
        for n, (ray, (a,b)) in enumerate(zip(rays,points,strict=True)):
            ray.hide_render = index == 1 or (n == 4 and (index <= 2 or (index == 3 and progress < .20)))
            extension = ramp(progress,.06,.43) if index == 2 else 1
            stretch(ray,a,Vector(a).lerp(Vector(b),extension))
        for guide, angle, center in ((front_guide,pitch,CENTER),
                                     (back_guide,pitch+WEDGE,contact)):
            guide.hide_render = index != 4
            tangent = Vector((-sin(angle),cos(angle)))
            stretch(guide,spatial(center-1.35*tangent,-.274),spatial(center+1.35*tangent,-.274))
        if index == 1:
            move = ramp(progress,0,.76)
            aim(camera,(4.5*(1-move),-7,4.1-move*1.5),(-.25,0,2.35),4.4+.85*move)
            head.hide_render = True
            pupil.hide_render = ring.hide_render = True
        else:
            aim(camera,(-.76,-8,2.15),(-.76,0,2.15),6.65)

    return scene, pose


def window_scene(duration):
    scene, camera = studio("A room reflected in its window", (.06,.12,.20), floor=False)
    wall = material("Plaster", (.25,.26,.25), roughness=.8)
    metal = material("Window frame", (.017,.022,.032), .42)
    night = material("Window at night", (.037,.077,.13), .45, .27)
    reflection = material("Front surface reflection", (.41,.66,.74), emission=.34)
    view = material("Room illumination", (.6,.40,.20), emission=.6)
    shape("Wall", (0,.52,2.28),(7.4,.38,4.75),wall)
    shape("Window reveal",(0,.28,2.30),(4.32,.32,3.25),metal)
    shape("Night pane",(0,.05,2.30),(4.04,.12,2.95),night)
    for x in (-1.0,1.0):
        shape("Window mullion",(x,-.04,2.3),(.051,.087,3.03),metal)
    shape("Window sill",(0,-.17,.78),(4.45,.63,.10),metal)
    figure = joint("Dim reflection in front surface",(-.12,-.035,0))
    ball("Head reflection",(0,0,2.61),(.25,.015,.31),reflection).parent = figure
    ball("Shoulder reflection",(0,0,1.76),(.72,.015,.52),reflection).parent = figure
    lamp = shape("Reflected room light",(1.52,-.025,3.24),(.42,.06,.13),view,.02)
    key = scene.objects["Window key"]

    def pose(t):
        scene["progress"] = t
        fade = ramp(t/duration,.2,.62)
        reflection.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .04+.34*fade
        key.data.energy = 540 + 610*fade
        aim(camera,(1.1,-8,3.12),(0,0,2.3),6.65-.40*fade)

    return scene, pose


def road_scene(index, duration):
    scene, camera = studio("Night road from the driver's seat", (.045,.071,.13), floor=False)
    trim = material("Graphite interior", (.035,.043,.055), .22, .32)
    dash = material("Soft dash", (.082,.094,.11), .1, .52)
    night = material("Mirror sky", (.057,.084,.13), .24)
    car = material("Following vehicle silhouette", (.12,.16,.22), .34)
    road = material("Blue asphalt", (.09,.115,.146))
    edge = material("Lane markings", (.58,.62,.65), emission=.3)
    lamp = material("Mirror headlamps", (.92,.96,1), emission=6)
    halo = material("Headlight spill in reflection", (.74,.83,1), emission=1.8)
    selector = material("Tactile selector", (.75,.25,.089), .18)
    sky = material("Night sky", (.045,.082,.152), emission=.40)
    shape("Night sky wall",(0,9,3.6),(44,.10,12),sky,0)
    shape("Road out the windshield",(0,7,.02),(6.2,28,.07),road,0)
    for x in (-3.01,3.01):
        shape("Road edge",(x,7,.064),(.063,25,.02),edge,0)
    markers = [shape("Lane dash",(0,-1+i*2.65,.073),(.072,1.02,.02),edge,0) for i in range(9)]
    shape("Dashboard",(0,-1.48,.96),(7.2,1.27,.52),dash,.24)
    for x in (-3.12,3.12):
        pillar = shape("Windscreen pillar",(x,-.98,2.49),(.24,.34,3.6),trim,.105)
        pillar.rotation_euler.y = -.18 if x <0 else .18
    shape("Headliner",(0,-1.03,4.12),(7,.89,.26),trim,.10)
    pivot = joint("Housing swing",(0,-1.5,3.29))
    shape("Mirror stalk",(0,-1.40,3.75),(.18,.23,.83),trim,.08)
    shape("Mirror housing",(0,0,0),(3.25,.25,.87),trim,.17).parent = pivot
    shape("Mirror blue sky",(0,-.14,.021),(3.04,.07,.69),night,.125).parent = pivot
    shape("Rear car front",(0,-.190,-.078),(1.29,.069,.31),car,.105).parent = pivot
    shape("Rear car windscreen",(0,-.197,.09),(.85,.055,.18),trim,.046).parent = pivot
    for x in (-.48,.48):
        ball("Wide lamp reflection",(x,-.241,-.067),(.24,.020,.103),halo).parent = pivot
        shape("Headlight", (x,-.276,-.069),(.255,.042,.10),lamp,.044).parent = pivot
    if index != 8:
        tab = shape("Manual day/night tab",(0,-.02,-.50),(.43,.13,.26),selector,.058)
        tab.parent = pivot
        skin = material("Driver's hand", (.47,.235,.133), roughness=.56)
        cuff = material("Driver's cuff", (.042,.077,.10), roughness=.68)
        hand = joint("Driver reaches for selector", (0,0,0))
        for name, position, sizes, color in (
            ("Palm", (.36,0,-.31), (.25,.16,.28), skin),
            ("Index finger", (.055,0,-.048), (.205,.083,.080), skin),
            ("Thumb", (.115,-.055,-.234), (.146,.092,.087), skin),
            ("Curled fingers", (.268,-.015,-.24), (.155,.103,.131), skin),
            ("Sleeve", (.57,.01,-.55), (.28,.18,.25), cuff),
        ):
            part = ball(name, position, sizes, color)
            part.parent = hand
            part.rotation_euler.y = -.38 if name == "Index finger" else .59

    def pose(t):
        scene["progress"] = t
        p = t/duration
        if index == 0:
            flip = ramp(p,.46,.58)
            reach = ramp(p,.33,.46) * (1-ramp(p,.64,.78))
        elif index == 9:
            flip = ramp(p,.30,.43)
            reach = ramp(p,.16,.30) * (1-ramp(p,.48,.62))
        else:
            flip = ramp(p,.23,.72)
            reach = 0
        pivot.rotation_euler.x = (.132*flip if index != 8 else 0)
        if index != 8:
            hand.location = (-.11+2.85*(1-reach), -1.72+.07*flip, 2.86-.04*flip-1.4*(1-reach))
        halo_shader = halo.node_tree.nodes["Principled BSDF"]
        lamp_shader = lamp.node_tree.nodes["Principled BSDF"]
        halo_shader.inputs["Emission Strength"].default_value = 2.3*(1-flip)
        halo_shader.inputs["Base Color"].default_value = (.07,.11,.17,1)
        lamp_shader.inputs["Base Color"].default_value = (.12,.17,.23,1)
        lamp_shader.inputs["Emission Strength"].default_value = 9*(1-flip)+.06
        for n, marker in enumerate(markers):
            marker.location.y = -1+((n*2.65-t*.8)%23.85)
        focus = (0,-.87,2.85 if index != 9 else 2.83-.23*ramp(p,.72,1))
        camera.data.type = "PERSP"
        camera.data.lens = 34 if index != 8 else 43
        camera.location = (0,-6.66,2.82)
        camera.rotation_euler = (Vector(focus)-camera.location).to_track_quat("-Z","Y").to_euler()

    return scene, pose


def build(index, frames):
    duration = frames/30
    if index in (0,8,9):
        return road_scene(index,duration)
    if index == 7:
        return window_scene(duration)
    return optic_scene(index,duration)


if __name__ == "__main__":
    render(build)
