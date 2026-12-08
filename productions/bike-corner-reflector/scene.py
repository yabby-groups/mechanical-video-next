"""Original bicycle model and geometric ray tracing for a corner reflector."""
from math import cos, pi, sin, tau
from pathlib import Path
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "music-box-cylinder"))
from stage import aim, area, line, material, mesh, render, setup, shape, smooth, tube

APERTURE = 2.4
SOURCE = (.98, .70, .72)
DIRECTION = (-.54, -.69, -.48)


def corner_trace(origin=SOURCE, direction=DIRECTION, aperture=APERTURE):
    point = Vector(origin)
    velocity = Vector(direction).normalized()
    result = [point.copy()]
    order = []
    for _ in range(4):
        candidates = [(-point[axis]/velocity[axis], axis)
                      for axis in range(3) if velocity[axis] < -1e-6 and point[axis] > 1e-6]
        if sum(velocity) > 1e-6:
            candidates.append(((aperture-sum(point))/sum(velocity), 3))
        distance, wall = min(candidates)
        point += velocity * distance
        result.append(point.copy())
        if wall == 3:
            break
        velocity[wall] *= -1
        order.append(wall)
    return result, velocity, order


def bicycle(paint, rubber, steel, panel, red):
    for y in (-1.61, 1.61):
        circle = [(0,y+.78*sin(i*tau/96),.81+.78*cos(i*tau/96)) for i in range(97)]
        line("Tire",circle,.075,rubber)
        line("Alloy rim",[(0,y+.704*sin(i*tau/96),.81+.704*cos(i*tau/96))
                          for i in range(97)],.033,steel)
        for i in range(24):
            theta=i*tau/24
            line("Tension spoke",[(-.065*(-1)**i,y,.81),(0,y+.70*sin(theta),.81+.70*cos(theta))],
                 .006,steel)
        tube("Wheel hub",(-.13,y,.81),(.13,y,.81),.061,steel)
    rear=(0,-1.61,.81)
    seat=(0,-.53,2.18)
    pedal=(0,-.21,1.0)
    neck=(0,1.03,2.11)
    neck_base=(0,1.15,1.73)
    for name,a,b,r in [
        ("Rear seat stay",rear,seat,.043), ("Rear chain stay",rear,pedal,.046),
        ("Seat tube",seat,pedal,.073),("Top tube",seat,neck,.061),
        ("Down tube",neck_base,pedal,.087),("Head tube",neck,neck_base,.089),
        ("Front fork",neck_base,(0,1.61,.81),.048)
    ]:
        tube(name,a,b,r,paint)
    tube("Saddle post",seat,(0,-.60,2.46),.038,steel)
    shape("Saddle",(0,-.65,2.45),(.30,.63,.13),rubber,.057)
    tube("Handlebar stem",neck,(0,1.19,2.60),.043,steel)
    line("Urban riser bar",[(-.53,1.23,2.63),(-.30,1.29,2.63),(0,1.19,2.60),
                           (.30,1.29,2.63),(.53,1.23,2.63)],.039,steel)
    for x in (-.45,.45):
        shape("Rubber grip",(x,1.23,2.63),(.21,.12,.108),rubber,.039)
        tube("Crank",(.02 if x>0 else -.02,-.21,1.0),(x*.61,-.11,1.13 if x>0 else .87),.033,steel)
    coat = shape("Rear reflector molded rim",(0,-.91,2.30),(.53,.16,.27),panel,.067)
    readout = shape("Red molded reflector insert",(0,-1.005,2.30),(.465,.034,.203),red,.036)
    for ix in range(8):
        for iz in range(3):
            x,z=(ix-3.5)*.051,2.30+(iz-1)*.051
            obj=shape("Reflector texture",(x,-1.027,z),(.033,.009,.032),red,.004)
            obj.rotation_euler.y=pi/4
    return coat,readout


