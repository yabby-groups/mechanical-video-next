"""Taipei 101, its suspended damper and a same-impulse model comparison."""
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from creative_study_stage import aim, ball, joint, line, material, mesh, ramp, render, shape, stretch, studio, tube


def response():
    step = .003
    mass, building_rate, ball_rate = .07, 2.45, 2.45*.94
    foundation = 2*building_rate*.025
    relative = 2*ball_rate*.16
    bare = roof = load = 0.
    bare_speed = roof_speed = 1.8
    load_speed = 0.
    states = []
    for _ in range(4300):
        states.append((bare,roof,load))
        connector = ball_rate**2*(load-roof)+relative*(load_speed-roof_speed)
        bare_speed += (-building_rate**2*bare-foundation*bare_speed)*step
        roof_speed += (-building_rate**2*roof-foundation*roof_speed+mass*connector)*step
        load_speed -= connector*step
        bare += bare_speed*step
        roof += roof_speed*step
        load += load_speed*step
    return states


RESPONSE = response()


def tower(name, x, y, scale, mat, trim):
    group = joint(name,(x,y,0))
    shape("Tower podium",(0,0,.16),(2.08*scale,1.78*scale,.32),trim,.07).parent = group
    shape("Tower plinth",(0,0,.72),(1.25*scale,1.18*scale,.95*scale),mat,.055).parent = group
    for i in range(8):
        low = (1.08+i*.64)*scale
        bottom, top = (.86-i*.022)*scale,(1.34-i*.023)*scale
        heights = (low,low+.615*scale)
        vertices = [(w/2*a,w/2*b,height)
                    for w,height in zip((bottom,top),heights,strict=True)
                    for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        pod = mesh("Bamboo-stack module", vertices,
                   [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
        pod.parent = group
        shape("Module cornice",(0,0,heights[1]),(top+.04,top+.04,.037*scale),trim,.012).parent = group
        for n in (1,2,3,4,5):
            portion = n/6
            width = (bottom+(top-bottom)*portion)/2
            height = low+.615*scale*portion
            shape("Facade floor band",(0,0,height),(2*width+.012,2*width+.012,.012*scale),trim,.002).parent = group
        if scale >= 1:
            for dx in (-.30,-.15,0,.15,.30):
                line("Facade vertical",( (dx,-bottom/2-.006,low),(dx,-top/2-.006,heights[1]) ),
                     .007*scale,trim).parent = group
    shape("Stepped crown",(0,0,6.57*scale),(.70*scale,.70*scale,.73*scale),mat,.025).parent = group
    tube("Spire",(0,0,6.91*scale),(0,0,7.84*scale),.059*scale,trim).parent = group
    return group


def city_scene(index,duration):
    scene,camera = studio("Taipei 101 from street level",(.083,.18,.23))
    glazed = material("Green-blue glass",(.081,.37,.40),.36,.28)
    trim = material("Facade bands",(.18,.40,.43),.47,.25)
    city = material("Buildings below",(.22,.29,.31),.18)
    cap = material("Street paving",(.108,.16,.17))
    beige = material("Limestone",(.53,.49,.38))
    tower("Taipei 101",0,.7,1,glazed,trim)
    shape("City block",(0,0,-.04),(21,13,.12),cap,.02)
    for i,(x,y,z) in enumerate([(-4.1,-.1,2.6),(3.3,1.3,1.5),(-2.34,1.4,1.32),
                                  (4.5,2.8,2.23),(-4,4,2.9),(2.4,4,3),(-1.94,5,1.6)]):
        shape("Neighbouring building",(x,y,z/2),(1.60,1.72,z),city if i%2 else beige,.055)
    for x in (-1.9,-1.1,1.12,1.91):
        tube("Street post",(x,-1.65,0),(x,-1.65,.86),.023,trim)
    for i in range(16):
        shape("Street paving joint",(-4.2+i*.56,-2.5,.03),(.015,1.64,.01),trim,0)
    gold = material("Observation level locator",(.93,.51,.06),.25,emission=.65)
    marker = line("Damper floor locator",[(.71,-.02,5.82),(1.44,-.40,5.82),
                  (2.04,-.79,5.5),(2.8,-.79,5.5)],.018,gold)
    inset = joint("Magnified view of the suspended mass",(3.62,-.79,5.5))
    sphere = ball("Steel sphere in the locator",(0,0,0),(.64,.64,.64),gold)
    sphere.parent = inset
    cable = material("Locator suspension",(.48,.57,.61),.32,emission=.18)
    suspension = [tube("Magnified suspension",(x,0,1.16),(x,0,.54),.021,cable)
                  for x in (-.24,.24)]
    for part in suspension:
        part.parent = inset

    def pose(t):
        scene["progress"] = t
        p = t/duration
        move = ramp(p,.16,.9)
        for part in (marker, sphere, *suspension):
            part.hide_render = index == 9 or t < 2.60
        if index == 0:
            aim(camera,(6.0-2.2*move,-13,5.9+1.3*move),(.22,.35,4.03+.60*move),16.1-3.1*move)
        else:
            aim(camera,(5.2+2.3*move,-11,6.7),(0,.32,4.37),14.3+1.8*move)
    return scene,pose


def model_scene(index,duration):
    scene,camera = studio("Equal impulse, two structures",(.044,.119,.16))
    ground = material("Model table",(.11,.18,.20))
    blue = material("Bare structure",(.22,.50,.63),.22)
    green = material("Damped structure",(.14,.62,.54),.20)
    gold = material("Suspended mass",(.88,.44,.072),.44)
    neutral = material("Datum",(.30,.35,.37),.28)
    bright = material("Impulse marker",(.88,.43,.13),emission=.7)
    shape("Comparison table",(0,0,.085),(9.15,3.3,.27),ground,.13)
    rigs = []
    for n,(x,mat) in enumerate(((-2.12,blue),(2.12,green))):
        foot = shape("Base foot",(x,0,.31),(1.4,1.14,.22),mat,.065)
        datum = line("Rest datum",[(x,.25,.44),(x,.25,4.03)],.011,neutral)
        sleeve = tube("Elastic shaft",(0,0,0),(0,0,2),.057,mat)
        head = shape("Roof mass",(x,0,3.25),(1.43,.97,.32),mat,.068)
        scale = line("Scale at roof",[(x-1.43,.30,3.41),(x+1.43,.30,3.41)],.013,neutral)
        ticks = []
        for k in range(-5,6):
            ticks.append(line("Scale division",[(x+k*.245,.3,3.38),(x+k*.245,.3,3.47)],.009,neutral))
        pulse = shape("Same initial push",(x-1.31,-.32,3.25),(.69,.16,.12),bright,.025)
        if index == 1 and n == 1:
            for obj in (foot,datum,sleeve,head,scale,*ticks):
                obj.hide_render = True
        rigs.append((x,sleeve,head,pulse))
    hanging = ball("Mass added to right structure",(2.12,-.38,2.36),(.31,.31,.31),gold)
    cable = tube("Suspension",(0,0,0),(0,0,2),.019,neutral)
    under = tube("Viscous connector",(0,0,0),(0,0,2),.038,gold)

    def pose(t):
        scene["progress"] = t
        p = t/duration
        u = max(0,p-.08)/.92
        if index == 2:
            # Hold the datum until the narration introduces the common push.
            elapsed = .45*max(0, t-2.5)/(duration-2.5)
        elif index == 3:
            elapsed = .45 + p*4.55
        else:
            elapsed = u*(11 if index == 6 else 3.9)
        bare,roof,load = RESPONSE[round(elapsed/.003)]
        for n,(x,sleeve,head,pulse) in enumerate(rigs):
            delta = (bare,roof)[n]
            stretch(sleeve,(x,0,.42),(x+delta,0,3.22))
            head.location.x = x+delta
            push_time = t-2.5 if index == 2 else t-.08*duration
            pulse.hide_render = index in (1, 3) or not -.24 <= push_time <= .36
            pulse.location.x = x-1.31+.45*ramp(push_time,-.24,.06)
        hanging.hide_render = cable.hide_render = under.hide_render = index==1
        hanging.location.x = 2.12+load
        hanging.location.z = max(2.21,3.09-sqrt(max(.2,.81-(load-roof)**2)))
        stretch(cable,(2.12+roof,-.26,3.15),hanging.location)
        stretch(under,(2.65+roof,-.36,2.11),hanging.location)
        aim(camera, (.15,-12,5.5),(-1.3 if index == 1 else 0,0,2.01),6.0 if index==1 else 9.24)
    return scene,pose


def swing_scene(duration):
    scene,camera = studio("Playground swing",(.16,.20,.22))
    metal = material("Painted swing frame",(.14,.43,.45),.18)
    orange = material("Wood seat",(.76,.36,.10))
    gray = material("Chain",(.38,.46,.48),.33)
    for x in (-1.72,1.72):
        top = (x,0,3.71)
        for y in (-1,1):
            tube("A-frame steel leg",(x,y,.05),top,.066,metal)
    tube("Cross beam",(-1.82,0,3.71),(1.82,0,3.71),.082,metal)
    swing = joint("Swing pivot",(0,0,3.66))
    for x in (-.45,.45):
        tube("Chain",(x,0,0),(x,0,-2.29),.022,gray).parent = swing
    shape("Seat",(0,0,-2.30),(1.07,.51,.105),orange,.043).parent=swing
    action = material("Applied push",(.97,.51,.11),emission=.72)
    stem = tube("Push direction", (0,0,0),(0,0,2),.025,action,12)
    arrow = ball("Push point",(0,0,0),(.059,.059,.059),action)

    def pose(t):
        scene["progress"] = t
        p = t/duration
        phase = (t*2.52)%tau
        amplitude = .46*(.58+.42*ramp(p,.12,.81))
        angle = amplitude*sin(phase)
        swing.rotation_euler.x = angle
        seat = Vector((0,2.30*sin(angle),3.66-2.30*cos(angle)))
        stem.hide_render = arrow.hide_render = phase > .43
        arrow.location = seat + Vector((0,-.26,.09))
        stretch(stem, arrow.location-Vector((0,.78,.0)), arrow.location)
        aim(camera,(6.35,-8.2,5.12),(0,0,1.94),5.83-.62*ramp(p,.47,.95))
    return scene,pose


def damper_room(index,duration):
    scene,camera = studio("Damper observation floor",(.07,.09,.115))
    gold = material("Golden steel",(.90,.45,.067),.56,.29)
    metal = material("Damper rods",(.43,.55,.63),.58,.24)
    tube_metal = material("Hydraulic housings",(.13,.21,.27),.50,.36)
    safety = material("Guard rail",(.26,.37,.41),.46)
    concrete = material("Concrete opening",(.22,.25,.28),.03,.67)
    inner = joint("Mass assembly",(0,0,0))
    ball("660-ton suspended steel sphere",(0,0,2.94),(1.37,1.37,1.37),gold).parent = inner
    for row in (-1.0,-.68,-.345,0,.345,.68,1.0):
        ring_radius = sqrt(1.37**2-row**2)
        line("Plate weld line",[(ring_radius*cos(tau*i/80),ring_radius*sin(tau*i/80),2.94+row)
                                for i in range(81)],.010,gold).parent = inner
    tube("Mass lower attachment",(0,0,.99),(0,0,1.77),.27,gold).parent = inner
    dampers = []
    cables = []
    for i in range(8):
        angle = i*tau/8
        foot = (2.66*cos(angle),2.66*sin(angle),.50)
        head = (.31*cos(angle),.31*sin(angle),1.08)
        casing = tube("Primary hydraulic cylinder",(0,0,0),(0,0,2),.098,tube_metal)
        rod = tube("Chrome damper rod",(0,0,0),(0,0,2),.053,metal)
        shape("Floor clevis",foot,(.35,.35,.28),tube_metal,.043)
        dampers.append((casing,rod,foot,head))
        moving_end = (.49*cos(angle),.49*sin(angle),3.97)
        anchor = (.62*cos(angle),.62*sin(angle),6.10)
        cable = tube("Suspension cable",(0,0,0),(0,0,2),.025,metal)
        cables.append((cable, moving_end, anchor))
    for z in (.41,3.37,5.02):
        for sign in (-1,1):
            shape("Observation deck side",(sign*3.76,0,z),(1.44,7.7,.14),concrete,.03)
            shape("Walkway rear",(0,sign*3.47,z),(6.21,1.02,.14),concrete,.03)
    for n in range(10):
        y = -3.13+n*.7
        for x in (-3.04,3.04):
            tube("Deck railing post",(x,y,3.40),(x,y,3.96),.026,safety)
    for x in (-3.04,3.04):
        tube("Deck handrail",(x,-3.30,3.96),(x,3.28,3.96),.040,safety)
    limit = line("Limit ring",[(.83*cos(tau*n/72),.83*sin(tau*n/72),.91)
                               for n in range(73)],.059,metal)

    def pose(t):
        scene["progress"] = t
        p = t/duration
        delta = (.24 if index != 8 else .45)*sin(t*1.9)
        inner.location.x = delta
        limit.hide_render = index == 7
        for cable, moving_end, anchor in cables:
            stretch(cable, Vector(moving_end)+inner.location, anchor)
        for casing, rod, foot, head in dampers:
            target = Vector(head)+inner.location
            mid = Vector(foot)+(target-Vector(foot)).normalized()*1.34
            stretch(casing,foot,mid)
            stretch(rod,mid,target)
        if index == 5:
            aim(camera,(4.35,-5.65,2.61),(.06,-.16,.98),4.85)
        elif index == 8:
            aim(camera,(5.7,-7.55,4.75),(0,0,1.12),4.95)
        else:
            aim(camera,(6.45-1.0*ramp(p,0,1),-8.37,5.75),(0,0,3.09),7.11)
    return scene,pose


def build(index,frames):
    duration=frames/30
    if index in (0,9):
        return city_scene(index,duration)
    if index in (1,2,3,6):
        return model_scene(index,duration)
    if index == 4:
        return swing_scene(duration)
    return damper_room(index,duration)


if __name__ == "__main__":
    render(build)
