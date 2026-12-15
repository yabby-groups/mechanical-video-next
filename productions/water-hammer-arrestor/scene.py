"""Original water-hammer and piston arrester teaching scenes.

The water and pressure colours are graphical witnesses, not a fluid simulation.
The pipe and arrester are sectional teaching models, not a dimensional drawing.
"""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from cinematic import area, render_settings, studio_world, surface

geo = runpy.run_path(str(ROOT / "productions/quarter-turn-faucet/scene.py"))
block, group, cylinder, ring, pipe = (geo[n] for n in ("block", "group", "cylinder", "ring", "pipe"))


def smooth(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def tube(name, radius, inner, length, mat, location, axis="Z", cut=False):
    obj = ring(name, ((inner, -length/2), (radius, -length/2),
                      (radius, length/2), (inner, length/2)), mat,
               start=0 if cut else 0, end=math.pi if cut else math.tau, sides=64)
    obj.location = location
    if axis == "X":
        obj.rotation_euler.y = math.pi/2
    return obj


def disc(name, radius, depth, mat, location, axis="Z"):
    obj = cylinder(name, radius, depth, 0, mat, sides=48, edge=.01)
    obj.location = location
    if axis == "X":
        obj.rotation_euler.y = math.pi/2
    elif axis == "Y":
        obj.rotation_euler.x = math.pi/2
    return obj


def arrow(name, location, material, scale=1, reverse=False):
    root = group(name, location)
    block(name + " shaft", (0, 0, 0), (.38*scale, .035*scale, .04*scale), material, root, 0)
    for side in (-1, 1):
        arm = block(name + " tip", (.13*scale, 0, side*.05*scale),
                    (.15*scale, .035*scale, .04*scale), material, root, 0)
        arm.rotation_euler.y = side * math.pi/4
    if reverse:
        root.rotation_euler.y = math.pi
    return root


def build(index, count):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    render_settings(scene, "BLENDER_EEVEE", 1920, 1080, 6)
    scene.render.fps = 30
    studio_world(scene, (.25, .30, .33), .42)
    white = surface("Appliance enamel", (.73,.77,.76), .12,.31)
    dark = surface("Graphite", (.026,.042,.048), .20,.38)
    steel = surface("Stainless steel", (.38,.46,.47), .76,.28)
    copper = surface("Copper tube", (.53,.205,.085), .7,.30)
    brass = surface("Arrester brass", (.61,.39,.12), .72,.25)
    water = surface("Water teaching colour", (.025,.39,.48), .18,.28)
    cyan = surface("Flow markers", (.09,.88,.86), .10,.29)
    pressure = surface("Pressure pulse witness", (.98,.29,.045), .10,.31)
    air = surface("Air chamber teaching colour", (.22,.49,.79), .08,.35)
    rubber = surface("O ring rubber", (.025,.029,.034), .05,.53)
    polymer = surface("Piston polypropylene", (.75,.68,.51), 0,.39)
    floor = surface("Floor", (.15,.19,.20), .10,.63)
    wall = surface("Wall", (.30,.34,.34), .02,.78)
    area(scene, "Large warm window", (-4,-5,8), (0,0,1.2), 1700, (6,5), (1,.89,.75))
    area(scene, "Soft top", (4,1,8), (0,0,1), 2100, (5,4), (.78,.90,1))
    area(scene, "Front fill", (1,-7,3), (0,0,1), 700, (5,5))
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    scene.camera = camera
    camera.data.lens = 50
    flow_markers = []
    observation_lights = []
    comparison_arrows = []
    elbow = None
    pulse = None
    moving_piston = None
    air_column = None
    water_column = None
    valve = None
    wall_feed = None

    if index in (0, 4, 6):
        block("Floor", (0,0,-.1), (200,200,.2), floor)
        block("Wall", (0,1.48,2.5), (12,.20,5), wall)
        block("Washer cabinet", (0,0,1.35), (2.8,1.85,2.7), white, edge=.11)
        block("Control band", (0,-.94,2.36), (2.57,.1,.39), white, edge=.04)
        block("Display", (.55,-1.005,2.37), (.75,.04,.15), dark, edge=.02)
        for i in range(3):
            block("Display light", (.32+i*.15,-1.035,2.37), (.07,.015,.018), cyan, edge=0)
        disc("Program dial", .16,.09,steel,(-.55,-1.015,2.37),"Y")
        outer = tube("Door polished rim", .93,.74,.10, steel, (0,-1.0,1.18), "Z")
        outer.rotation_euler.x = math.pi/2
        disc("Door glass", .74,.07,dark,(0,-1.07,1.18),"Y")
        disc("Door reflection", .57,.01,water,(0,-1.115,1.18),"Y")
        wall_feed = pipe("Wall feed copper", [(-2.8,1.28,2.35),(-1.7,1.28,2.35),(-1.7,1.28,1.95)], .075,copper)
        pipe("Flexible inlet hose", [(-1.7,1.22,1.95),(-1.35,.95,1.7),(-1.2,.65,1.55)], .052,dark,bezier=True)
        disc("Wall stop valve", .15,.16,brass,(-1.7,1.28,1.95),"Y")
        if index in (4, 6):
            disc("Installed tee", .19,.25,brass,(-1.70,1.18,1.95))
            disc("Installed arrester", .14,.62,steel,(-1.70,1.18,2.36))
        eye, target, zoom = (-5,-8,4.8), (-.45,0,1.5), 7.1
        if index == 4:
            eye, target, zoom = (-6,-4.3,3.7), (-1.58,1.03,2.08), 3.3
    elif index in (1, 2):
        # Camera-facing longitudinal half-section. Flow approaches the valve from the left.
        tube("Copper pipe section", .42,.36,7.2,copper,(0,0,1.6),"X",True)
        disc("Water body", .355,7.0,water,(0,.035,1.6),"X")
        for j in range(7):
            flow_markers.append(arrow("Flow marker %d" % j, (-2.9+j*.82,-.365,1.62),cyan,.72))
        block("Valve housing", (3.42,.0,1.6), (.65,.80,.88), brass, edge=.10)
        valve = block("Valve closing gate", (3.18,-.21,1.95), (.12,.35,.67), steel, edge=.02)
        pulse = block("Pressure front", (3.05,-.375,1.6), (.14,.035,.59), pressure, edge=.02)
        for x in (-1.9, .2):
            block("Fixed observation bracket", (x,.02,2.08), (.12,.12,.36), steel, edge=.02)
            observation_lights.append(disc("Observation light", .11,.035,dark,(x,-.10,2.29),"Y"))
        if index == 2:
            comparison_arrows.append(arrow("Earlier flow, toward valve", (1.2,-.1,.80), cyan, 3.5))
            comparison_arrows.append(arrow("Pressure change, away from valve", (-1.2,-.1,.80), pressure, 3.5, reverse=True))
        if index == 1:
            eye, target, zoom = (1,-10,5.1), (1.8,0,1.65), 4.6
        else:
            eye, target, zoom = (0,-12,4.4), (0,0,1.65), 8.7
    elif index == 3:
        block("Wall section", (-.1,.4,1.8), (9,.2,6), wall)
        elbow = pipe("Copper elbow", [(-2.2,0,3.2),(-2.2,0,1.54),(-2.16,0,1.35),
                                     (-1.97,0,1.3),(3.1,0,1.3)], .13, copper)
        for x in (-.9, 2.1):
            block("Wall anchor", (x,.23,1.30), (.23,.17,.65), steel, edge=.03)
            tube("Copper support", .21,.16,.10,steel,(x,0,1.3),"X")
        pulse = disc("Elbow pressure front", .18,.045,pressure,(3.1,-.14,1.3),"Y")
        eye, target, zoom = (1,-12,4), (.0,0,2.23), 7.5
    else:
        block("Background floor", (0,0,-.65), (200,200,.24), floor)
        # Section opens towards the camera, through the central axis.
        tube("Vertical arrester housing", .60,.52,3.45,steel,(0,0,2.23),cut=True)
        tube("Lower brass connection", .46,.36,.57,brass,(0,0,.24),cut=True)
        tube("Downward threaded outlet", .45,.34,.38,brass,(0,0,-.10),cut=True)
        disc("Water in outlet", .33,.37,water,(0,.02,-.10))
        tube("Side inlet", .35,.28,1.28,brass,(-.88,0,.22),"X",True)
        disc("Side inlet water", .275,1.20,water,(-.87,.02,.22),"X")
        tube("Side inlet female connection", .43,.34,.32,brass,(-1.49,0,.22),"X",True)
        disc("Sealed cap", .60,.15,steel,(0,0,3.98))
        water_column = disc("Water beneath piston", .50,1,water,(0,.02,.70))
        air_column = disc("Sealed air above piston", .50,1,air,(0,.02,3.05))
        moving_piston = group("Floating piston", (0,0,2.0))
        disc_piston = disc("Piston body", .51,.24,polymer,(0,0,0))
        disc_piston.parent = moving_piston
        for offset in (-.075,.075):
            torus = tube("Piston O ring", .525,.48,.055,rubber,(0,0,offset))
            torus.parent = moving_piston
        flow_markers.append(arrow("Incoming water", (-.96,-.34,.24),cyan,.65))
        eye, target, zoom = (2.8,-11,4.65), (-1.2,0,1.55), 9.8

    camera.location = eye
    camera.rotation_euler = (Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale = zoom
    duration = max(count/30, 1/30)

    def pose(t):
        u = max(0.0, min(1.0, t/duration))
        onset, transit = (.055, .44) if index == 2 else (.32, .48)
        closure = smooth((u-(onset-.10))/.18)
        if index == 0:
            elapsed = max(0.0, u-.09)
            wall_feed.location.x = .018*math.sin(elapsed*140)*math.exp(-elapsed*12)
        if index in (1,2):
            valve.location.z = 2.05 - .44*closure
            travel = max(0, min(1, (u-onset)/transit))
            pulse.location.x = 3.02 - 5.8*travel
            pulse.hide_render = u < onset or u > onset + transit + .03
            for j, marker in enumerate(flow_markers):
                start = -2.9 + j*.82
                arrival = onset + transit*(3.02-start)/(5.8 + transit*1.28)
                marker.location.x = start + min(u, arrival)*1.28
                for part in marker.children:
                    part.hide_render = u >= arrival + .025
            for light in observation_lights:
                light.data.materials[0] = pressure if u >= onset and pulse.location.x <= light.location.x else dark
            for arrow_index, direction in enumerate(comparison_arrows):
                for part in direction.children:
                    part.hide_render = u < (.45, .64)[arrow_index]
        if index == 3:
            travel = max(0, min(1, (u-.17)/.62))
            distance = 6.75*travel
            pulse.location.x = max(-2.2, 3.1-distance)
            pulse.location.z = 1.3 + max(0, distance-5.3)
            pulse.hide_render = u < .17 or u > .79
            since_elbow = max(0, u-(.17 + .62*5.3/6.75))
            elbow.location.z = .038*math.sin(since_elbow*175)*math.exp(-since_elbow*23)
        if index == 5:
            compression = smooth((u-.26)/.26) * (1-smooth((u-.79)/.17))
            piston_z = 1.72 + .55*compression
            moving_piston.location.z = piston_z
            bottom, top = .46, 3.88
            water_height = piston_z-.14-bottom
            gas_bottom = piston_z+.14
            gas_height = top-gas_bottom
            water_column.scale.z = water_height
            water_column.location.z = bottom + water_height/2
            air_column.scale.z = gas_height
            air_column.location.z = gas_bottom + gas_height/2
            scene["piston_z"] = piston_z
            scene["air_height"] = gas_height
        scene["closure_fraction"] = closure
        scene["pressure_front_x"] = pulse.location.x if pulse else 0.0
        scene["pipe_shudder"] = wall_feed.location.x if wall_feed else 0.0
        scene["progress"] = u
        bpy.context.view_layer.update()

    def measure(graph):
        return {name: scene.get(name, 0.0) for name in
                ("progress", "closure_fraction", "pressure_front_x", "piston_z", "air_height", "pipe_shudder")}
    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot, count)
    pose(0)
    if "check_mechanics" in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 45 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 6
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    for frame in range(0, count, 5 if args.preview else 1):
        path = folder / f"{frame:05d}.jpg"
        if path.exists():
            continue
        pose(frame/30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
