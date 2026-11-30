"""Original 400A exterior and a qualitative pilot-diaphragm cutaway."""
import argparse
import json
from math import atan2, cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

COMMON = runpy.run_path(str(Path(__file__).parents[1] / "quarter-turn-faucet" / "scene.py"))
block, camera, cylinder, ease, group, material, pipe, ring, setup, surface = (
    COMMON[key] for key in ("block", "camera", "cylinder", "ease", "group", "material",
                            "pipe", "ring", "setup", "surface")
)

SEAT_Z = 5.70
PILOT_Z = 6.35
LIFT = .28
TRAVEL = .36
LOW_FLOAT = 3.67
CUT = dict(start=0, end=pi, sides=52)


def palette():
    return {
        "stage": material("Deep slate", (.025,.047,.067), roughness=.63),
        "porcelain": material("Soft ceramic glaze", (.78,.86,.87), roughness=.22),
        "rim": material("Glazed section edge", (.98,.99,1), roughness=.30),
        "cap": material("Black acetal", (.052,.072,.076), roughness=.29),
        "float": material("Black float cup", (.060,.082,.09), roughness=.26),
        "shaft": material("Cast gray polymer", (.33,.41,.42), roughness=.35),
        "thread": material("Black threaded shank", (.062,.085,.093), roughness=.39),
        "seat": material("Sectioned valve body", (.49,.58,.61), roughness=.38),
        "rubber": material("Diaphragm rubber • highlighted", (.64,.18,.045), roughness=.47),
        "rod": material("Lever overlay", (.84,.43,.075), roughness=.31),
        "water": material("Tank water", (.023,.29,.45), roughness=.29, glow=.22),
        "flow": material("Fresh water paths", (.015,.44,.68), roughness=.26, glow=.45),
        "pulse": material("Moving water glints", (.20,.84,1), roughness=.22, glow=.8),
        "pilot": material("Pilot water path", (.55,.23,.83), roughness=.30, glow=.55),
        "pressure": material("Pressure overlay", (.66,.30,.88), roughness=.28, glow=.75),
        "flapper": material("Flush seal", (.36,.14,.10), roughness=.45),
        "seam": material("Water level marker", (.28,.82,.92), roughness=.3, glow=.46),
    }


def profile(name, points, finish, parent, cut=False):
    return ring(name, points, finish, parent, **(CUT if cut else {"sides":64}))


def rod_between(name, first, last, radius, finish, parent):
    obj = cylinder(name, radius, 1, 0, finish, parent, sides=20, edge=0)
    return place_rod(obj, first, last)


def place_rod(obj, first, last):
    a, b = Vector(first), Vector(last)
    obj.location = (a+b)/2
    obj.rotation_euler = (b-a).to_track_quat("Z","Y").to_euler()
    obj.scale.z = (b-a).length
    return obj


def sphere(name, radius, finish, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=radius)
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.data.materials.append(finish)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


class MovingFlow:
    def __init__(self, name, points, radius, f, parent, small=False, bead_count=7):
        self.radius = radius
        self.points = [Vector(point) for point in points]
        self.pipe = pipe(name, self.points, radius, f["pilot" if small else "flow"], parent)
        self.beads = [sphere(f"{name} • glint {i+1}", max(.017, radius*.58), f["pulse"], parent)
                      for i in range(bead_count)]
        self.set_points(self.points)

    def set_points(self, points):
        self.points = [Vector(point) for point in points]
        for knot, point in zip(self.pipe.data.splines[0].points,self.points,strict=True):
            knot.co = (*point,1)
        self.segments = [(a,b,(b-a).length) for a,b in zip(self.points,self.points[1:])]
        self.length = sum(length for _,_,length in self.segments)

    def sample(self, distance):
        for a,b,length in self.segments:
            if distance <= length:
                return a.lerp(b,distance/length)
            distance -= length
        return self.points[-1]

    def show(self, amount, time, speed=1.6):
        self.pipe.hide_render = amount <= .04 or self.radius < .01
        for i,bead in enumerate(self.beads):
            offset = (time*speed/self.length+i/len(self.beads))%1
            bead.location = self.sample(offset*self.length)
            bead.hide_render = amount <= .04
            size = max(.18,amount) * (.55+.45*sin(pi*offset))
            bead.scale = (size,size,size*1.8)


