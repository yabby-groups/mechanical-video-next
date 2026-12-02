"""Keep the teaching section open toward the viewer while the train rotates."""
from math import pi
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as authored

original_build = authored.build


def build(shot):
    scene, pose, measure = original_build(shot)
    if shot in (4, 5, 6, 7):
        carrier = scene.objects['Carrier motion']
        case = scene.objects['Gear case and ring gear']
        index = scene.objects['Carrier white datum']
        index.parent = carrier
        axle_height = .12

        def reveal(t):
            pose(t)
            # Rotate the display mask independently of the material rotation.
            case.rotation_euler.x = pi - carrier.rotation_euler.x
            if shot == 6:
                authored.observe(scene.camera, (0,0,axle_height), (.08,-2.,4.),
                                 22., 45, screen=(.51,.57))

        return scene, reveal, measure
    if shot == 0:
        def widen(t):
            pose(t)
            authored.observe(scene.camera, (0,5.5,0), (.67,-1.58,2.50), 31-.46*t, 44,
                             screen=(.50,.53))

        return scene, widen, measure
    return scene, pose, measure


if __name__ == '__main__':
    authored.build = build
    if 'check_mechanics' in globals():
        authored.check_mechanics = check_mechanics
    authored.main()
