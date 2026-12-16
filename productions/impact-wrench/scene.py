"""Cinematic photography of the workshop, impact sequence and clamp test."""

import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "blender"), str(HERE)]
from cinematic import area, render_settings, studio_world
from product_visuals import loft, observe
from geometry import (AXIS_Z, arrows, box, joint, line, mechanism, nut, palette, plate,
                      parent_at, ratchet, thread_radius, tube, workshop)
from motion import (CUTS, OPEN_HIT_PERIOD, PITCH, click_frame, closing, ease,
                    lever_frame, opening_clock, ramp, reverse, reverse_offset, rolling, slow, strike)


def stage(scene, focus, close, *, reflection_study=False):
    x,y,z = focus
    studio_world(scene, (.06,.085,.11), .45)
    spread = .57 if close else 1.
    area(scene, "Warm rectangular key", (x-4,y-6,z+8), focus, 1800*spread, (5.8,3.3), (1,.83,.64))
    rim = 1350 if reflection_study else 2400
    area(scene, "Cool rim above the tool", (x+3,y+4,z+6), focus, rim*spread, (5.2,2.8), (.52,.78,1))
    area(scene, "Soft frontal reflection", (x+5,y-5,z+1.6), focus, 980*spread, (4.0,3.0), (.74,.87,1))
    if close and not reflection_study:
        area(scene, "Long blade of light", (x-3,y-2.5,z+3.6), focus, 290, (3.0,1.4), (.90,.95,1))


def contact_light(scene):
    seat = (4.79, -.25, AXIS_Z)
    # Put a softbox in the reflected camera direction of the steel bearing face.
    area(scene, "Softbox reflected across the steel seat", (3.5, 4.8, AXIS_Z - 1.1),
         seat, 420, (4.4, 3.6), (.96, .94, .85))
    area(scene, "Fill on the nut and plate edge", (1.15, -2.9, 7.15),
         seat, 325, (3.0, 1.9), (.96, .94, .85))


def cam_light(scene):
    track = (-.65, -.68, AXIS_Z - .14)
    # Rake across the slot from below the camera to light its recessed wall.
    area(scene, "Strip reflected in the cam track", (1.4, -3.6, 3.85),
         track, 275, (1.35, 2.85), (.98, .92, .83))


def drill(m):
    root = parent_at("Explanatory hammer drill",(0,0,AXIS_Z))
    root.rotation_euler.z = pi/2
    root.location.x = 1.6
    loft("Hammer drill silhouette", [(-9,0,0,1,1,1),(-8.7,0,0,1.45,1.46,1.49),
         (-4.4,0,0,1.6,1.52,1.55),(-3.3,0,0,1.3,1.3,1.3)],
         m["red"],parent=root,source="Generic hammer drill, drive axis compared to impact wrench")
    box("Drill grip",(-6.9,0,-2.18),(2.4,1.72,2.75),m["rubber"],root,.44)
    box("Drill battery",(-7.06,0,-3.53),(3.5,2.55,.88),m["red"],root,.23)
    tube("Drill chuck",-3.6,-1.70,1.09,.24,m["rubber"],root)
    driver = parent_at("Axially oscillating bit",owner=root)
    tube("Bit",-1.82,2.04,.225,.02,m["edge"],driver)
    for i in range(2):
        coords = [(n*.039-.95,.223*cos(n*.242+i*pi),.223*sin(n*.242+i*pi)) for n in range(72)]
        line("Spiral flute boundary",coords,.047,m["steel"],driver)
    plate("Concrete block around drill hole",2.035,4.83,1.63,1.20,.26,m["concrete"],root)
    box("Concrete base",(1.60,3.43,1.90),(3.26,2.80,3.81),m["concrete"])
    mark = parent_at("Axial impact overlay", owner=root)
    arrows("Axial effect",[(.1,0,.97),(1.88,0,.97)],m["cyan"],mark,.043)
    return root, driver, mark


def operator_lever(m, root):
    handle = parent_at("Hand wrench on same nut",(4.02,0,0),root)
    grip = ratchet(handle,m)
    swing = parent_at("Mallet swing pivot",(3.57,-4.12,8.88),root)
    box("Mallet handle",(0,0,-2.45),(.41,.41,3.74),m["wood"],swing,.17)
    box("Steel mallet head",(0,0,-4.5),(.93,.87,1.02),m["steel"],swing,.13)
    pointer = parent_at("Applied force at same point",(3.57,-2.82,4.38),root)
    arrows("Steady push",[(0,1.49,.97),(0,.15,.10)],m["cyan"],pointer,.055)
    return handle, grip, swing, pointer