def mold_exterior(f, x=0, color_marks=False):
    root = group("Fluidmaster 400A • exterior", (x,0,0))
    profile("Valve shank", ((.15,-.74),(.30,-.74),(.30,.11),(.23,.16),(.20,3.05),(.15,3.05)),f["thread"],root)
    for i in range(13):
        cylinder("Visible thread",.307,.022,-.72+i*.053,f["thread"],root,sides=44,edge=.006)
    cylinder("Mounting nut",.51,.19,-.07,f["cap"],root,sides=8,edge=.028)
    profile("Riser", ((.23,.16),(.37,.16),(.37,5.46),(.48,5.68),
            (.48,5.93),(.25,5.93),(.23,5.44)),f["shaft"],root)
    cylinder("Height collar",.41,.21,1.45,f["seat"],root,edge=.035)
    for i in range(8):
        angle=i*tau/8
        block("Valve collar rib",(.44*cos(angle),.44*sin(angle),5.70),(.082,.085,.31),f["seat"],root,edge=.017)
    cap = group("Removable valve cover",parent=root)
    profile("Cover skirt", ((.48,5.86),(.64,5.86),(.60,6.36),(.56,6.39),
                            (.005,6.39),(.005,6.30),(.48,6.30)),f["cap"],cap)
    float_cup = group("Float cup", (0,0,LOW_FLOAT), root)
    profile("Molded float cup", ((.405,-.57),(.74,-.57),(.87,-.48),(.88,-.17),
            (.94,-.15),(.93,.53),(.88,.59),(.407,.59),(.377,.49),(.38,-.48)),f["float"],float_cup)
    for i in range(16):
        angle=i*tau/16
        rib=block("Float molding rib",(.925*cos(angle),.925*sin(angle),.13),(.055,.059,.44),f["cap"],float_cup,edge=.017)
        rib.rotation_euler.z=angle
    rod_finish = f["rod"] if color_marks else f["cap"]
    block("Float adjustment guide",(1.00,0,.06),(.42,.25,.27),f["cap"],float_cup)
    rod = group("Adjustment stem",(1.24,0,LOW_FLOAT),root)
    cylinder("Adjustment screw",.076,2.86,1.12,rod_finish,rod,sides=22,edge=.012)
    for j in range(15):
        cylinder("Adjustment screw thread",.099,.022,-.30+j*.073,rod_finish,rod,sides=22,edge=.003)
    cylinder("Adjustment head",.123,.16,2.37,rod_finish,rod,sides=20,edge=.018)
    pivot=Vector((.47,0,6.22))
    lever = rod_between("Cap lever",pivot,(1.24,0,6.03),.086,rod_finish,root)
    return root, cap, float_cup, rod, lever


def outside_pose(parts, fraction):
    _,_,floating,stem,lever = parts
    floating.location.z = LOW_FLOAT + TRAVEL*fraction
    stem.location.z = floating.location.z
    point = (.47,0,6.22)
    angle = atan2(-.19+TRAVEL*fraction,.77)
    tip = (.47+.793*cos(angle),0,6.22+.793*sin(angle))
    place_rod(lever,point,tip)


