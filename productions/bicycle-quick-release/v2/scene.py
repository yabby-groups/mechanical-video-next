"""XT V2 cinematography, motion and projections for the existing Episode renderer."""

import argparse
import json
from math import sin, cos, tau
from pathlib import Path
import subprocess
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "blender")]

from cinematic import area, render_settings, studio_world, surface
import motion
import xt_m8000 as xt

# target x / z, shoulder, elevation and width. The cut always reveals the near half.
CAMERA = {
    "wheel": [(-1.7, .1, -.52, .25, 22.8), (-2.4, .6, -.45, .18, 20.3)],
    "first-reverse": [(-3.85, 1.53, -.10, .10, 10.8), (-4.34, 1.48, -.05, .06, 9.7)],
    "through-axle": [(-5.6, .02, -.28, .12, 7.8), (4.7, .06, .24, .12, 7.8)],
    "exploded": [(-1.5, -1.06, -.07, .13, 20.2), (-1.15, -1.04, -.025, .065, 21.2)],
    "sandwich": [(-.13, .28, -.035, .032, 16.8), (.25, .39, .065, .13, 15.9)],
    "eccentric": [(-6.30, -.18, -.03, .06, 5.0), (-6.66, -.05, -.008, .02, 3.70)],
    "arc": [(-6.08, -1.06, 0., .03, 14.8)],
    "short-travel": [(-6.62, .15, -.025, .045, 5.2), (-6.4, -.14, .11, .18, 4.47)],
    "take-up": [(-1.43, .16, 0., .036, 23.0)],
    "stored-load": [(-.1, .85, 0., .065, 16.8), (-.08, .93, -.15, .14, 16.3)],
    "thread": [(5.88, .25, .57, .26, 5.10), (6.02, .15, .33, .17, 4.85)],
    "compare": [(0, .10, 0, 0, 46.6)],
    "peak": [(-5.30, 1.22, -.034, .048, 10.55)],
    "stop": [(-5.30, 1.22, -.034, .048, 10.55), (-5.65, 1.26, -.023, .045, 9.74)],
    "bias": [(-6.32, .36, -.017, .065, 6.1), (-6.42, .27, -.11, .16, 5.0)],
    "return-over": [(-4.78, 1.48, -.051, .07, 10.2)],
    "uphill": [(-6.38, .36, -.015, .055, 5.75), (-6.28, .36, .08, .135, 5.50)],
    "release": [(-2.4, .6, -.45, .18, 20.3), (-1.25, .21, -.52, .25, 23.2)],
}
CAMERA_MOVES = {
    "wheel": (.12, 3.32), "first-reverse": (2.1, 5.26), "through-axle": (.9, 5.26),
    "exploded": (.2, 3.86), "sandwich": (1.7, 5.7), "eccentric": (1.2, 4.9),
    "short-travel": (1.7, 5.6), "stored-load": (2.52, 7.45), "thread": (.2, 3.12),
    "stop": (1.25, 4.9), "bias": (.46, 3.63), "uphill": (.29, 3.35), "release": (1.45, 2.88),
}


def camera_pose(scene, shot, p):
    start, end = CAMERA[shot][0], CAMERA[shot][-1]
    x, z, shoulder, tilt, width = [a+(b-a)*p for a, b in zip(start, end)]
    target = Vector((x, 0, z))
    camera = scene.camera
    camera.location = target + Vector((shoulder, -1., tilt))*48
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = width


def attach_stop(parts):
    pivot, housing, *_ = parts
    alloy = surface("Cutaway stop · housing", (.15, .27, .33), .65, .35)
    nickel = surface("Cutaway stop · pivot tab", (.49, .48, .41), .68, .31)
    # The corner of the moving tab touches the stationary face at CLOSED.
    # These internal shapes illustrate the limit of travel in this family of cam.
    tab_profile = [(-.055, .56), (.105, .56), (.105, .682), (-.055, .682)]
    tab = xt.skin("Cutaway moving stop tab",
                  [[(x, y, z) for x, z in tab_profile] for y in (-.66, .12)],
                  nickel, bevel=.009, smooth=False)
    tab.parent = pivot
    corner = Matrix.Rotation(xt.CLOSED, 3, "Y") @ Vector((.105, 0, .56))
    x_start = xt.CAM_SEAT-xt.CAM_RADIUS-xt.cam_offset(xt.CLOSED)+corner.x
    z_center = corner.z
    ledge = [(x_start, z_center-.035), (x_start+.11, z_center-.035),
             (x_start+.11, z_center+.16), (x_start, z_center+.16)]
    stop = xt.skin("Cutaway stationary stop face",
                   [[(x, y, z) for x, z in ledge] for y in (-.26, .61)],
                   alloy, bevel=.008, smooth=False)
    stop.parent = housing
    return stop, (x_start, -.27, z_center)


