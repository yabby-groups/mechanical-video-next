"""Local preview repairs for the membrane and the phase comparison."""
from math import sin, tau
from pathlib import Path
import runpy

import bpy

HERE = Path(__file__).resolve().parent
scene_module = runpy.run_path(str(HERE / 'scene.py'))
base_build = scene_module['build']
cylinder = scene_module['cylinder']
pipe = scene_module['pipe']
ring = scene_module['ring']


def build(index, spec):
    scene, base_pose = base_build(index, spec)
    if spec['id'] == 'foil':
        mouth = scene.objects['Mouthpiece rim']
        carriage = scene.objects['Diaphragm and needle carriage']
        amber = bpy.data.materials['amber glow']
        silver = bpy.data.materials['silver']
        plate = cylinder('Exposed diaphragm', .16, .025, 0, silver, carriage, sides=48)
        plate.rotation_euler.x = tau/4
        rim = ring('Exposed diaphragm rim', ((.15, 0), (.20, 0), (.20,.018), (.15,.018)),
                   amber, carriage, sides=48)
        rim.rotation_euler.x = tau/4
        stem = pipe('Membrane to recording point', [(0,-.13,0),(0,.16,0)], .025, amber, carriage)

        def pose(t):
            base_pose(t)
            section = t >= spec['speech'][1]
            mouth.hide_render = section
            for item in (plate, rim, stem):
                item.hide_render = not section
                item.location.y = -.03*sin(t*17)
            for item in scene.objects:
                if item.name.startswith('Acoustic pulse'):
                    item.hide_render = section
        return scene, pose

    meter_objects = tuple(obj for obj in scene.objects if obj.name.startswith(
        ('Direction indicator back', 'Zero point', 'Oscillation indicator')))
    for obj in meter_objects:
        obj.location.y -= 1.32
        obj.location.z += .20
    cam = scene.camera
    camera = scene_module['camera']
    def pose(t):
        base_pose(t)
        camera(cam, (0, -.89, 1.42), (.03,-8.4,2.22), 6.74)
    return scene, pose


if __name__ == '__main__':
    main = scene_module['main']
    main.__globals__['build'] = build
    if 'check_mechanics' in globals():
        main.__globals__['check_mechanics'] = check_mechanics
    main()
