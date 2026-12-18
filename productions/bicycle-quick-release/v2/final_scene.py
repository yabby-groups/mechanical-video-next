"""Spatial assembly and one fixed inspection view for the last XT work cycle."""

import argparse
import json
from math import sin
from pathlib import Path
import subprocess
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene as original

motion = original.motion
xt = original.xt
STRUCTURE = {"through-axle", "exploded", "sandwich", "eccentric"}
CYCLE = {"peak", "stop", "bias", "return-over", "uphill", "release"}
EXTERIOR_CUT = 1.63
# The model's skewer end lies 1.26 scene units beyond the clamp face and the
# threaded insert begins at .40. The nut is fully off after this axial travel.
THREAD_ENGAGEMENT = 1.26 - .40
DETACH = 169/30
ENGAGE = 67/30


def disengagement(t):
    # A short acceleration at each end leaves most of the five-lobe rotation
    # at a readable speed. Keep advance below half a lobe per 30 fps frame.
    start, ramp = .58, .26
    duration = DETACH-start
    elapsed = max(0., min(duration, t-start))
    edge = min(elapsed, duration-elapsed)
    distance = edge**2/(2*ramp) if edge < ramp else edge-ramp/2
    fraction = distance/(duration-ramp)
    return THREAD_ENGAGEMENT*(fraction if elapsed < duration/2 else 1-fraction)


