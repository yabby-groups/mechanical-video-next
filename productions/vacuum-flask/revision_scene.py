"""Render only the changed vacuum flask scenes with the established models and lighting."""
import json
from math import cos, radians, sin
from pathlib import Path
import runpy

from mathutils import Vector

HERE = Path(__file__).resolve().parent
base = runpy.run_path(str(HERE / 'scene.py'))
bottle, mug, block, cylinder, arrow, pipe, bead, camera, ease = (
    base[name] for name in ('bottle', 'mug', 'block', 'cylinder', 'arrow',
                            'pipe', 'bead', 'camera', 'ease')
)


def stage(shot):
    scene, cam = base['setup'](shot)
    scene.eevee.shadow_ray_count = 1
    scene.objects['Front fill'].data.use_shadow = False
    scene.objects['Rim strip'].data.use_shadow = False
    materials = base['finish']()
    block('Table', (0, 0, -.24), (26, 16, .46), materials['floor'], edge=.09)
    return scene, cam, materials


def shell():
    scene, cam, materials = stage(7)
    _, _, cup = bottle('vacuum flask', 1.28, materials, section=True)
    bottle('exterior reference', -1.51, materials)
    for part in cup.children:
        part.hide_render = True
    guides = base['group']('low pressure jacket guides')
    arrow('arrow to jacket', (3.15, -.28, 2.08), (2.07, -.02, 2.08),
          materials['cold'], guides)
    arrow('arrow to jacket at base', (2.84, -.28, .61), (1.94, -.08, .37),
          materials['cold'], guides)

    def pose(t):
        focus = ease(t, 2.0, 4.7)
        camera(cam, (.1 + .31*focus, 0, 2.38), (1.35, -12, 3.0), 9.35 - .49*focus)
        for part in guides.children:
            part.hide_render = t < 2.3

    return scene, pose


def gas():
    scene, original_pose = base['build'](2)

    def pose(t):
        original_pose(t)
        camera(scene.camera, (0, 0, 2.0), (.9, -12, 2.8), 7.85)

    return scene, pose


def stream(name, material):
    curve = pipe(name, [(0, 0, 0)] * 9, .042, material, bezier=True)

    def update(start, finish, strength, *, bend, throat=None):
        curve.hide_render = strength < .03
        curve.data.bevel_depth = .040*max(.03, strength)
        for i, point in enumerate(curve.data.splines[0].bezier_points):
            u = i / 8
            if throat is not None:
                point.co = start.lerp(throat, u*2) if u <= .5 else throat.lerp(finish, 2*u-1)
            else:
                point.co = start.lerp(finish, u) + Vector((0, 0, bend*u*(1-u)))

    return update


def preparation(cues=None):
    if cues is None:
        cues = json.loads((HERE / 'revision-cues.json').read_text())['preparation']
    scene, cam, materials = stage(8)
    body, plug, cover = bottle('vacuum flask', .15, materials, section=True)
    plug.parent = None
    for part in cover.children:
        part.hide_render = True
    rinse = cylinder('rinse water in the liner', .62, 1.0, .5, materials['cold'], body, edge=.012)
    tea = cylinder('tea in the liner', .62, 1.0, .5, materials['hot'], body, edge=.012)
    receiving = mug('discard bowl', -1.95, materials, cool=True)
    receiving.location.y = -.64
    for part in receiving.children:
        if part.name.startswith(('ice cube', 'beverage surface')):
            part.hide_render = True
    waste = cylinder('discarded rinse water', .58, .07, .51, materials['cold'], receiving,
                     edge=.012)
    warm_stream = stream('water used to warm the liner', materials['cold'])
    waste_stream = stream('rinse water flowing into the bowl', materials['cold'])
    tea_stream = stream('tea flowing into the liner', materials['hot'])
    steam = base['tracers']('hot rinse water vapour', [(.15, -.14, 3.91), (.06, -.12, 4.32),
                                                      (.27, -.10, 4.71)], materials['steam'],
                             count=4, radius=.038)
    drain, refill, seal = (cues[key] for key in ('drain', 'refill', 'seal'))

    def liquid(object_, height):
        object_.hide_render = height < .02
        object_.scale.z = max(height, .02)
        object_.location.z = .48

    def pose(t):
        into_liner = ease(t, .61, 1.02) * (1 - ease(t, drain-.60, drain-.22))
        tilting = ease(t, drain, drain+.64)
        returning = ease(t, drain+1.45, drain+2.20)
        angle = tilting * (1-returning)
        discarded = ease(t, drain+.53, drain+1.46)
        into_tea = ease(t, refill+.10, refill+.42) * (1 - ease(t, seal-.35, seal-.07))
        tea_level = ease(t, refill+.26, seal-.10)
        raised = ease(t, seal, seal+.40)
        centered = ease(t, seal+.23, seal+.83)
        lowered = ease(t, seal+.83, seal+1.38)

        tilt = radians(101)*angle
        body.rotation_euler.y = -tilt
        body.location = (.15 + 1.72*sin(tilt), 0, 1.72*(1-cos(tilt)))
        plug.location = (.15 + 2.56*(1-centered), 0, -3.63*(1-raised) + .89*(raised-lowered))
        plug.rotation_euler.z = .9*(1-lowered)
        liquid(rinse, .68*ease(t, .77, drain-.50)*(1-tilting))
        liquid(tea, 1.88*tea_level)
        waste.hide_render = discarded < .03
        waste.location.z = .26*discarded

        mouth = Vector((body.location.x - 3.72*sin(tilt), -.10,
                        body.location.z + 3.72*cos(tilt)))
        throat = Vector((.15, -.13, 4.04))
        warm_stream(Vector((1.57, -.15, 6.20)), Vector((.15, -.13, 1.29)),
                    into_liner, bend=.66, throat=throat)
        outflow = ease(t, drain+.40, drain+.65) * (1-returning) * (1-discarded)
        waste_stream(mouth, Vector((-1.95, -.60, .80)), outflow, bend=.12)
        tea_stream(Vector((1.57, -.15, 6.20)), Vector((.15, -.13, 1.10 + tea_level)),
                   into_tea, bend=.66, throat=throat)
        steam(t*.86, ease(t, 1.15, 1.55) * (1 - ease(t, drain-.51, drain)))
        camera(cam, (-.32, 0, 2.46), (.95, -12.0, 4.3), 10.25)

    return scene, pose


def build(shot):
    return {2: gas, 7: shell, 8: preparation}[shot]()


if __name__ == '__main__':
    # The old launcher handles image sequences and the independent mechanics hook.
    base['main'].__globals__.update(build=build, **{
        key: globals()[key] for key in ('check_mechanics',) if key in globals()
    })
    base['main']()
