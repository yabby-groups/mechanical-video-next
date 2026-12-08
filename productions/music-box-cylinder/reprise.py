"""Read the final pair of pins after the melody returns."""
from pathlib import Path
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import build as build_movement
from stage import aim, render, smooth


REPRISE_ADVANCE_FRAMES = 20


def build(index, count):
    scene, pose_movement = build_movement(index, count)
    advance = REPRISE_ADVANCE_FRAMES / 30
    scene["release_times"] = [time - advance for time in scene["release_times"]]
    wide_eye = Vector((1.55, -5.4, 5.15))
    wide_target = Vector((0, -.22, 1.40))
    comb_eye = Vector((.20, -3.9, 6.2))
    comb_target = Vector((0, -.44, 1.60))

    def pose(time):
        pose_movement(time + advance)
        # Settle before the first note and keep both end teeth in one fixed view.
        approach = smooth((time - 1.1) / 5.7)
        aim(scene.camera, wide_eye.lerp(comb_eye, approach),
            wide_target.lerp(comb_target, approach), 4.70 - 1.35 * approach)

    return scene, pose


if __name__ == "__main__":
    render(build)
