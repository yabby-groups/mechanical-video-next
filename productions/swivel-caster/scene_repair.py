"""Refine shot framing and projection marks after checking the draft picture."""

from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import finish
from observation_path import observation_path

source = runpy.run_path(str(HERE / 'scene.py'), init_globals={
    name: globals()[name] for name in ('check_mechanics',) if name in globals()
})

VIEWS = {
    0: ((0, (.24,.18,1.45),(-.53,-1,.45),9.2,48),
        (6.6,(3.05,.18,1.42),(-.16,-1,.48),9.2,49)),
    2: ((0,(-.22,0,1.89),(-.37,-1,.49),8.2,53),
        (4.2,(0,0,2.82),(-.29,-1,.42),9.5,52),
        (8.8,(0,0,2.82),(-.23,-1,.36),9.1,52)),
    4: ((0,(2.3,0,1.34),(.0,-.68,1),9.0,49),
        (6.8,(.3,0,1.45),(.0,-.51,1),9.0,49)),
    5: ((0,(.9,1.45,1.5),(.0,-.48,1),12.6,44),
        (6.8,(2.45,1.45,1.5),(.0,-.48,1),12.6,44)),
}


def build(shot):
    scene, pose, measure = source['build'](shot)
    if shot in (4, 5):
        radius = .086
        make_disc, make_bar = source['cylinder'], source['block']
        marker = finish('Offset markers · explanatory overlay', 'coated_metal',
                        color=(.13,.021,.004), roughness=.87, illustrative=True)
        marker.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .06
        for name, lead in [('Caster', source['LEAD']), ('Long lead', 1.35)][:1 if shot == 4 else 2]:
            root = scene.objects[name]
            flank = scene.objects[name + ' swivel axis']
            make_disc('Projected fixed pivot', radius, .026, 2.84, marker, root, sides=20, edge=.004)
            centre = make_disc('Projected wheel centre', radius, .026, 2.84, marker, flank, sides=20, edge=.004)
            centre.location.x = -lead
            make_bar('Projected offset', (-lead/2,0,2.84), (lead,.038,.014), marker, flank, edge=0)
    view = observation_path(scene.camera, [(*row, (.50,.54)) for row in VIEWS[shot]])

    def seek(seconds):
        pose(seconds)
        view(seconds)

    return scene, seek, measure


if __name__ == '__main__':
    runner = source['main']
    runner.__globals__['build'] = build
    runner()
