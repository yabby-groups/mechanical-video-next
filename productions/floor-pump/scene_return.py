"""Keep the piston and outlet-check timing readable during the suction stroke."""
from pathlib import Path
import runpy

source = runpy.run_path(Path(__file__).with_name('scene.py'))
original_build = source['build']
ease = source['ease']


def build(index):
    scene, original_pose, measure = original_build(index)
    outlet = scene.objects['outlet check disk']

    def pose(time):
        original_pose(time)
        # Begin the upstroke at 1.45 s. The small initial expansion precedes
        # reseating, which completes before the intake markers enter.
        outlet.location.x = .84 + .29 * (1 - ease(time, 1.62, 2.27))

    return scene, pose, measure


if __name__ == '__main__':
    runner = source['main']
    runner.__globals__['build'] = build
    if 'check_mechanics' in globals():
        runner.__globals__['check_mechanics'] = check_mechanics
    runner()