def cross_section(f, show_head):
    root = group("Pilot-operated diaphragm • qualitative geometry")
    profile("Body and valve seat", ((.335,4.75),(.58,4.75),(.58,5.54),(.66,5.54),
             (.66,SEAT_Z),(.335,SEAT_Z)),f["seat"],root,True)
    profile("Lower outlet wall", ((1.18,4.94),(1.39,4.94),(1.39,5.89),
              (1.18,5.89)),f["shaft"],root,True)
    profile("Upper control chamber wall", ((.98,5.84),(1.43,5.84),(1.43,6.44),
              (1.34,6.49),(.20,6.49),(.20,6.38),(1.11,6.38),(1.11,5.96),(.98,5.96)),f["seat"],root,True)
    profile("Cap exterior section", ((1.43,5.80),(1.56,5.81),(1.50,6.54),(1.43,6.57),
              (.10,6.57),(.10,6.49),(1.32,6.49),(1.43,6.41)),f["cap"],root,True)
    profile("Opening lip", ((.055,6.315),(.17,6.315),(.17,6.49),(.055,6.49)),f["seat"],root,True)

    diaphragm = profile("Flexible diaphragm with clamped rim", (
        (.005,SEAT_Z),(.43,SEAT_Z),(.70,SEAT_Z),(.88,5.82),(1.06,5.86),(1.28,5.86),
        (1.28,5.99),(1.05,5.99),(.86,5.95),(.70,5.86),(.43,5.86),(.005,5.86)),f["rubber"],root,True)
    base = diaphragm.shape_key_add(name="Closed")
    raised = diaphragm.shape_key_add(name="Water displaces seal")
    for i,point in enumerate(base.data):
        radius=point.co.xy.length
        raised.data[i].co.z += LIFT * (1-ease(radius,.62,1.07))

    plug = group("Pilot plug", (0,-.035,PILOT_Z),root)
    cylinder("Pilot sealing element",.106,.118,.025,f["rod"],plug,sides=32,edge=.018)
    cylinder("Pilot nose",.064,.05,-.009,f["rod"],plug,sides=32,edge=.007)
    cylinder("Pilot pin",.043,.33,.22,f["rod"],plug,sides=20,edge=.008)
    pivot = (.67,0,6.82)
    pivot_axle = cylinder("Fixed lever pivot",.105,.30,0,f["seat"],root,sides=22,edge=.018)
    pivot_axle.location=pivot
    pivot_axle.rotation_euler.x=pi/2
    lever = rod_between("Pilot lever",(0,0,6.76),(1.52,0,6.98),.105,f["rod"],root)
    pushrod = rod_between("Control rod",(1.48,0,5.6),(1.48,0,6.98),.072,f["rod"],root)
    if not show_head:
        lever.hide_render = pushrod.hide_render = pivot_axle.hide_render = True

    feed = MovingFlow("Metering passage", [(.18,-.14,5.29),(.235,-.14,5.38),(.30,-.14,5.46),
                (.33,-.14,5.53),(.32,-.14,6.05),(.42,-.14,6.18),(.76,-.14,6.21)],.028,f,root,True,5)
    vent = MovingFlow("Pilot discharge", [(.62,-.15,6.23),(.17,-.15,6.25),(.005,-.15,6.32),
                (.005,-.19,6.50),(-.18,-.19,6.60),(-.61,-.19,6.60),(-1.60,-.19,6.49)],.034,f,root,True,6)
    inlet = MovingFlow("Mains below the seat",[(0,-.13,4.79),(0,-.13,5.59)],.115,f,root,bead_count=5)
    outlet = MovingFlow("Main discharge to tank",[(0,-.145,5.61),(0,-.145,5.84),
                (-.58,-.145,5.84),(-.83,-.145,5.83),(-.96,-.145,5.61),
                (-.96,-.145,5.26),(-1.02,-.145,4.98)],.09,f,root,bead_count=9)

    arrows = []
    for x in (-.91,-.52,0,.52,.91):
        pts=[(x-.11,-.22,5.97),(x+.11,-.22,5.97),(x,-.22,5.83),
             (x-.045,-.22,5.97),(x+.045,-.22,5.97),(x+.045,-.22,6.21),(x-.045,-.22,6.21)]
        arrow=surface("Pressure on upper diaphragm",pts,[(0,1,2),(3,4,5,6)],f["pressure"],root)
        arrows.append(arrow)
    lower = []
    for x in (-.22,.22):
        pts=[(x-.09,-.22,5.50),(x+.09,-.22,5.50),(x,-.22,5.61),
             (x-.034,-.22,5.50),(x+.034,-.22,5.50),(x+.034,-.22,5.24),(x-.034,-.22,5.24)]
        lower.append(surface("Inlet pressure below diaphragm",pts,[(0,1,2),(3,4,5,6)],f["flow"],root))
    return root,diaphragm,raised,plug,lever,pushrod,feed,vent,inlet,outlet,arrows,lower


