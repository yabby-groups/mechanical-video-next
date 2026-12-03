"""Exercise the shared contact lighting with a pivoting belt tensioner."""
from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import finish, presentation_surface
from product_stage import product_stage
from observation_path import observation_path

source = runpy.run_path(str(HERE / 'scene.py'), init_globals={
    name: globals()[name] for name in ('check_mechanics',) if name in globals()
})


def build():
    scene, pose, measure = source['build']()
    for obj in tuple(scene.objects):
        if obj.type == 'LIGHT' or obj.name == 'Display surface':
            bpy.data.objects.remove(obj, do_unlink=True)
    product_stage(scene, 'inspection', (0, .75, .6), 2.2, floor=-.52)
    aluminium = finish('Cast housing', 'aluminium', roughness=.49, mm_per_unit=50,
                       grain_mm=(.44,.45,.41), bump_mm=.011)
    support = scene.objects['Free-running smooth roller']
    for name in ('Fixed tensioner pivot', 'Raised rib of cast arm'):
        presentation_surface(scene.objects[name], aluminium)
    camera = observation_path(scene.camera, (
        (0., (0,.86,.55),(.10,-.38,1),11.3,47,(.48,.57)),
        (4.6, lambda: support.matrix_world.translation, (.19,-.43,1),7.4,50,(.53,.57)),
        (7.3, lambda: support.matrix_world.translation, (.19,-.43,1),6.2,49,(.53,.57)),
        (9.4, lambda: support.matrix_world.translation, (.18,-.39,1),5.6,50,(.53,.57)),
        (12., (.49,1.16,.64),(.10,-.34,1),7.2,46,(.51,.58)),
    ))

    def seek(seconds):
        pose(seconds)
        camera(seconds)

    return scene, seek, measure


if __name__ == '__main__':
    runner = source['main']
    runner.__globals__['build'] = build
    runner()
