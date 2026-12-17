"""Original product photography and qualitative water-path animation."""

import argparse
import json
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "blender"), str(HERE)]
from cinematic import area, camera, render_settings, studio_world
from model import bean_set, body, box, channel, lathe, materials, mesh, plumbing, tube
from motion import (CARAFE_SURFACE, CIRCUIT, FILTER_EXIT, IN, SHOTS, SPOUT,
                    VALVE, VALVE_STATION, cycle, drip_state, ease, phase_for)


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
    "pour": ((3.9,-6.4,5.45),(.05,.14,2.40),6.85,(3.40,-6.25,5.55),(.03,.24,2.42)),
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
    filter_cut = name in ("first-spray","filter","afterdrip")
    body(m,section,filter_cut)
    if name == "pour":
        bpy.data.objects["Coffee already collected"].hide_render = True
        roof = bpy.data.objects["Rounded top brow"]
        roof.scale.y = .57
        roof.location.y = -.55
        box("Open reservoir rim", (0,.66,2.92), (1.45,.82,.08), m["gun"], .04)
        box("Recessed fill well", (0,.66,2.95), (1.28,.65,.035), m["cold"], .03)
    if name in ("pour","answer"):
        bean_set(m)
    if section:
        if name in ("feed","boil","fork","valve"):
            # The plumbing close-up retains the case datum behind the working parts.
            for label in ("Glass carafe", "Coffee already collected", "Carafe collar",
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
    do_drops = name in ("first-spray","rise","repeat","filter","afterdrip","answer")
    sprays = [oval(f"Water in flight {i}",m["drop"]) for i in range(9)] if do_drops else []
    drips = [oval(f"Coffee drop {i}",m["coffee"]) for i in range(3)] if do_drops else []
    if do_drops:
        mist = [oval(f"Condensed mist {i}", m["vapour"]) for i in range(4)]
        ripples = [lathe(f"Coffee surface ring {i}",(0,0),
                         [(0.,.69),(.002,.78),(.004,.93)],m["coffee"],sides=44) for i in range(3)]
    if name == "pour":
        cup = lathe("Water jug", (0,0), [(0,.30),(.13,.36),(.59,.37),(.72,.35)],m["glass"])
        handle = tube("Water jug handle",[(.34,0,.64),(.54,0,.56),(.55,0,.22),(.34,0,.16)],.037,m["glass"])
        handle.parent = cup
        jug_water = lathe("Water inside the jug", (0,0),[(.07,.28),(.34,.338),(.35,.335),(.35,0)],m["cold"])
        jug_water.parent = cup
        feed_stream = [oval(f"Pour stream {i}",m["drop"]) for i in range(11)]

    def pose(frame):
        seconds = frame/30
        dur = count/30
        phase = phase_for(name,seconds,dur)
        state = cycle(phase)
        if name == "pour":
            shifted = ease(seconds/.8)
            cup.location = (-.37 - .18*shifted,.68,3.60 + .49*(1-shifted))
            cup.rotation_euler.y = 1.07*ease((seconds-.33)/.85)*(1-ease((seconds-dur+.7)/.7))
            for i,obj in enumerate(feed_stream):
                f = (i/len(feed_stream) + seconds*2.7)%1
                obj.hide_render = not .85 < seconds < dur-.65
                obj.location = (-.20+.035*sin(f*4),.67,3.68-.72*f)
                obj.scale = (.030,.030,.079)
        if section:
            hot(state["rear"], state["front"])
            vapour(state["vapour_rear"],state["rear"] if phase >= .29 else .08)
            if .22 < phase < .32:
                # Mark nucleation at the hot wall before the hand-off to the long gas pocket.
                q = ease((phase-.22)/.09)
                start = Vector(CIRCUIT.at(.21))
                gas_end.location = start + Vector((0,0,-.045*(1-q)))
                gas_end.scale = (.031+.042*q,.025+.042*q,.027+.053*q)
                gas_end.hide_render = False
            elif .32 <= phase < .85 and state["rear"] < CIRCUIT.length:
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
            if name == "fork":
                feed(0, IN.length)
                retreat = .15 * ease((phase-.29)/.12)
                return_water(IN.length-retreat, IN.length)
            elif state["valve_closed"]:
                feed(0,VALVE_STATION-.04)
                return_water(VALVE_STATION + .026,IN.length)
            else:
                feed(0, state["feed"])
                return_water(0,0)
            if valve:
                valve.location.z = VALVE[2] - (.0 if state["valve_closed"] else .107)
        for i,obj in enumerate(sprays):
            f = (seconds*3.2 + i/len(sprays))%1
            obj.hide_render = not state["spray"]
            x, y, z = SPOUT
            obj.location = (x + (i%3-1)*(.035+.057*f), y + (i//3-1)*.055*f, z-.38*f*f)
            obj.scale = (.018+.004*(i%3),.018,.030+.054*f)
        for i,obj in enumerate(mist if do_drops else []):
            drift = (seconds * 1.2 + i * .21) % 1
            obj.hide_render = not state["vent"]
            obj.location = (SPOUT[0] + .13*drift, SPOUT[1] + .04*i, SPOUT[2] - .11 + .18*drift)
            obj.scale = (.032 + .046*drift, .025 + .024*drift, .037 + .043*drift)
        for i,obj in enumerate(drips):
            u, visible, contact = drip_state(name, seconds, i)
            z = FILTER_EXIT[2] + (CARAFE_SURFACE[2] - FILTER_EXIT[2]) * min(1.,u*2.6)**2
            obj.hide_render = not visible
            obj.location = (FILTER_EXIT[0],FILTER_EXIT[1],z)
            obj.scale = (.027,.027,.054+.020*u)
            ripples[i].hide_render = not contact
            ripples[i].location = (CARAFE_SURFACE[0],CARAFE_SURFACE[1],CARAFE_SURFACE[2]+.017)
            ripples[i].scale = (.045+(u-.385)*1.10,.045+(u-.385)*1.10,1)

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
