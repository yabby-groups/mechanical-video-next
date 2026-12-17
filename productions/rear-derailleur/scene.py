"""Episode source for the native Blender renderer."""

import argparse
import json
from math import cos, exp, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "blender"), str(HERE)]
from cinematic import area, render_settings, studio_world
from geometry import Chain, bicycle, derailleur, mesh, palette, pivot, tube
from motion import (CUTS, KNUCKLE_OFFSET, LINK_CENTER, LINK_SPACING, Path as ChainPath,
                    bump_frame, command, mix, radius, section)


def camera(scene):
    data = bpy.data.cameras.new("Rear transmission camera")
    obj = bpy.data.objects.new("Rear transmission camera", data)
    scene.collection.objects.link(obj)
    scene.camera = obj
    return obj


def focus(cam, pos, target, lens=46, scale=None):
    cam.location = pos
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens = lens
    cam.data.type = "ORTHO" if scale else "PERSP"
    if scale:
        cam.data.ortho_scale = scale


def settings(scene, m):
    render_settings(scene, "BLENDER_EEVEE", 1920, 1080, 32)
    scene.render.fps = 30
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.49
    studio_world(scene, (.12,.19,.26), .32)
    area(scene, "Warm silk above work stand", (-3.8,-4.8,6.0), (0,-.65,-.6), 1620,(5.6,4.1),(1,.84,.66))
    area(scene, "Cool edge on gunmetal", (2.6,3.2,4.1), (0,-.68,-.9), 1710,(5.2,2.9),(.49,.78,1))
    area(scene, "Side fill over drivetrain", (3.6,-5.6,.35), (0,-.68,-.9), 950,(4.8,2.4),(.84,.93,1))
    area(scene, "Strip reflection on teeth", (-3.1,-2.55,-.44), (0,-.62,-.19), 270,(3.2,.82),(.68,.89,1))
    mesh("Matte slate studio floor", [(-200,-200,-3.58),(200,-200,-3.58),
                                     (200,200,-3.58),(-200,200,-3.58)], [(0,1,2,3)],m["floor"])


def camera_pose(cam, cut, u):
    if cut == "opening":
        travel = section(u,.16,.93)
        focus(cam, (-3.52+.34*travel,-6.65-.32*travel,2.0-.14*travel),
              (.14+.10*travel,-.82,-.64-.09*travel),55)
    elif cut == "question":
        travel = section(u,.1,.93)
        focus(cam, (-2.83+1.5*travel,-9.95,2.2-.58*travel),
              (1.24+.60*travel,-.58,-.29),50)
    elif cut == "guide":
        travel = section(u,.63,.95)
        focus(cam, (-4.70,-3.29,.20-.08*travel),(-.06,-.80,-.69-.07*travel),57+4*travel)
    elif cut in ("pay-out", "take-up"):
        focus(cam, (.54,-8,-.59),(.54,-.08,-.59), scale=5.65)
    elif cut == "spring":
        focus(cam, (-.65,-4.6,-.50),(-.20,-.85,-1.33),62)
    elif cut in ("range-small","range-large"):
        focus(cam, (1.94,-12,.08),(1.94,-.08,-.30), scale=7.14)
    elif cut == "capacity":
        travel = section(u,.16,.95)
        focus(cam, (-3.78+.40*travel,-6.4,1.61-.36*travel),(.03,-.76,-.44),61)
    elif cut in ("rough-off","rough-on"):
        focus(cam, (1.48,-10.5,.2),(1.48,-.08,-.38), scale=6.47)
    elif cut == "clutch":
        travel = section(u,.1,.9)
        focus(cam, (.12-.31*travel,-3.26,-.47+.1*travel),(-.18,-1.02,-.98),81)
    else:
        travel = section(u,.35,.95)
        focus(cam, (-3.54+1.35*travel,-7.52-1.92*travel,1.85-.25*travel),
              (.24+1.02*travel,-.62,-.49+.08*travel),53)


def build(index, count):
    cut = CUTS[index]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    m = palette()
    settings(scene, m)
    cam = camera(scene)
    wheel, cassette, chainring, frame = bicycle(m)
    knuckle,cage,guide,lower,left,right = derailleur(m, frame, clutch_enabled=cut != "rough-off")
    chain = Chain(m)
    axle_reference = pivot("Evaluated rear axle")
    path_datum = tube("Evaluated chain pitch line", [(0,0,0)]*241, .001, m["silver"])
    path_datum.hide_render = True
    bike_root = pivot("Rigid bicycle response to the ramp")
    for part in (wheel,cassette,chainring,frame,knuckle,guide,left,right,axle_reference,
                 path_datum,chain.marker,*(visual for visual,_ in chain.parts)):
        part.parent = bike_root
    if cut == "spring":
        window = min(count-1, max(36, round(count*.49)))
        start = max(0,window-24)
        end = window+9

    def pose(t):
        fr = t*30
        drive_cut = cut
        drive_frame = fr
        if cut == "spring":
            drive_cut = "take-up"
            u = section(fr,start,end)
            drive_frame = count*mix(.1,.34,u)
        cmd = command(drive_cut,drive_frame,count)
        state = ChainPath(cmd)
        _, upper, _, _, joint = state.centers
        cage.rotation_euler.y = -state.angle
        knuckle.location = joint
        guide.location = upper
        guide.rotation_euler.y = cmd.feed/radius(11)
        lower.rotation_euler.y = -cmd.feed/radius(11)+state.angle
        cassette.rotation_euler.y = -cmd.clock
        wheel.rotation_euler.y = -cmd.clock
        chainring.rotation_euler.y = -cmd.feed/radius(32)
        chain.pose(state, cmd.feed + .36)
        for node, point in zip(path_datum.data.splines[0].points,state.points,strict=True):
            node.co = (*point,1.)
        if cut in ("rough-off","rough-on"):
            pulse = (fr - bump_frame(count))/30.
            if pulse >= 0:
                bike_root.location.z = .105*sin(12*pulse)*exp(-4*pulse)
        for side, arm in zip((-1,1),(left,right),strict=True):
            shift = Vector((side * LINK_SPACING / 2, 0, 0))
            a = Vector(LINK_CENTER) + shift
            b = Vector(joint) + Vector(KNUCKLE_OFFSET) + shift
            arm.location = a
            arm.rotation_euler = (a-b).to_track_quat("Z","Y").to_euler()
        camera_pose(cam,cut,fr/max(1,count-1))
        return state, cmd

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--sample-frame",type=int,action="append")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot,count)
    pose(0)
    if "check_mechanics" in globals():
        if check_mechanics(scene,pose,count,lambda graph: {"time": scene.frame_current_final/30},
                           model=lambda graph: None):
            return
    if args.preview:
        scene.render.resolution_percentage = 50
        scene.eevee.taa_render_samples = 6
    folder = args.directory/f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    for frame in args.sample_frame or range(0,count,3 if args.preview else 1):
        output = folder/f"{frame:05d}.jpg"
        if output.is_file():
            continue
        scene.frame_set(frame)
        pose(frame/30)
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