def corner(name, size, offset, materials):
    a,b,c,d = [Vector(co)+Vector(offset) for co in
               [(0,0,0),(size,0,0),(0,size,0),(0,0,size)]]
    for index, coords in enumerate(((a,c,d),(a,b,d),(a,b,c))):
        mesh(f"{name} perpendicular face {index}",coords,[(0,1,2)],materials[index])


def arrow(name, a, b, radius, mat):
    axis = Vector(b) - Vector(a)
    tip = Vector(b)
    obj = tube(name, a, b, radius, mat, 12)
    return obj, axis, tip


def show_segment(obj, start, end, fraction):
    obj.hide_render = fraction <= .001
    fraction=max(.001, min(1, fraction))
    obj.location=start+(end-start)*fraction/2
    obj.scale.z=fraction


def build(index, count):
    scene,camera=setup("From a lamp to the bicycle", (.14,.27,.40), .37)
    scene["shot_index"]=index
    paint=material("Petrol blue bicycle lacquer",(.019,.21,.28),.50,.31)
    rubber=material("Tires and saddle",(.022,.035,.062),.02,.67)
    steel=material("Brushed spokes",(.40,.58,.63),.62,.32)
    housing=material("Dark gray reflector molding",(.067,.075,.098),.10,.41)
    red=material("Red optical polymer",(.45,.014,.037),.29,.25,.20)
    shader=red.node_tree.nodes.get("Principled BSDF")
    beam=material("Visualized incident light",(.05,.37,.95),emission=2.0)
    return_beam=material("Visualized returned light",(.98,.045,.035),emission=2.4)
    outward=material("Visualized mirror reflection",(.99,.42,.045),emission=2.1)
    edge=material("Corner edges",(.41,.63,.78),.22,.33, .42)
    faces=[material("Perpendicular optical face "+str(i),color,.36,.38)
           for i,color in enumerate(((.145,.32,.49),(.14,.42,.40),(.38,.26,.46)))]
    area(scene,"Sky fill",(-4,-2,6),(0,0,1.3),440,7,(.54,.7,1))
    area(scene,"Streetlight",(-2,2,5),(0,0,1),290,5,(1,.69,.37))
    area(scene,"Rim light",(3,4,4),(0,0,1),550,4,(.57,.75,1))

    def segment(name,a,b,mat,radius=.019):
        a,b=Vector(a),Vector(b)
        obj,_,_=arrow(name,a,b,radius,mat)
        return obj,a,b

    path = []
    if index in (0,5):
        _,insert=bicycle(paint,rubber,steel,housing,red)
        for y in range(-10,10,3):
            shape("Lane marking",(-2.15,y,.003),(.091,1.15,.008),steel,.001)
        for x in (-.21,.21):
            shape("Car lamp housing",(x,-5.7,1.25),(.29,.28,.14),housing,.042)
            shape("Lamp front",(x,-5.53,1.25),(.22,.033,.07),beam,.019)
        post=Vector((0,-5.45,1.44))
        reflector=Vector((0,-1.03,2.30))
        path=[segment("Source direction",post,reflector,beam,.012),
              segment("Return direction",reflector+Vector((.03,0,.02)),post+Vector((.03,0,.02)),return_beam,.013)]
    elif index in (1,4):
        source=Vector((-2.18,-2.18,.86))
        hit=Vector((1.26,0,.97))
        velocity=(hit-source).normalized()
        reflected=velocity.reflect(Vector((0,-1,0)))
        optical=shape("One flat mirror",(1.26,.055,.98),(1.12,.13,1.38),steel,.045)
        panel=shape("Red retroreflector",(1.26,-.018,.98),(1.16,.14,1.42),red,.070)
        shape("Common fixture",(1.26,.14,.24),(1.7,.73,.45),housing,.056)
        shape("Lamp",(source.x,source.y,.75),(.49,.39,.46),housing,.055)
        shape("Lamp origin",(source.x,source.y+.10,.96),(.22,.18,.105),beam,.03)
        path=[segment("Same incoming ray",source,hit,beam),
              segment("Flat mirror outgoing ray",hit,hit+reflected*2.6,outward),
              segment("Corner array return ray",hit+Vector((0,0,.035)),source+Vector((0,0,.035)),return_beam)]
        if index==4:
            for sign in (-1,1):
                path.append(segment("Return spread boundary",hit,source+Vector((sign*.39,0,.12)),return_beam,.008))
            for x in (source.x,source.x+.97):
                shape("Observer position",(x,source.y-.15,.14),(.25,.25,.27),edge,.04)
    elif index==2:
        shape("Molded reflector rear",(-.30,0,.23),(5.08,2.66,.39),housing,.105)
        for row in range(4):
            for column in range(8):
                corner("Molded microprism",.31,(-2.50+.58*column,-1.04+.57*row,.43),
                       (red,red,red))
        offset=(.69,-.23,.60)
        corner("Enlarged element",1.61,offset,faces)
        a=Vector(offset)
        for axis in range(3):
            b=a.copy()
            b[axis]+=1.61
            line("Edge of three-face element",[a,b],.028,edge)
    else:
        points,outgoing,order=corner_trace()
        incoming=Vector(DIRECTION).normalized()
        offset=Vector((-.67,-.34,.68))
        corner("Cutaway trihedral",APERTURE,offset,faces)
        for axis in range(3):
            end=offset.copy()
            end[axis]+=APERTURE
            line(f"Fold edge {axis}",[offset,end],.018,edge)
        extended=[points[0]-incoming*1.20,*points,points[-1]+outgoing*1.35]
        position=[p+offset for p in extended]
        for i,(start,end) in enumerate(zip(position,position[1:])):
            path.append(segment(f"Geometric ray segment {i}",start,end,
                                beam if i<4 else return_beam,.024))
        scene["reflection_order"]=order
        scene["incoming"]=list(incoming)
        scene["outgoing"]=list(outgoing)
        scene["wall_points"]=[list(p) for p in points[1:4]]

    def pose(time):
        fraction=time/max(count/30, 1/30)
        scene["progress"]=fraction
        if index in (0,5):
            # The return changes with viewpoint. This is a diagrammatic gain, no lamp inside the lens.
            if index==0:
                side=smooth((time-1.15)/2.50)
            else:
                side=smooth((time-5.65)/1.50)-smooth((time-8.60)/1.68)
            scene["observer_offset"]=side
            shader.inputs["Emission Strength"].default_value=.11+4.6*(1-side)**3
            aim(camera,(1.02+3.89*side,-8.7+2.0*side,4.30),(0,-.26,1.48),6.04)
            for obj,start,end in path:
                show_segment(obj,start,end,smooth((time-.28)/.6)*(1 if index==0 else .6))
                obj.hide_render=True
        elif index in (1,4):
            use_mirror=index==1 and time < count/60
            optical.hide_render=not use_mirror
            panel.hide_render=use_mirror
            for i,(obj,start,end) in enumerate(path):
                visible=(i==0 or (i==1 and use_mirror) or (i>=2 and not use_mirror))
                if i==0:
                    progress=smooth((time-.35)/1.35)
                elif use_mirror:
                    progress=smooth((time-1.65)/1.36)
                else:
                    progress=smooth((time-(count/60 if index==1 else .7))/1.25)
                show_segment(obj,start,end,progress if visible else 0)
            scene["use_mirror"]=use_mirror
            aim(camera,(.5,-5.7,7.7),(.20,-.73,.40),6.90)
        elif index==2:
            zoom=smooth((time-.3)/4.5)
            aim(camera,(3.25,-5.4,5.3),(-.15+zoom*.81,.06,.64),6.20-1.66*zoom)
        else:
            for (obj,start,end), onset in zip(path,(.75,2.45,3.75,5.05,6.40,8.25),strict=True):
                progress=smooth((time-onset)/1.23)
                show_segment(obj,start,end,progress)
            aim(camera,(5.7,4.5,6.7),(.62,.66,1.67),6.9)
    return scene,pose


if __name__ == "__main__":
    render(build)