def bay(objects, parts, x):
    mount = xt.empty("Comparison bay")
    mount.location.x = x
    mount.scale = (.748,)*3
    clones = {}
    for obj in sorted(objects, key=lambda obj: obj.parent is not None):
        twin = obj.copy()
        bpy.context.collection.objects.link(twin)
        twin.parent = clones[obj.parent.name] if obj.parent else mount
        clones[obj.name] = twin
    return tuple(clones[obj.name] for obj in parts)


def make_shot(shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    section = shot not in motion.EXTERIOR
    # Keep a solid nut in the axle section so the cut plane does not spin with it.
    parts = xt.build(mounted=True, section=section, solid_nut=shot == "through-axle")
    spin = None
    if not section:
        spin = xt.empty("Rotating wheel, hub shell and rotor")
        for obj in list(scene.objects):
            if obj.name.startswith(("559 mm rim", "Pneumatic tire", "Tire tread",
                                    "J-bend stainless spoke", "Spoke nipple", "HB-M8000 anodized",
                                    "Center Lock rotor", "Stainless disc", "Rotor spider", "Hub DEORE", "Hub XT")):
                obj.parent = spin
    if section:
        cold_steel = surface("Steel skewer · cutaway identification", (.18, .42, .50), .58, .27)
        parts[3].data.materials[0] = cold_steel
        parts[4].data.materials[0] = cold_steel
    stop = attach_stop(parts)[1] if section else None
    configs = [parts]
    if shot == "compare":
        objects = list(scene.objects)
        configs = [bay(objects, parts, x) for x in (-13.55, 1.48, 16.45)]
        for obj in objects:
            obj.hide_render = True
    # Cool workshop on the outside, neutral steel under a warmer inspection light.
    studio_world(scene, (.035, .065, .096), .57)
    bpy.ops.mesh.primitive_plane_add(size=210, location=(0, 18, 0), rotation=(tau/4, 0, 0))
    bpy.context.object.name = "Slate studio cyclorama"
    bpy.context.object.data.materials.append(surface("Slate cyclorama", (.041, .063, .085), .12, .78))
    area(scene, "Long softbox on bevels", (-6, -7, 9), (-2.9, 0, 0), 2600, (15, 6), (1., .93, .83))
    area(scene, "Cool edge strip", (-1, 5, 8), (-2.4, 0, 0), 3050, (16, 5), (.63, .80, 1.))
    area(scene, "Fill reflected in anodizing", (-3, -9, -4), (-1, 0, 0), 1100, (14, 8), (.59, .80, 1.))
    area(scene, "Paddle rim light", (-11, -4, 2), (-7, 0, 0), 530, (3.2, 9), (1., .91, .79))
    area(scene, "Adjuster rim light", (9, -6, 2), (6, 0, 0), 680, (3, 6), (1., .81, .61))
    area(scene, "Backdrop pool", (2, 12, 5), (0, 18, -.8), 1550, (17, 11), (.40, .63, .86))
    if shot == "compare":
        for x in (-15, 15):
            area(scene, "Comparison softbox", (x, -6, 5), (x, 0, 0), 1650, (10, 5), (.84, .92, 1.))
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    return scene, configs, spin, stop


def left_setting(shot):
    return .144 if shot in ("eccentric", "arc", "short-travel") else xt.LEFT_CLEARANCE


def gap_setting(shot):
    return motion.GAPS[0] if shot in ("eccentric", "arc", "short-travel") else motion.GAP


def pose(shot, t, scene, configs, spin):
    theta = motion.angle(shot, t)
    p = motion.ease(t, *CAMERA_MOVES[shot]) if shot in CAMERA_MOVES else 0.
    turn = 0.
    if spin and shot in {"wheel", "release"}:
        turn = .34*motion.ease(t, 0., 3.12) if shot == "wheel" else .34+.27*motion.ease(t, 1.28, 3.12)
        spin.rotation_euler.x = turn
    angles = (theta, theta, min(theta, motion.STALL)) if shot == "compare" else (theta,)
    gaps = motion.GAPS if shot == "compare" else (gap_setting(shot),)
    thread_turn = 0.
    if shot == "thread":
        remaining = .152*(1-motion.ease(t, .54, 2.63))
        gaps = (motion.GAP+remaining,)
        # The right-hand thread advances toward -X as the nut turns clockwise from its end.
        thread_turn = tau*remaining/xt.THREAD_LEAD
    for parts, angle, gap in zip(configs, angles, gaps, strict=True):
        left = left_setting(shot)
        xt.set_pose(parts, angle, left_clearance=left, right_clearance=gap-left)
    withdrawal = 0.
    if shot == "exploded":
        withdrawal = 1.60*(motion.ease(t, .24, 1.82)-motion.ease(t, 2.87, 4.19))
        pivot, housing, adjuster, rod, thread = configs[0]
        for obj in (pivot, housing, rod, thread):
            obj.location.x -= withdrawal
        adjuster.location.x += .72*withdrawal
    if shot == "thread":
        configs[0][2].rotation_euler.x = thread_turn
    camera_pose(scene, shot, p)
    bpy.context.view_layer.update()
    return tuple(round(value, 7) for value in (*angles, *gaps, turn, p, withdrawal, thread_turn))


def markers(scene, configs, shot, stop):
    def screen(point):
        uv = world_to_camera_view(scene, scene.camera, Vector(point))
        return [uv.x, 1-uv.y]

    readings = []
    for i, parts in enumerate(configs):
        pivot, housing, adjuster, rod, _ = parts
        transform = pivot.parent.matrix_world if pivot.parent else Matrix.Identity(4)

        def mount(x, y, z):
            return screen(transform @ Vector((x, y, z)))

        theta = pivot.rotation_euler.y
        gap = motion.GAPS[i] if shot == "compare" else gap_setting(shot)
        advance_limit = left_setting(shot)
        arc = []
        if shot == "arc":
            for step in range(33):
                a = motion.ARC_START+(theta-motion.ARC_START)*step/32
                tip = Matrix.Rotation(a, 3, "Y") @ Vector(xt.TIP)
                # Both clamp faces are free to translate throughout this shot's arc.
                stroke = xt.cam_travel(a)
                pivot_x = xt.LEFT_FACE-advance_limit+min(stroke, advance_limit)
                pivot_x += xt.CAM_SEAT-xt.CAM_RADIUS-xt.cam_offset(a)
                arc.append(mount(pivot_x+tip.x, tip.y, tip.z))

        def housing_at(angle):
            return xt.LEFT_FACE-advance_limit+min(advance_limit, xt.cam_travel(angle))

        contact_z = -.67
        readings.append({
            "pivot": mount(pivot.location.x, -.72, 0),
            "cam": mount(pivot.location.x+xt.cam_offset(theta), -.326,
                         xt.ECCENTRICITY*sin(xt.HIGH_POINT-theta)),
            "seat": mount(housing.location.x+xt.CAM_SEAT, xt.CAM_CONTACT_DEPTH,
                          xt.ECCENTRICITY*sin(xt.HIGH_POINT-theta)),
            "stop": screen(housing.matrix_world @ Vector(stop)) if stop else None,
            "tip": screen(pivot.matrix_world @ Vector(xt.TIP)),
            "arc": arc,
            "travel_start": mount(housing_at(motion.ARC_START), .035, .87),
            "travel_end": mount(housing_at(motion.ARC_END), .035, .87),
            "travel_now": mount(housing.location.x, .035, .87),
            "tail": [mount(xt.RIGHT_FACE+.40, -.30, .27), mount(adjuster.location.x+.40, -.30, .27)],
            "left": [mount(housing.location.x, .08, contact_z), mount(xt.LEFT_FACE, .08, contact_z)],
            "right": [mount(adjuster.location.x, .08, contact_z), mount(xt.RIGHT_FACE, .08, contact_z)],
            "rod_start": screen(rod.matrix_world @ Vector((-.5, -.25, 0))),
            "rod_end": screen(rod.matrix_world @ Vector((.5, -.25, 0))),
            "rod": mount(rod.location.x, -.25, 0),
            "axle": mount(2.55, .015, .452),
            "load": motion.load(theta, gap),
            "peak_load": motion.load(xt.HIGH_POINT, motion.GAP),
            "stop_load": motion.load(xt.CLOSED, motion.GAP),
            "theta": theta,
            "stop_theta": xt.CLOSED,
        })
    return readings


def inspect(configs, shot):
    def child_named(parent, label):
        return next((child for child in parent.children if child.name.startswith(label)), None)

    contact_pairs = [(child_named(parts[0], "Eccentric working journal"),
                      child_named(parts[1], "Cam thrust seat")) for parts in configs]

    def readings(graph, parts, contact):
        pivot, housing, adjuster, rod, _ = parts
        cam, seat = contact
        cam_gap = 0.
        if cam and seat:
            evaluated = cam.evaluated_get(graph)
            tip = max((evaluated.matrix_world @ vertex.co for vertex in evaluated.data.vertices),
                      key=lambda vertex: vertex.x)
            seat = seat.evaluated_get(graph)
            origin = Vector((xt.CAM_SEAT-.10, xt.CAM_CONTACT_DEPTH, 0))
            origin.z = (seat.matrix_world.inverted() @ tip).z
            hit, point, _, _ = seat.ray_cast(origin, Vector((1, 0, 0)), distance=.20)
            if not hit:
                raise ValueError(f"{shot} cam has no thrust surface along its contact line")
            cam_gap = (seat.matrix_world @ point).x-tip.x
        return {
            "left_gap": xt.LEFT_FACE-housing.location.x,
            "review.right_gap": adjuster.location.x-xt.RIGHT_FACE,
            "cam_gap": cam_gap,
            "review.angle": pivot.rotation_euler.y,
            "review.extension": rod.scale.x,
        }

    def measure(graph):
        return readings(graph, configs[0], contact_pairs[0])

    def validate(graph):
        for index, (parts, contact) in enumerate(zip(configs, contact_pairs, strict=True)):
            if shot not in motion.EXTERIOR and any(obj is None for obj in contact):
                raise ValueError(f"{shot} panel {index+1} is missing its cutaway contact pair")
            values = readings(graph, parts, contact)
            if min(values["left_gap"], values["review.right_gap"]) < -.0001 or abs(values["cam_gap"]) > .0008:
                raise ValueError(f"{shot} panel {index+1} contact geometry: {values}")

    return measure, validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int, action="append")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    shot = motion.SHOTS[args.shot]
    scene, configs, spin, stop = make_shot(shot)
    render_settings(scene, "BLENDER_EEVEE", *((640, 360, 9) if args.preview else (1920, 1080, 24)))

    def seek(seconds):
        return pose(shot, seconds, scene, configs, spin)

    if "check_mechanics" in globals():
        measure, validate = inspect(configs, shot)
        if check_mechanics(scene, seek, count, measure, model=validate):
            return

    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    raw = args.directory / "raw"
    raw.mkdir(exist_ok=True)
    step = 2 if shot in motion.HALF_STEP else 3
    frames = args.sample_frame or range(0, count, step if args.preview else 1)
    states, graphics = {}, {}
    for frame in frames:
        t = frame/30
        state = seek(t)
        name = f"{frame:05d}.jpg"
        if state not in states:
            picture = raw / name
            if not picture.is_file():
                scene.render.filepath = str(picture)
                bpy.ops.render.render(write_still=True)
            states[state] = picture
        graphics[name] = [str(states[state]), t, markers(scene, configs, shot, stop)]
    manifest = args.directory / "graphics.json"
    manifest.write_text(json.dumps(graphics))
    subprocess.run([str(ROOT / ".venv/bin/python"), str(HERE / "graphics.py"),
                    shot, str(manifest), str(folder)], check=True)
    print(f"QR_RENDER {shot} {len(states)} unique poses for {len(graphics)} samples")


if __name__ == "__main__":
    main()
