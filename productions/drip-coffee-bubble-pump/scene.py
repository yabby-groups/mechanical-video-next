"""Original product photography and qualitative water-path animation."""

import argparse
import json
from math import cos, sin, tan, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "blender"), str(HERE)]
from cinematic import area, camera, render_settings, studio_world
from model import bean_set, body, box, lathe, materials, mesh, plumbing, tube
from motion import (CIRCUIT, FILTER_EXIT, IN, SHOTS, SPOUT, VALVE_STATION,
                    coffee_level, cycle, drip_state, ease, phase_for, pour_rate, spray_drop)


def oval(name, material):
    vertices = [(sin(a)*cos(b), sin(a)*sin(b), cos(a))
                for a in [i*3.14159265/8 for i in range(9)]
                for b in [j*tau/16 for j in range(16)]]
    faces = [(i*16+j, i*16+(j+1)%16, (i+1)*16+(j+1)%16,(i+1)*16+j)
             for i in range(8) for j in range(16)]
    return mesh(name, vertices, faces, material, smooth=True)


def plug(name, mat, path, radius, stations=42):
    sides = 12
    faces = [(j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i)
             for j in range(stations-1) for i in range(sides)]
    faces.extend([tuple(range(sides-1,-1,-1)),
                  tuple((stations-1)*sides+i for i in range(sides))])
    angles = [(cos(i*tau/sides), sin(i*tau/sides)) for i in range(sides)]
    obj = mesh(name, [(0,0,0)]*(stations*sides), faces, mat, smooth=True)

    def set_pose(a, b, minimum=.016):
        a, b = max(0, a), min(path.length, b)
        obj.hide_render = b - a < minimum
        if obj.hide_render:
            return
        coords = []
        for j in range(stations):
            station = a + (b-a)*j/(stations-1)
            center = Vector(path.at(station))
            axis = (Vector(path.at(station+.023))-Vector(path.at(station-.023))).normalized()
            u = axis.cross(Vector((0,1,0)))
            if u.length < .01:
                u = axis.cross(Vector((1,0,0)))
            u.normalize()
            v = axis.cross(u)
            taper = .40 if j in (0,stations-1) else .78 if j in (1,stations-2) else 1.
            for c, s in angles:
                coords.extend(center + radius*taper*(c*u+s*v))
        obj.data.vertices.foreach_set('co', coords)
        obj.data.update()

    return set_pose


CAMERAS = {
    "pour": ((3.9,-6.4,5.45),(.05,.14,2.14),8.05,(3.40,-6.25,5.55),(.03,.24,2.15)),
    "first-spray": ((2.45,-6.4,2.80),(0,-.47,2.41),2.58,(2.14,-6.5,2.83),(0,-.47,2.39)),
    "rise": ((7.1,-5.8,3.45),(.17,.14,1.62),6.34,(7.1,-5.8,3.45),(.17,.14,1.64)),
    "feed": ((1.15,-6.4,2.37),(.04,.45,1.13),3.28,(1.08,-6.4,2.35),(.04,.40,1.00)),
    "boil": ((2.0,-5.6,4.8),(-.05,-.17,.49),2.02,(2.28,-5.4,4.65),(.11,-.18,.54)),
    "fork": ((4.2,-6,7),(.04,.03,.49),3.10,(3.75,-5.8,7.3),(.04,.19,.65)),
    "valve": ((2.65,-5.7,2.21),(.11,.58,.91),1.24,(2.59,-5.7,2.20),(.12,.57,.91)),
    "repeat": ((7.1,-5.8,3.45),(.17,.14,1.62),6.34,(7.10,-5.8,3.45),(.17,.14,1.64)),
    "filter": ((2.53,-7.0,3.26),(0,-.49,2.10),2.52,(2.74,-6.90,3.16),(0,-.49,2.03)),
    "afterdrip": ((2.20,-7.8,3.0),(0,-.49,1.97),3.62,(2.2,-7.8,3.0),(0,-.49,1.96)),
    "answer": ((3.38,-7.5,4.1),(.04,-.10,1.62),5.55,(4.0,-7.1,4.3),(.02,-.08,1.67)),
}


