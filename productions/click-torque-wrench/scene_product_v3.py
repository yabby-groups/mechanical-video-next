"""Photograph the existing torque mechanism on the same mechanical clocks."""

from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import finish, presentation_surface
from observation_path import observation_path
from product_stage import product_stage

repair = runpy.run_path(str(HERE / 'scene_observation_repair.py'), init_globals={
    name: globals()[name] for name in ('check_mechanics',) if name in globals()
})
source = repair['source']


def build(shot):
    builder = repair['build'] if shot in (2, 4, 5) else source['build']
    scene, pose, measure = builder(shot)
    for obj in tuple(scene.objects):
        if obj.type == 'LIGHT' or obj.name == 'Matte blue-gray bench':
            bpy.data.objects.remove(obj, do_unlink=True)
    stage = 'workbench' if shot in (0, 6) else 'experiment' if shot == 5 else 'inspection'
    center = (-.75, 0, 0) if shot == 2 else (0, 0, 0)
    product_stage(scene, stage, center, 2.7, floor=-4.05)
    families = (
        (('Honed steel tube', 'Sectioned shell'), 'brushed_stainless', (.37, .42, .47), .22,
         (2.8, .24, .24), .33),
        (('Round ratchet', 'Transverse pivot'), 'chrome', (.55, .58, .61), .17, None, 0),
        (('Grip rib', 'End locking ring'), 'hard_rubber', (.018, .030, .038), .58, (.38, .38, .38), 0),
        (('Molded blue handle', 'Retained half'), 'abs', (.014, .15, .34), .34, (.45, .45, .45), 0),
        (('Trip block',), 'steel', (.67, .42, .19), .27, None, 0),
    )
    for prefixes, family, color, roughness, grain, anisotropy in families:
        material = finish(prefixes[0], family, color=color, roughness=roughness, grain_mm=grain,
                          bump_mm=.005 if grain else 0, mm_per_unit=31, anisotropy=anisotropy,
                          illustrative=prefixes == ('Trip block',))
        for obj in scene.objects:
            if obj.name.startswith(prefixes) and obj.material_slots:
                presentation_surface(obj, material)
    if shot != 2:
        return scene, pose, measure

    block = scene.objects['Trip block']
    center = lambda: block.parent.matrix_world @ block.location
    camera = observation_path(scene.camera, (
        (0.0, (-3.3, 0, 0), (-.20, -.43, 1), 7.9, 47, (.49, .55)),
        (4.7, center, (.10, -.38, 1), 3.15, 56, (.49, .56)),
        (5.6, center, (.10, -.38, 1), 2.29, 59, (.49, .56)),
        (7.5, center, (.10, -.38, 1), 2.29, 59, (.49, .56)),
        (11.4, (-.85, .18, 0), (.18, -.55, 1), 3.6, 51, (.50, .56)),
    ))

    def seek(seconds):
        pose(seconds)
        bpy.context.view_layer.update()
        camera(seconds)

    return scene, seek, measure


if __name__ == '__main__':
    runner = source['main']
    runner.__globals__['build'] = build
    runner()