def build(index, count):
    cut = CUTS[index]
    span = count / 30.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render_settings(scene,"BLENDER_EEVEE",1920,1080,32)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.fps = 30
    m = palette(cam_closeup=cut == "cam")
    workshop(m, wide=cut not in ("clamp", "friction"))
    camera = bpy.data.objects.new("Cinema camera",bpy.data.cameras.new("Perspective lens"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.clip_start = .035

    def cap(anchor, direction, distance, lens, screen=(.5,.55)):
        observe(camera, anchor, direction, distance, lens, screen=screen)

    if cut == "drill":
        root,driver,mark = drill(m)
        stage(scene,(1.6,.1,AXIS_Z),False)
        def shot(t):
            driver.location.x = .083 * sin(t * tau * 6)
            driver.rotation_euler.x = t * 14.
            mark.location.x = .18 * sin(t * tau * 2)
            cap((1.3,-2.50,3.60),(-.92,-.33,.30),22.0,47)
        return scene, shot, None

    if cut in ("lever","clamp","friction","click"):
        section = cut in ("clamp","friction")
        root, _, _, _ = joint(m,cut=section)
        moving_nut = parent_at("Nut advances on bolt",owner=root)
        nut(moving_nut,m,cut=section)
        stage(scene,(4.7,0,AXIS_Z),cut != "lever")
        if section or cut == "click":
            contact_light(scene)
        if cut == "lever":
            handle, grip, swing, pointer = operator_lever(m,root)
            hit = lever_frame(count) / 30
            def shot(t):
                handle.rotation_euler.x = .57 + .17 * ease(t, hit-1/30, hit+.23)
                moving_nut.rotation_euler.x = handle.rotation_euler.x
                swing.rotation_euler.x = 1.43 - 1.01*ease(t,hit-.65,hit) - .12*ease(t,hit,hit+.15) + .44*ease(t,hit+.15,hit+.56)
                swing.hide_render = t < hit-1.27
                for piece in swing.children:
                    piece.hide_render = t < hit-1.27
                pointer.location.y = -2.5 - .32*ease(t,1.3,2.65)
                for part in pointer.children:
                    part.hide_render = t < 1.25 or t > hit-1.35
                cap((4.45,-2.18,AXIS_Z+3.12),(-.85,-.56,.37),21.-1.2*ease(t,0,span),48)
            return scene, shot, None
        if cut == "click":
            tool = parent_at("Torque wrench head",(4.02,0,0),root)
            grip = ratchet(tool,m)
            impact_tool = parent_at("Impact wrench pulled clear", (0,0,AXIS_Z))
            move_tool,_ = mechanism(impact_tool,m,"outer")
            hit = click_frame(count) / 30
            switch = span * .41
            def shot(t):
                approach = -.13*(1-ease(t,.30,2.35))
                socket_turn = .42 + approach * tau / PITCH
                move_tool(rolling(socket_turn, approach),-11*ease(t,switch-1.8,switch+.18))
                impact_tool.location.z = AXIS_Z + 5.5*ease(t,switch-1.05,switch+.28)
                tool.location.x = 4.00 - 1.83 * (1-ease(t,switch+.7,switch+2.15))
                tool.location.z = 8.5 * (1-ease(t,switch-.1,switch+1.1))
                turn = .18 * ease(t,switch+2.18,hit)
                tool.rotation_euler.x = .42+turn
                moving_nut.rotation_euler.x = socket_turn+turn
                moving_nut.location.x = approach
                grip.rotation_euler.x = .033 * (1-.74*ease(t,hit+.06,hit+.32)) if t >= hit else 0.
                reframing = ease(t,switch-.4,hit)
                cap((4.47,-1.06-1.12*reframing,AXIS_Z+1.17+1.45*reframing),
                    (-.88,-.76,.33),23.0-3.4*reframing,48)
            return scene, shot, None
        # Keep the contact surfaces seated. The arrows identify the loads;
        # the joint has no measured displacement or clamp-force curve.
        markers = []
        if cut == "friction":
            thread_marker = parent_at("Loaded thread contact", owner=root)
            seat_marker = parent_at("Nut bearing face", owner=root)
            flank_x = 4.463
            flank = (flank_x, -thread_radius(flank_x, pi), .026)
            line("Thread contact leader", [(3.78,-1.05,.64), flank],
                 .015,m["cyan"],thread_marker)
            seat = (4.79,-.685,.027)
            line("Bearing face leader", [(5.31,-1.55,.40), seat],
                 .015,m["orange"],seat_marker)
            markers = [(thread_marker, span*.24), (seat_marker, span*.51)]
        else:
            tension = parent_at("Tension directions", owner=root)
            compression = parent_at("Compression directions", owner=root)
            arrows("Bolt tension toward head",[(6.22,-.44,.97),(7.15,-.44,.97)],m["cyan"],tension,.035)
            arrows("Bolt tension toward nut",[(4.13,-.44,.97),(3.18,-.44,.97)],m["cyan"],tension,.035)
            arrows("Clamp compression front",[(4.80,-1.22,.044),(5.32,-1.22,.044)],m["orange"],compression,.028)
            arrows("Clamp compression rear",[(6.19,-1.22,.044),(5.59,-1.22,.044)],m["orange"],compression,.028)
            markers = [(tension, span*.35), (compression, span*.55)]

        def shot(t):
            for marker, start in markers:
                for child in marker.children:
                    child.hide_render = t < start
            if cut == "clamp":
                u = ease(t,span*.15,span*.64)
                cap((4.99,-.11,AXIS_Z+.10),(-.36,-.90,.60),9.35-.50*u,55)
            else:
                u = ease(t,.6,span*.76)
                cap((4.51,-.40,AXIS_Z+.18),(-.45,-.88,.55),7.5-.72*u,58)
        return scene, shot, None

    mode = {"cam":"cam","engaged":"cut","clear":"cut","strike":"cut","replay":"cut","energy":"cut"}.get(cut,"outer")
    root, _, _, _ = joint(m)
    moving_nut = parent_at("Driven threaded nut",owner=root)
    nut(moving_nut,m)
    tool = parent_at("Cordless impact wrench",(0,0,AXIS_Z))
    move_tool, witnesses = mechanism(tool,m,mode)
    stage(scene,(1.7 if mode=="outer" else .3,0,AXIS_Z),cut not in ("bench","reverse"),
          reflection_study=cut == "cam")
    if cut in ("opening", "reverse"):
        contact_light(scene)
    if cut == "cam":
        cam_light(scene)
    if cut == "replay":
        grip = parent_at("Tangential impact arrow",(1.15,0,AXIS_Z))
        a = [.19*pi + i*.12 for i in range(12)]
        arrows("Rotational impact",[(.1,-1.83*cos(u),1.83*sin(u)) for u in a],m["cyan"],grip,.041)

    def shot(t):
        u = ramp(t,0,span)
        if cut == "opening":
            state = closing(opening_clock(t))
            if t < 5.70:
                cap((4.13,-.14,AXIS_Z),(-.07,-1,.32),9.5-.55*u,61)
            elif t < 9.78:
                cap((4.15,-.23,AXIS_Z+.09),(-.12,-1,.39),8.2,59)
            else:
                cap((3.99,-.36,AXIS_Z+.16),(-.37,-1,.30),6.8,61)
        elif cut == "bench":
            state = closing(2.24)
            cap((-1.81,-.44,2.99),(-.36,-1,.36),23.3+1.6*ease(t,0,3.6),43)
        elif cut == "engaged":
            state = slow(-3.85*(1-u) + .105*u)
            cap((1.12,-.20,AXIS_Z),(-.25,-1,.34),10.45-1.24*u,50)
        elif cut == "cam":
            state = slow(.105+.17*u)
            cap((-.74,-.30,AXIS_Z+.02),(-.24,-1,.39),5.22-.19*u,54)
        elif cut == "clear":
            state = slow(.275+.455*u)
            cap((.31,-.13,AXIS_Z+.15),(-.22,-1,.49),8.3-.43*u,53)
        elif cut == "strike":
            state = slow(.73+.27*u)
            cap((1.48,0,AXIS_Z+.15),(-.22,-1,.45),8.05+.43*u,52)
        elif cut == "replay":
            local = t - .32
            state = strike(1+max(0,min(local/OPEN_HIT_PERIOD,16)))
            cap((1.35,-.21,AXIS_Z),(-.23,-1,.59),9.3,49,(.50,.53))
        elif cut == "energy":
            phase = .51+.47*ease(t,.35,span*.78)
            state = strike(phase)
            cap((.76,-.14,AXIS_Z+.12),(-.95,-.95,.59),8.8,56)
        else:
            local = max(0,t-reverse_offset(count))
            state = reverse(local)
            pullback = ease(t,0.,4.6)
            inspect = ease(local,4.4,span-reverse_offset(count))
            cap((3.40+.60*pullback-.48*inspect,-.26,AXIS_Z+.16*inspect),
                (-.43+.30*pullback-.26*inspect,-1,.42+.12*inspect),12.8-4.65*pullback-1.1*inspect,53)
        move_tool(state)
        moving_nut.location.x = state.feed
        moving_nut.rotation_euler.x = state.output
        return state
    return scene, shot, witnesses


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--shot",type=int,required=True)
    p.add_argument("--preview",action="store_true")
    p.add_argument("--sample-frame",type=int)
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, witnesses = build(args.shot,count)
    pose(0)
    if "check_mechanics" in globals():
        def inspect(graph):
            if witnesses is None:
                return {"time": scene.frame_current_final / 30}
            drive, hammer, anvil, balls = (witnesses)
            def rotation(obj):
                return obj.evaluated_get(graph).rotation_euler.x
            hammer_x = hammer.evaluated_get(graph).location.x
            return dict(drive=rotation(drive),hammer=rotation(hammer),output=rotation(anvil),
                        retreat=-hammer_x, spring_length=1.40+hammer_x,
                        cam_ball_x=balls[0].evaluated_get(graph).location.x if balls else 0.)
        if check_mechanics(scene, pose, count, inspect, model=lambda _: None):
            return
    scene.render.resolution_percentage = 50 if args.preview else 100
    if args.preview:
        scene.eevee.taa_render_samples = 6
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    sequence = [args.sample_frame] if args.sample_frame is not None else range(0,count,3 if args.preview else 1)
    for frame in sequence:
        output = folder/f"{frame:05d}.jpg"
        if output.exists():
            continue
        scene.frame_set(frame)
        pose(frame/30)
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