def camera(scene, start, end, p):
    x, z, shoulder, tilt, width = [a+(b-a)*p for a, b in zip(start, end, strict=True)]
    target = Vector((x, 0, z))
    scene.camera.location = target + Vector((shoulder, -1, tilt))*48
    scene.camera.rotation_euler = (target-scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = width


def make_shot(shot, exterior):
    source = {"exploded": "thread", "release": "uphill" if not exterior else "release"}.get(shot, shot)
    scene, configs, spin, stop = original.make_shot(source)
    if shot == "exploded":
        # Keep the complete hub body and fork ends for the exterior assembly view.
        for obj in list(scene.objects):
            if obj.name.startswith(("J-bend", "Spoke nipple", "Center Lock rotor",
                                    "Stainless disc", "Rotor spider", "Tapered steel fork",
                                    "559 mm rim", "Pneumatic tire", "Tire tread")):
                bpy.data.objects.remove(obj, do_unlink=True)
    if shot == "sandwich":
        # Solid fork tips give the clamp stack an exterior reference on both ends.
        coat = bpy.data.materials["Deep blue fork enamel"]
        for obj in list(scene.objects):
            if obj.name.startswith(("Open fork end", "Secondary retention lip")):
                bpy.data.objects.remove(obj, do_unlink=True)
        for side in (-1, 1):
            xt.dropout(side, coat, section=False)
    return scene, configs, spin, stop


def pose(shot, t, rig, exterior):
    scene, configs, spin, _ = rig
    state = original.pose(shot, t, scene, configs, spin)
    pivot, housing, nut, rod, thread = configs[0]
    withdrawal = 0.
    if shot == "through-axle":
        # Start nearly down the axis and open out to the matching assembly view.
        camera(scene, (2.65, .05, 1.42, .48, 10.0), (-.78, -.13, .65, .38, 17.5),
               motion.ease(t, .55, 5.65))
        threading = disengagement(t)
        nut.location.x += threading+(1.06-THREAD_ENGAGEMENT)*motion.ease(t, DETACH, 5.95)
        nut.rotation_euler.x = original.tau*threading/xt.THREAD_LEAD
    elif shot == "exploded":
        # The nut comes off first. The shaft and lever then withdraw on the bore axis.
        xt.set_pose(configs[0], xt.OPEN)
        loose_travel = 2.22-THREAD_ENGAGEMENT
        nut.location.x += 1.06+1.16*motion.ease(t, 0., .60)-loose_travel*motion.ease(t, 1.45, ENGAGE)
        # Let the first turns read clearly. The cut to the clamp stack
        # elides the remaining seven full turns.
        threading = (THREAD_ENGAGEMENT-7*xt.THREAD_LEAD)*motion.ease(t, ENGAGE, 4.20)
        nut.location.x -= threading
        nut.rotation_euler.x = original.tau*(THREAD_ENGAGEMENT-threading)/xt.THREAD_LEAD
        withdrawal = 3.0*(motion.ease(t, .24, 1.10)-motion.ease(t, 1.38, 2.13))
        for obj in (pivot, housing, rod, thread):
            obj.location.x -= withdrawal
        camera(scene, (-.78, -.13, .65, .38, 17.5), (-1.65, -.32, .46, .45, 22.5),
               motion.ease(t, .02, 1.10))
    elif shot == "sandwich":
        theta = motion.sweep(xt.OPEN, xt.CLOSED, t, .88, 2.18)
        xt.set_pose(configs[0], theta)
        camera(scene, (-.60, .10, -.66, .53, 17.2), (.25, .36, -.39, .36, 15.7),
               motion.ease(t, .44, 5.62))
    elif shot == "eccentric":
        camera(scene, (-6.65, -.36, -.53, .40, 5.65), (-6.45, -.22, -.20, .18, 4.6),
               motion.ease(t, .24, 5.68))
    elif shot in CYCLE and not exterior:
        if shot == "release":
            # Keep the known release curve and its sound on the original clock.
            xt.set_pose(configs[0], motion.angle("release", t))
        view = (-1.88, .35, 0., 0., 23.)
        camera(scene, view, view, 0.)
    bpy.context.view_layer.update()
    if exterior:
        return state
    return (
        *(round(v, 8) for v in scene.camera.matrix_world.translation),
        round(scene.camera.data.ortho_scale, 8),
        round(pivot.rotation_euler.y, 8), round(pivot.location.x, 8),
        round(nut.location.x, 8), round(nut.rotation_euler.x, 8),
        round(rod.scale.x, 8), round(withdrawal, 8),
    )


def markers(shot, t, rig, exterior):
    scene, configs, _, stop = rig
    row = original.markers(scene, configs, shot, stop)[0]
    if exterior or shot not in CYCLE:
        return row

    def screen(point):
        uv = world_to_camera_view(scene, scene.camera, Vector(point))
        return [uv.x, 1-uv.y]

    pivot, housing, nut, rod, _ = configs[0]
    theta = pivot.rotation_euler.y
    z = xt.ECCENTRICITY*sin(xt.HIGH_POINT-theta)
    row["contact"] = screen((housing.location.x+xt.CAM_SEAT, xt.CAM_CONTACT_DEPTH, z))
    rest_start = xt.LEFT_FACE+xt.CAM_SEAT-xt.CAM_RADIUS-xt.cam_offset(motion.TOUCH)+.15
    row["extension"] = max(0., rod.scale.x-(xt.RIGHT_FACE+1.26-rest_start))
    row["gaps"] = [max(0., xt.LEFT_FACE-housing.location.x),
                   max(0., nut.location.x-xt.RIGHT_FACE)]
    return row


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
    if "check_mechanics" in globals():
        fixed = make_shot(shot, False)
        original.render_settings(fixed[0], "BLENDER_EEVEE", 1920, 1080, 24)
        measure, validate = original.inspect(fixed[1], "uphill" if shot == "release" else shot)

        def seek(seconds):
            return pose(shot, seconds, fixed, False)

        if check_mechanics(fixed[0], seek, count, measure, model=validate):
            return
    # The source index follows motion.py, whose order differs from screen order.
    raw = args.directory / "raw"
    folder = args.directory / f"shot-{args.shot}"
    raw.mkdir(parents=True, exist_ok=True)
    folder.mkdir(parents=True, exist_ok=True)
    step = 2 if shot in motion.HALF_STEP else 3
    frames = args.sample_frame or range(0, count, step if args.preview else 1)
    states, graphics = {}, {}
    rig = None
    previous_exterior = None
    for frame in frames:
        t = frame/30
        exterior = shot == "release" and t >= EXTERIOR_CUT
        if rig is None or exterior != previous_exterior:
            rig = make_shot(shot, exterior)
            original.render_settings(rig[0], "BLENDER_EEVEE",
                                     *((640, 360, 9) if args.preview else (1920, 1080, 24)))
            previous_exterior = exterior
        state = (exterior, pose(shot, t, rig, exterior))
        name = f"{frame:05d}.jpg"
        if state not in states:
            picture = raw / name
            if not picture.is_file():
                rig[0].render.filepath = str(picture)
                bpy.ops.render.render(write_still=True)
            states[state] = picture
        graphics[name] = [str(states[state]), t, markers(shot, t, rig, exterior)]
    manifest = args.directory / "graphics.json"
    manifest.write_text(json.dumps(graphics))
    subprocess.run([str(original.ROOT / ".venv/bin/python"), str(HERE / "final_graphics.py"),
                    shot, str(manifest), str(folder)], check=True)
    print(f"QR_RENDER {shot} {len(states)} unique poses for {len(graphics)} samples")


if __name__ == "__main__":
    main()
