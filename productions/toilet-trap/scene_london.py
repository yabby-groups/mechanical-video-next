"""Reframe the riverbank with an enlarged interceptor cutaway."""
import runpy

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
base = runpy.run_path(str(HERE / 'scene.py'))
build_base = base['build']
bpy = base['bpy']


def build(shot, spec):
    scene, original_pose = build_base(shot, spec)
    colors = bpy.data.materials
    along_plane, section_tube, traces, camera, ease, block = (
        base[name] for name in ('along_plane', 'section_tube', 'traces', 'camera', 'ease', 'block')
    )
    root = base['group']('Exposed interceptor')
    route = along_plane([(-6.8, -.26), (6.84, -.38)], -.15)
    tunnel = section_tube('Exposed brick interceptor', route, .255, colors['sandstone'], root,
                          wall=.13, rows=50, sides=18)
    water = base['WaterPath']('Water in exposed interceptor', route, .233, colors['water'], root,
                              rows=30)
    current = traces('Downstream particles', route, 31, .09, colors['water pale'], root)
    feeds = []
    for x in (-5, -2.5, -.2, 2.8, 5.75):
        route_in = base['Route']([(x, 1.16, .075), (x, .82, .08), (x, .42, -.02),
                                 (x, .18, -.22), (x, -.12, -.31)])
        inlet = base['pipe']('Side sewer reaches collector', [route_in(i/20) for i in range(21)],
                             .08, colors['water pale'], root)
        feeds.append(inlet)
    bottom = block('Cutaway riverbed', (0, .15, -.64), (19, .99, .19), colors['slate'], root)
    buried = ['Interceptor schematic in bank', 'Intercepted flow toward downstream',
              'Local drains to interceptor', 'Outfall to river']

    def pose(t):
        original_pose(t)
        turn = ease(t, spec['speech'][1]+1.0, spec['speech'][1]+2.9)
        active = t >= spec['speech'][1]+1.34
        tunnel.hide_render = bottom.hide_render = not active
        for inlet in feeds:
            inlet.hide_render = not active
        for obj in scene.objects:
            if obj.name.startswith(tuple(buried)):
                obj.hide_render = active or not obj.name.startswith('Outfall to river')
        river = scene.objects['Thames surface']
        river.location.y = -1.5 - 2.0*turn
        river.location.z = -.41 - .24*turn
        water.pose(0, 1 if active else 0, ceiling=-.22)
        current(t*.54, gain=1 if active else 0, start=.015, stop=.995)
        camera(scene.camera, (.10+.55*turn, .10, .36-.27*turn),
               (2.2-1.55*turn, -12, 8.2-5.33*turn), 13.8 - .70*turn)
    return scene, pose


if __name__ == '__main__':
    base['main'].__globals__['build'] = build
    base['main']()
