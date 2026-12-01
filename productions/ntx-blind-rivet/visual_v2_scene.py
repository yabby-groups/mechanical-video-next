"""Alternate photography of the NTX. The scene clock and contact meshes come from scene.py."""

from math import floor, pi, tau
from pathlib import Path
import runpy

base = runpy.run_path(str(Path(__file__).with_name('scene.py')))
bpy = base['bpy']
ease, Vector = base['ease'], base['Vector']
from cinematic import render_bevel
from product_visuals import loft, observe
from science_scene import opacity_tracks
from scene import linear_action

PHOTO = 'GESIPA NTX 1434040 product photo, qualitative transverse proportions'


def reshape_grips():
    # The manufacturer's visible silhouette supplies the stations. Transverse
    # sections are rounded reconstructions. Pivot and contact objects are shared.
    grips = {
        'Fixed grip': (
            (3.99, .69, .28, .27, .25), (4.26, .70, .34, .20, .30),
            (4.54, .67, .41, .44, .33), (4.75, .70, .42, .28, .32),
            (5.16, .72, .41, .23, .30), (5.45, .75, .40, .29, .28),
            (5.73, .77, .40, .25, .26), (6.04, .78, .38, .27, .25),
            (6.36, .80, .37, .22, .23), (6.70, .82, .37, .23, .24),
            (7.12, .85, .35, .23, .25), (7.52, .89, .33, .22, .23),
            (7.68, .90, .28, .15, .17), (7.76, .90, .06, .045, .05),
        ),
        'Moving grip': (
            (2.55, .34, .27, .22, .20), (2.72, .36, .38, .25, .34),
            (2.91, .36, .42, .27, .35), (3.17, .32, .39, .25, .24),
            (3.58, .32, .37, .23, .22), (4.05, .34, .36, .23, .21),
            (4.49, .40, .36, .24, .22), (4.93, .45, .36, .24, .23),
            (5.35, .50, .33, .23, .22), (5.55, .51, .28, .18, .17),
            (5.66, .51, .08, .060, .065),
        ),
    }
    for name, sections in grips.items():
        original = bpy.data.objects[name]
        fitted = loft(name + ' exterior', [(x, 0, z, w, lower, upper)
                                            for x, z, w, lower, upper in sections],
                      original.data.materials[0], parent=original, source=PHOTO)
        fitted['mechanical_source'] = original.name
        original.hide_render = True


def build(shot):
    scene, pose_source, measure = base['build'](shot)
    reshape_grips()
    shell = bpy.data.objects.get('Cast aluminium side frame')
    sweep = bpy.data.objects['Workshop sweep']
    # A dark, unbounded stage keeps the stock edge and rivet silhouette readable
    # as the lens goes underneath the workpiece.
    sweep.location.z = -2.65
    sweep.scale.x = sweep.scale.y = 8
    key = bpy.data.objects['Workshop softbox']
    key.data.size, key.data.size_y = 4.0, 8.0
    key.data.energy = 1680
    fill = bpy.data.objects['Fill under the board']
    fill.location.z = -1.12
    fill.data.energy = 240
    bpy.data.objects['Thin side reflection'].data.color = (.88, .94, 1)
    # Use the same projection for the cross-section and product. At the cut the
    # barrel stays at the chosen lookout instead of jumping across the frame.
    if shell and shot in (0, 1):
        paint = shell.data.materials[0]
        paint.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .31
        for index, name in enumerate(('Nosepiece storage boss forward', 'Nosepiece storage boss rear')):
            # The product photograph shows the two external bosses. Their
            # attachment and internal thread form are beyond this reconstruction.
            boss = base['ring'](name, ((.09, 0), (.21, 0), (.23, .13),
                                        (.20, .21), (.09, .21)), paint, shell.parent, sides=40)
            boss.location = (2.78 + .55 * index, .04, 1.30 - .13 * index)
            boss.rotation_euler.y = -.42
            render_bevel(boss, .018)
            tip = base['ring'](name + ' visible hex', ((.066, 0), (.168, 0),
                                                       (.19, .11), (.145, .17), (.066, .17)),
                              bpy.data.objects['Hex nosepiece'].data.materials[0], boss, sides=6)
            tip.location.z = .17

    if shot == 1:
        root = shell.parent
        material = shell.data.materials[0]
        front = base['profile']('Editorial front shell surface', [
            (-.52, .27), (-.32, 2.03), (.06, 2.25), (2.05, 1.6),
            (4.02, 1.17), (4.35, .92), (4.26, .53), (.45, .42),
        ], .15, material, root)
        front.location.y = -.34
        barrel = base['ring']('Editorial front head surface', (
            (.29, .08), (.45, .08), (.56, .42), (.59, 2.21),
            (.40, 2.21), (.38, .46),
        ), material, root, start=pi, end=tau, sides=40)
        for part in (front, barrel):
            render_bevel(part, .025)
            part['mechanical_source'] = root.name + ' (display-only cutaway)'
        opacity_tracks((front, barrel), [
            dict(object=part.name, keys=[(0, 1), (.1, 1), (.56, 0), (1, 0)])
            for part in (front, barrel)
        ], 61, linear_action)

    def pose(time):
        if shot == 1:
            frame = time * 30
            scene.frame_set(floor(frame) + 1, subframe=frame - floor(frame))
            for part in (front, barrel):
                part.hide_render = time >= 1.12
        pose_source(time)
        camera = scene.camera
        if shot == 0:
            change = ease(time, 9.5, 12.9)
            target = (0, 0, 1.28)
            direction = Vector((.33, -1, .32)).lerp(Vector((.10, -1, .24)), change)
            observe(camera, target, direction, 18.7 - 10.0 * change, 46,
                    screen=(.25 + .17 * change, .57))
        elif shot == 1:
            observe(camera, (0, 0, 1.28), (.10, -1, .24), 8.7, 46, screen=(.42, .57))
        elif shot == 2:
            steer = ease(time, 8.75, 10.99)
            anchor = (.05, 0, .40)
            if time < base['CAMERA_CUT']:
                direction = Vector((.17, -1, .18)).lerp(Vector((.14, -1, .045)), steer)
                observe(camera, anchor, direction, 11.8 - 3.9 * steer, 48,
                        screen=(.27 + .22 * steer, .48))
            else:
                lower = ease(time, 11, 14.4)
                direction = (.14 + .14 * lower, -1, .045 - .19 * lower)
                observe(camera, anchor, direction, 5.8, 53, screen=(.49, .48))
        elif shot == 3:
            progress = ease(time, .15, 3.25)
            observe(camera, (0, 0, -.03), (.26 + .44 * progress, -1, -.14 - .38 * progress),
                    4.8, 57, screen=(.46, .46))

    return scene, pose, measure