def section_pose(parts, t, pilot, pressure, opening, shot):
    _,_,shape,plug,lever,pushrod,feed,vent,inlet,outlet,arrows,lower=parts
    shape.value=opening
    plug.location.z=PILOT_Z+.165*pilot
    angle=.13-.25*pilot
    pivot = Vector((.67,0,6.82))
    pin = pivot + Vector((-.67*cos(angle),0,-.67*sin(angle)))
    tip = pivot + Vector((.85*cos(angle),0,.85*sin(angle)))
    place_rod(lever,pin,tip)
    place_rod(pushrod,(tip.x,0,tip.z-1.29),tip)
    feed.show((1-pressure) if shot in (5,6,8) else 0,t,.83)
    vent.show(pilot if shot in (5,6,8) else 0,t,1.45)
    inlet.show(opening, t,2.3)
    gap_z = SEAT_Z + LIFT*opening*.5
    outlet.set_points([(0,-.145,5.61),(0,-.145,gap_z),(-.58,-.145,gap_z),
                       (-.83,-.145,gap_z),(-.96,-.145,5.61),
                       (-.96,-.145,5.26),(-1.02,-.145,4.98)])
    outlet.pipe.data.bevel_depth=.075*opening
    outlet.show(opening,t,2.5)
    for arrow in arrows:
        arrow.hide_render = shot != 7 or pressure < .40
        arrow.location.z=.055*(1-pressure)
    for arrow in lower:
        arrow.hide_render = shot != 7


def tank(f, x=-1.54):
    parts = mold_exterior(f,x)
    root = group("Cistern cutaway")
    block("Ceramic tank floor",(0,.10,-.25),(7.18,3.47,.45),f["porcelain"],root,.19)
    block("Ceramic back wall",(0,1.68,3.38),(7.18,.34,7.10),f["porcelain"],root,.14)
    for side in (-1,1):
        block("Ceramic side wall",(side*3.43,.11,3.39),(.34,3.20,6.82),f["porcelain"],root,.15)
        block("Front plane of cut wall",(side*3.43,-1.48,3.39),(.34,.068,6.74),f["rim"],root,.024)
    water = block("Tank water volume",(0,0,0),(6.53,2.99,1),f["water"],root,.0)
    lip=pipe("Near edge of water surface",[(-3.25,-1.48,0),(3.25,-1.48,0)],.022,f["seam"],root)
    water.visible_shadow=False
    # The near face is translucent so viewers can track the body and the bottom seal.
    shader = f["water"].node_tree.nodes.get("Principled BSDF")
    shader.inputs["Alpha"].default_value=.27
    f["water"].surface_render_method="BLENDED"
    surface_top=block("Water surface",(0,0,0),(6.53,2.99,.018),f["water"],root,0)
    riser=group("Overflow and flush seal",(1.65,0,0),root)
    profile("Overflow standpipe",((.26,.32),(.36,.32),(.36,4.13),(.26,4.13)),f["shaft"],riser)
    profile("Overflow rim",((.244,4.03),(.396,4.03),(.396,4.14),(.244,4.14)),f["seat"],riser)
    cylinder("Flush valve seat",.83,.19,.17,f["seat"],riser,edge=.04)
    flush=group("Flush seal",parent=riser)
    flapper=cylinder("Flush seal disc",.69,.15,.32,f["flapper"],flush,edge=.052)
    flapper.location.x=-.25
    block("Flapper hinge",(.39,0,.28),(.32,.77,.26),f["flapper"],riser)
    pipe("Refill tube clipped above the overflow inlet",[(x+.39,.25,5.84),(x+1.15,.55,5.99),
         (.32,.53,5.68),(1.40,.45,5.05),(1.67,.17,4.90),(1.67,.02,4.84)],.070,
         f["cap"],root,bezier=True)
    water_streams = [
        MovingFlow("Tank refill",[(x-.22,-.42,z) for z in (1.49,1.14,.80,.43,.15)],
                   .053,f,root,bead_count=7),
        MovingFlow("Bowl refill through refill hose",[(1.67,.02,z) for z in (4.84,4.58,4.34,4.13)],
                   .070,f,root,bead_count=4),
        MovingFlow("Water overtopping the standpipe",[(2.39,-.2,4.30),(2.10,-.17,4.28),
                   (1.89,-.16,4.18),(1.70,-.15,4.07),(1.66,-.15,3.65)],.074,f,root,bead_count=6),
        MovingFlow("Loss at flush seal",[(.62,-.39,.41),(1.0,-.37,.35),(1.39,-.35,.29),
                   (1.51,-.25,.16),(1.52,-.18,-.24)],.075,f,root,bead_count=6),
    ]
    return parts,water,lip,surface_top,flush,water_streams


