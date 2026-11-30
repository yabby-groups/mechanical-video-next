"""Original exploded and sectional animation of the DT Swiss 350 Ratchet System."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy

from mathutils import Quaternion

COMMON = Path(__file__).parents[1] / "quarter-turn-faucet" / "scene.py"
studio = runpy.run_path(str(COMMON))
block, camera, cylinder, ease, group, material, pipe, ring, setup = (
    studio[key] for key in ("block", "camera", "cylinder", "ease", "group", "material", "pipe", "ring", "setup")
)
PITCH = tau / 36
HEIGHT = .115
RAMP_STEPS = 12
AXLE = (0, pi / 2, 0)


def axial_cylinder(name, radius, length, center, finish, parent=None):
    obj = cylinder(name, radius, length, 0, finish, parent, edge=.012)
    obj.location.x = center
    obj.rotation_euler = AXLE
    return obj


def profile(name, points, finish, parent=None, *, section=False, center=0):
    obj = ring(name, points, finish, parent, start=-.88 if section else 0,
               end=3.22 if section else tau, sides=96)
    obj.rotation_euler = AXLE
    obj.location.x = center
    return obj


def face_ratchet(name, side, finish):
    """Two complementary axial ramp faces with a common angular tooth phase."""
    vertices, faces = [], []
    for tooth in range(36):
        for step in range(RAMP_STEPS + 1):
            phase = step / RAMP_STEPS
            angle = (tooth + phase) * PITCH
            face = phase * HEIGHT
            back = -.20 if side < 0 else .27
            vertices.extend((x, r*cos(angle), r*sin(angle))
                            for x,r in ((face,.63),(face,1.03),(back,1.03),(back,.63)))
    segments = 36 * (RAMP_STEPS + 1)
    for i in range(segments):
        j = (i+1) % segments
        for k in range(4):
            if i % (RAMP_STEPS + 1) == RAMP_STEPS and k == 2:
                continue
            following = (k+1) % 4
            face = (4*i+k, 4*i+following, 4*j+following, 4*j+k)
            for triangle in ((face[0], face[1], face[2]), (face[0], face[2], face[3])):
                faces.append(triangle if side < 0 else triangle[::-1])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(finish)
    for tooth in range(18):
        angle = tooth*tau/18
        tab = block("Guide spline", ((-.11 if side < 0 else .21), 1.066*cos(angle), 1.066*sin(angle)),
                    (.13,.13,.10), finish, obj, edge=.012)
        tab.rotation_euler.x = angle
    return obj


def spring(name, side, finish, parent):
    points = [(side*(.34+.34*i/120), (.73+.19*i/120)*cos(i*tau*3/120),
               (.73+.19*i/120)*sin(i*tau*3/120)) for i in range(121)]
    return pipe(name, points, .027, finish, parent)


def cog(name, x, radius, finish, parent, teeth):
    vertices, faces = [], []
    for index in range(teeth):
        for flank, outer in ((0,.93),(.25,1),(.58,1),(.82,.93)):
            theta = (index+flank)*tau/teeth
            vertices.extend((x+offset, radial*cos(theta), radial*sin(theta))
                            for offset, radial in ((-.045,radius*outer),(.045,radius*outer),
                                                   (.045,.86),(-.045,.86)))
    length = 4*teeth
    for i in range(length):
        j = (i+1) % length
        for k in range(4):
            m = (k+1) % 4
            faces.append((4*i+k,4*i+m,4*j+m,4*j+k))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(finish)


def wheel(root, metal, black, accent):
    for name, radius, depth, finish in (("Rear tire",5.9,.45,black),("Rear rim",5.57,.17,metal)):
        points = [(radius-.17,-depth),(radius+.03,-depth*.7),(radius+.10,0),
                  (radius+.03,depth*.7),(radius-.17,depth),(radius-.22,0)]
        profile(name, points, finish, root, center=-1.94)
    for n in range(24):
        a = n*tau/24
        first = (-1.94+.55*(-1)**n,.75*cos(a+.34),.75*sin(a+.34))
        last = (-1.94,5.48*cos(a),5.48*sin(a))
        pipe("Spoke", [first,last], .018, metal, root)
    for angle in (0, pi/2, pi, 3*pi/2):
        pipe("Wheel position witness", [(-1.48,r*cos(angle),r*sin(angle)) for r in (5.8,5.98)],
             .035, accent, root)


def build(shot):
    scene, cam = setup(shot)
    color = lambda name, rgb, metallic=.0, roughness=.35: material(name, rgb, metallic, roughness)
    shell_finish = color("Anodized deep graphite", (.022,.043,.052), .62)
    blue = color("Shell-side blue", (.048,.43,.73), .57)
    gold = color("Freehub-side copper", (.90,.36,.08), .54)
    steel = color("Satin steel", (.49,.58,.61), .66)
    black = color("Tire rubber", (.025,.033,.037), .06, .67)
    floor = color("Studio teal slate", (.061,.125,.150), .08, .63)
    block("Backdrop", (0,0,-6.25), (200,200,.3), floor, edge=0)
    shell = group("Hub shell reference")
    free = group("Freehub body reference")
    left = face_ratchet("Hub-side ratchet", -1, blue)
    right = face_ratchet("Freehub-side ratchet", 1, gold)
    shell_parts = []
    free_parts = []
    outline = shot in (0, 6)
    explode = shot == 2
    if outline:
        wheel(shell, steel, black, blue)
    hub_profile = [(1.1,-3.6),(1.47,-3.5),(1.48,-3.27),(1.18,-3.18),(1.12,-2.9),
                   (1.12,-.93),(1.45,-.78),(1.56,-.61),(1.46,-.41),(1.24,-.38),
                   (1.18,.18),(1.08,.18),(1.08,-3.6)]
    hub = profile("350 shell and two spoke flanges", hub_profile, shell_finish, shell,
                  section=not outline or shot == 6)
    shell_parts.append(hub)
    body_profile = [(1.08,.14),(1.15,.18),(1.15,2.82),(.98,3.02),(.59,3.02),(.59,.14)]
    body = profile("Splined cassette freehub", body_profile, steel, free, section=not outline or shot == 6)
    free_parts.append(body)
    for index in range(12):
        angle = index*tau/12
        if not outline and index in (0,1,2,10,11):
            continue
        rib = block("Freehub body spline", (1.51,1.13*cos(angle),1.13*sin(angle)),
                    (2.63,.20,.10), steel, free, edge=.014)
        rib.rotation_euler.x = angle
        free_parts.append(rib)
    axle = axial_cylinder("Fixed axle", .34, 7.6, -.37, steel)
    if outline or shot == 1:
        for index, radius in enumerate((2.4,2.12,1.91,1.72,1.56,1.42)):
            cog("Cassette sprocket", .62+index*.35, radius+(.36 if outline else 0), steel, free, 36-index*3)
        block("Cassette angular position witness", (2.43,1.31,0), (.125,.32,.115), gold, free)
    block("Cassette witness head", (2.48,1.45,0), (.17,.23,.23), gold, free, edge=.028)
    left_spring = spring("Hub-side conical spring", -1, steel, left)
    right_spring = spring("Freehub-side conical spring", 1, steel, right)

    def pose(t):
        if shot == 0:
            shell_angle, relative = -1.12*t, .75*max(0,t-1.08)
        elif shot in (1,3):
            shell_angle, relative = -.64*t, 0
        elif shot in (4,6):
            shell_angle, relative = -.96*t, .53*t
        elif shot == 5:
            shell_angle = -.77*t
            relative = .13 if t < 2 else max(0, .13-.50*(t-2))
        else:
            shell_angle, relative = 0, 0
        phase = (relative/PITCH) % 1
        shell.rotation_euler.x = left.rotation_euler.x = shell_angle
        free.rotation_euler.x = right.rotation_euler.x = shell_angle+relative
        right.location.x = HEIGHT*phase
        right_spring.scale.x = 1-(right.location.x)*.85
        if shot in (1, 6):
            for obj, angle in ((hub, shell_angle), (body, shell_angle+relative)):
                obj.rotation_euler = (Quaternion((1,0,0), -angle)
                                      @ Quaternion((0,1,0), pi/2)).to_euler()
        if shot == 0:
            camera(cam, (0,0,.65), (1.47,-1.03,.76), 15.8-.7*ease(t,0,6))
        elif shot == 1:
            camera(cam, (-.30,0,.19), (.12,-1,.23), 8.76-1.05*ease(t,0,6))
        elif explode:
            shift = ease(t,.25,3.1)
            for obj in shell_parts+free_parts:
                obj.hide_render = True
            left.location.x = -.77*shift
            right.location.x += 1.28*shift
            left_spring.location.x = -.79*shift
            right_spring.location.x = 1.26*shift
            camera(cam, (.24,0,.15), (.40,.89,.63), 8.65-.6*shift)
        elif shot in (3,4,5):
            for obj in shell_parts+free_parts:
                obj.hide_render = True
            axle.hide_render = True
            camera(cam, (.05,0,.29), ((.26 if shot==3 else .13), .92,.47), 5.05-.35*ease(t,0,6))
        else:
            camera(cam, (-.10,0,.58), (.81,-1,.48), 14.6+.65*ease(t,0,7))

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot)
    ratchet = scene.objects["Freehub-side ratchet"]

    def measure(graph):
        return {"shift": ratchet.evaluated_get(graph).matrix_world.translation.x}

    if "check_mechanics" in globals() and check_mechanics(scene, pose, count, measure,
                                                          model=lambda graph: None, substeps=2):
        return
    scene.render.resolution_percentage = 40 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 8
    destination = args.directory / f"shot-{args.shot}"
    destination.mkdir(exist_ok=True)
    for frame in range(0, count, 5 if args.preview else 1):
        image = destination / f"{frame:05}.jpg"
        if not image.is_file():
            scene.frame_set(frame)
            pose(frame/30)
            scene.render.filepath = str(image)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