def build(name, count, preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 6 if preview else 12)
    scene.render.resolution_percentage = 40 if preview else 100
    scene.render.fps = 30
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = None
    studio_world(scene, (.16,.22,.28), .39)
    p, target, scale, p2, t2 = CAMERAS[name]
    camera(scene, name, [(0,p,target),(max(1,count-1),p2,t2)], ortho=scale)
    for name_light, center, aim, power, size, color in [
        ("Kitchen window", (-3.8,-4.9,7.4),(0,0,1.0),830,(5.4,3.1),(1.0,.87,.70)),
        ("Warm edge", (1.0,3.2,5.8),(0,0,1.6),1100,(4.5,3.3),(1.0,.52,.30)),
        ("Cool softbox", (4.8,-.8,4.2),(0,0,1.0),790,(2.1,4.1),(.51,.76,1.0)),
        ("Front fill", (0,-4.5,2.2),(0,0,1.4),280,(4.5,2.2),(.77,.89,1.0)),
    ]:
        lamp = area(scene,name_light,center,aim,power,size,color)
        lamp.data.use_shadow = name_light == "Kitchen window"

    m = materials()
    section = name in ("rise","feed","boil","fork","valve","repeat")
    filter_cut = name in ("first-spray","rise","repeat","filter","afterdrip")
    body(m,section,filter_cut)
    if name == "pour":
        bpy.data.objects["Collected coffee"].hide_render = True
        roof = bpy.data.objects["Rounded top brow"]
        roof.scale.y = .57
        roof.location.y = -.55
        for x in (-.70, .70):
            box("Reservoir side rim", (x,.66,2.901), (.105,.84,.198), m["gun"], .025)
        for y in (.286, 1.034):
            box("Reservoir end rim", (0,y,2.901), (1.40,.105,.198), m["gun"], .025)
        box("Recessed fill well", (0,.66,2.805), (1.39,.80,.04), m["black"], .018)
        reservoir_fill = box("Rising fill-well water", (0,.66,2.83), (1.295,.653,.016), m["cold"], .014)
    if name in ("pour","answer"):
        bean_set(m)
    if section:
        if name in ("feed","boil","fork","valve"):
            # The plumbing close-up retains the case datum behind the working parts.
            for label in ("Glass carafe", "Collected coffee", "Carafe collar",
                          "Carafe handle", "Warming plate far section", "Basket collar"):
                if obj := bpy.data.objects.get(label):
                    obj.hide_render = True
        facing = Vector(p) - Vector(target)
        valve = plumbing(m,facing,name=="valve")
        hot = plug("Finite blue liquid parcel",m["water"],CIRCUIT,.083)
        vapour = plug("Visible gas region behind liquid",m["vapour"],CIRCUIT,.075)
        feed = plug("Reservoir-side cold column",m["water"],IN,.084)
        return_water = plug("Heater side of inlet",m["water"],IN,.084)
        meniscus = oval("Wet advancing interface",m["drop"])
        meniscus.scale = (.082,.082,.035)
        gas_end = oval("Gas-liquid boundary",m["interface"])
        gas_end.scale = (.072,.072,.037)
        if valve:
            tracer = oval("Inlet downward flow highlight",m["drop"])
            tracer.scale = (.016,.016,.067)
    coffee = bpy.data.objects["Collected coffee"]
    do_drops = name in ("first-spray","rise","repeat","filter","afterdrip","answer")
    sprays = [oval(f"Water in flight {i}",m["drop"]) for i in range(9)] if do_drops else []
    drips = [oval(f"Coffee drop {i}",m["coffee"]) for i in range(3)] if do_drops else []
    if do_drops:
        mist = [oval(f"Condensed mist {i}", m["vapour"]) for i in range(4)]
        ripples = [lathe(f"Coffee surface ring {i}",(0,0),
                         [(0.,.69),(.002,.78),(.004,.93)],m["coffee"],sides=44) for i in range(3)]
    if name == "pour":
        cup = lathe("Water jug", (0,0), [(0,0),(0,.34),(.12,.35),(.61,.35),(.72,.35),
                                        (.72,.32),(.10,.32),(.03,.29),(.03,0)],m["glass"])
        for vertex in cup.data.vertices:
            x, y, z = vertex.co
            if z > .70:
                vertex.co.x += .10 * max(0., x / .35)**12
        handle = tube("Water jug handle",[(-.34,0,.64),(-.54,0,.56),(-.55,0,.22),(-.34,0,.16)],.037,m["glass"])
        handle.parent = cup
        sides = 48
        angles = [(cos(i*tau/sides), sin(i*tau/sides)) for i in range(sides)]
        wall = [(i,(i+1)%sides,sides+(i+1)%sides,sides+i) for i in range(sides)]
        jug_water = mesh("Water inside the jug", [(0,0,0)]*(2*sides),
                         wall + [tuple(range(sides,2*sides))], m["cold"], smooth=True)
        jug_water.parent = cup
        feed_stream = [oval(f"Pour stream {i}",m["drop"]) for i in range(13)]
        pour_rings = [lathe(f"Reservoir contact ring {i}",(0,0),
                            [(0.,.82),(.005,1.),(.009,.82)],m["drop"],sides=40)
                      for i in range(2)]

    def pose(frame):
        seconds = frame/30
        dur = count/30
        phase = phase_for(name,seconds,dur)
        state = cycle(phase)
        level = coffee_level(name, seconds, dur)
        coffee.location.z = .39
        coffee.scale.z = level - .39
        if name == "pour":
            shifted = ease(seconds/.78)
            retreat = ease((seconds-dur+.69)/.69)
            tilt = 1.00 * ease((seconds-.31)/.63) * (1-retreat)
            cup.location = (-.78 + .09*(1-shifted) - .18*retreat, .68, 3.57 + .36*(1-shifted) + .23*retreat)
            cup.rotation_euler.y = tilt
            contents = .44 - .41 * ease((seconds-.79)/(dur-1.71))
            slope = tan(tilt)
            bottom = [(.316*x,.316*y,.102) for x,y in angles]
            surface = [(x,y,max(.103,min(.70,contents + x*slope))) for x,y,_ in bottom]
            jug_water.data.vertices.foreach_set("co", [v for point in bottom + surface for v in point])
            jug_water.data.update()

            flow = pour_rate(seconds, dur)
            lip = cup.location + cup.rotation_euler.to_matrix() @ Vector((.445,0,.716))
            fill = ease((seconds-1.03)/(dur-2.0))
            reservoir_fill.hide_render = fill < .02
            reservoir_fill.location.z = 2.830 + .126*fill
            landing = Vector((lip.x+.075,.68,reservoir_fill.location.z+.010))
            for i,obj in enumerate(feed_stream):
                f = i/(len(feed_stream)-1)
                depth = lip.z - landing.z
                obj.hide_render = flow <= .003 or f > ease((seconds-.95)/.21)
                obj.location = (lip.x+(landing.x-lip.x)*f, lip.y, lip.z-depth*f*f)
                thickness = (.026-.010*f) * (min(1., flow*4) + .10*sin(seconds*31+i*.9))
                obj.scale = (max(.004,thickness),max(.004,thickness),.014+depth*.093*f)
            for i, obj in enumerate(pour_rings):
                radius = (seconds*2.6 + i*.5) % 1
                obj.hide_render = flow <= .12 or seconds < 1.12 or radius > .77
                obj.location = landing
                obj.scale = (.02+.26*radius,.02+.26*radius,1)
        if section:
            hot(state["rear"], state["front"])
            vapour(state["vapour_rear"], state["rear"] if phase >= .245 else .08)
            if .22 < phase < .32:
                # Mark nucleation at the hot wall before the hand-off to the long gas pocket.
                q = ease((phase-.22)/.09)
                start = Vector(CIRCUIT.at(.21))
                gas_end.location = start + Vector((0,0,-.045*(1-q)))
                gas_end.scale = (.031+.042*q,.025+.042*q,.027+.053*q)
                gas_end.hide_render = False
            elif .32 <= phase and state["rear"] < CIRCUIT.length and state["rear"] > state["vapour_rear"]:
                gas_end.location = CIRCUIT.at(state["rear"])
                gas_end.scale = (.075,.075,.025)
                heading = Vector(CIRCUIT.at(state["rear"]+.03)) - Vector(CIRCUIT.at(state["rear"]-.03))
                gas_end.rotation_euler = heading.to_track_quat('Z','Y').to_euler()
                gas_end.hide_render = False
            else:
                gas_end.hide_render = True
            end = state["front"]
            meniscus.hide_render = not .06 < end < CIRCUIT.length
            meniscus.location = CIRCUIT.at(end)
            heading = Vector(CIRCUIT.at(end+.03)) - Vector(CIRCUIT.at(end-.03))
            if heading.length:
                meniscus.rotation_euler = heading.to_track_quat('Z','Y').to_euler()
            if name == "feed":
                end_of_fill = IN.length * (.44 + .56 * ease((phase-.04)/.18))
                feed(0, end_of_fill)
                return_water(0,0)
            elif state["valve_closed"]:
                feed(0, VALVE_STATION-.041)
                return_water(VALVE_STATION+.041, IN.length)
            else:
                feed(0, state["feed"])
                return_water(0,0)
            if valve:
                valve.hide_render = not state["valve_closed"]
                pass_fraction = (seconds*.74) % 1
                marker = Vector(IN.at(VALVE_STATION-.32+.62*pass_fraction))
                marker += facing.normalized() * .081
                tracer.location = marker
                tracer.hide_render = state["valve_closed"] or not .06 < pass_fraction < .94
        for i,obj in enumerate(sprays):
            f, visible = spray_drop(name, seconds, dur, i)
            f = min(1., f)
            x, y, z = SPOUT
            obj.hide_render = not visible
            obj.location = (x + (i%3-1)*.18*f, y + (i//3-1)*.105*f, z-.386*f*f)
            obj.scale = (.016+.003*(i%3),.017,.022+.026*f)
        for i,obj in enumerate(mist if do_drops else []):
            drift = (seconds * 3 + i * .22) % 1
            obj.hide_render = name == "answer" or not cycle(phase_for(name, seconds-drift*.27, dur))["vent"]
            obj.location = (SPOUT[0] + .10*drift, SPOUT[1] + .022*i*drift, SPOUT[2] - .025 + .13*drift)
            obj.scale = (.019 + .043*drift, .020 + .021*drift, .028 + .039*drift)
        for i,obj in enumerate(drips):
            u, visible, contact = drip_state(name, seconds, dur, i)
            f = max(0., min(1.,u))
            z = FILTER_EXIT[2] + (level - FILTER_EXIT[2]) * f*f
            obj.hide_render = not visible
            obj.location = (FILTER_EXIT[0],FILTER_EXIT[1],z)
            obj.scale = (.027,.027,.042+.030*f)
            ripples[i].hide_render = not contact
            ripples[i].location = (FILTER_EXIT[0],FILTER_EXIT[1],level+.008)
            radius = .035 + .45 * ease((u-1)/.49)
            ripples[i].scale = (radius,radius,1)

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--sample-frame",type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    name = SHOTS[args.shot]
    scene, pose = build(name,count,args.preview)
    if "check_mechanics" in globals():
        from mechanics_review import measurement, verify_model
        if check_mechanics(scene,lambda seconds: pose(seconds*30),count,
                           measurement,model=verify_model):
            return
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True,exist_ok=True)
    numbers = [args.sample_frame] if args.sample_frame is not None else range(0,count,3 if args.preview else 1)
    for frame in numbers:
        dest = directory / f"{frame:05}.jpg"
        if dest.exists():
            continue
        scene.frame_set(frame)
        pose(frame)
        scene.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