def tank_pose(parts,t,water_z,float_fraction,flow,spill=0,leak=0,flushing=0):
    exterior,water,lip,top,flush,streams=parts
    water.scale.z=max(water_z,.02)
    water.location.z=water_z/2
    lip.location.z=top.location.z=water_z
    outside_pose(exterior,float_fraction)
    flush.rotation_euler.y=-flushing*.27
    for track,amount in zip(streams,(flow,flow,spill,leak),strict=True):
        track.show(amount,t,2.0)


def exploded(f):
    parts=mold_exterior(f,color_marks=True)
    root=parts[0]
    seal=group("242 rubber seal",parent=root)
    profile("Flexible 242 seal",((.042,5.99),(.12,5.99),(.21,6.04),(.33,5.995),
             (.50,6.02),(.55,6.09),(.55,6.15),(.50,6.18),(.34,6.12),(.23,6.16),
             (.14,6.20),(.042,6.20)),f["rubber"],seal)
    profile("Valve body exposed under removable cover",((.12,5.87),(.60,5.87),(.61,5.97),(.12,5.97)),
             f["seat"],root)
    return parts,seal


def build(shot):
    scene,cam=setup(shot)
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.065,.110,.16,1)
    scene.eevee.taa_render_samples=5
    scene.eevee.shadow_ray_count=1
    for light in bpy.data.lights:
        light.energy *= .75
        light.use_shadow = light.name=="Window"
    f=palette()
    if shot not in range(4,9):
        block("Continuous stage",(0,0,-.84),(150,150,.16),f["stage"],edge=0)
    if shot in (0,1,9,10,11):
        system=tank(f)

        def pose(t):
            if shot in (0,11):
                start,stop = (.24,1.27) if shot==0 else (.40,2.16)
                level=ease(t,start,stop)
                closed=ease(t,stop-.17,stop+.23)
                target=(-.38,0,3.62) if shot==0 else (0,0,3.55)
                direction=(.14,-1,.15) if shot==0 else (.23,-1,.22)
                scale=11.7 if shot==0 else 13.6
                tank_pose(system,t,3.34+.64*level,level,1-closed)
            elif shot==1:
                drain=ease(t,.8,2.75)
                fill=ease(t,3.45,7.75)
                target,direction,scale=(0,0,3.52),(.19,-1,.23),13.8
                tank_pose(system,t,3.98-2.55*drain+2.6*fill,1-ease(t,1.0,2.17),
                          ease(t,2.06,2.77),flushing=drain*(1-ease(t,2.75,3.21)))
            elif shot==9:
                rise=ease(t,1.38,4.1)
                target,direction,scale=(.90,0,3.97),(.23,-1,.31),8.8
                tank_pose(system,t,3.84+.49*rise,1,1,spill=ease(t,3.0,4.2))
            else:
                drain=ease(t,.75,4.76)
                refill=ease(t,4.74,7.67)
                target,direction,scale=(.12,0,2.59),(.21,-1,.20),11.48
                tank_pose(system,t,3.81-2.02*drain+1.28*refill,1-ease(t,3.24,4.5),
                          ease(t,4.52,5.2),leak=1)
            camera(cam,target,direction,scale-.26*ease(t,0,6))

        def measure(graph):
            return {"water":system[2].evaluated_get(graph).location.z,
                    "float":system[0][2].evaluated_get(graph).location.z}
    elif shot==2:
        parts=mold_exterior(f,color_marks=True)

        def pose(t):
            step=ease(t,2.34,4.42)
            outside_pose(parts,step)
            camera(cam,(.30,0,3.83+.69*ease(t,0,5)),(.28,-1,.145),11.0-3.4*ease(t,.3,5.5))

        def measure(graph):
            return {"float":parts[2].evaluated_get(graph).location.z}
    elif shot==3:
        parts,seal=exploded(f)
        cap=parts[1]
        lever=parts[4]
        lever.hide_render=True

        def pose(t):
            cap.location.z=1.53*ease(t,.58,2.37)*(1-ease(t,5.27,7.35))
            seal.location.z=.75*ease(t,1.85,3.53)*(1-ease(t,4.92,6.22))
            camera(cam,(.138,0,6.43),(.43,-1,.29),6.33-.30*ease(t,0,7.3))

        def measure(graph):
            return {"cover":cap.evaluated_get(graph).location.z,
                    "seal":seal.evaluated_get(graph).location.z}
    else:
        parts=cross_section(f,show_head=shot in (6,8))

        def pose(t):
            pilot,pressure,opening=1,.15,1
            if shot==6:
                pilot=1-ease(t,1.33,2.78)
                pressure=.15+.85*ease(t,2.62,5.77)
                opening=1-.73*ease(t,3.25,6.92)
            elif shot==7:
                pilot=0
                pressure=.77+.23*ease(t,.6,3.62)
                opening=.27*(1-ease(t,3.26,5.46))
            elif shot==8:
                pilot=ease(t,1.04,2.7)
                pressure=1-.85*ease(t,2.13,4.55)
                opening=ease(t,3.80,5.95)
            section_pose(parts,t,pilot,pressure,opening,shot)
            views={
                4: ((-.12,0,5.72),(.078,-1,.092),5.40),
                5: ((-.12,0,6.11),(.055,-1,.035),4.73),
                6: ((.12,0,6.14),(.035,-1,.055),5.18),
                7: ((-.16,0,5.81),(.04,-1,.07),4.63),
                8: ((-.01,0,5.91),(.06,-1,.052),5.53),
            }
            target, direction, scale=views[shot]
            camera(cam,target,direction,scale-.11*ease(t,0,7))

        def measure(graph):
            return {"pilot_z":parts[3].evaluated_get(graph).location.z}

    return scene,pose,measure


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    scene,pose,measure=build(args.shot)
    if "check_mechanics" in globals():
        if check_mechanics(scene,pose,count,measure,model=lambda _graph:None,substeps=2):
            return
    scene.render.resolution_percentage=38 if args.preview else 100
    scene.eevee.taa_render_samples=4 if args.preview else 8
    destination=args.directory/f"shot-{args.shot}"
    destination.mkdir(exist_ok=True)
    for frame in range(0,count,5 if args.preview else 1):
        image=destination/f"{frame:05}.jpg"
        if not image.is_file():
            scene.frame_set(frame)
            pose(frame/30)
            scene.render.filepath=str(image)
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
