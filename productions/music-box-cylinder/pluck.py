"""Side view of the pin lifting and releasing a comb tooth."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import build as build_movement
from stage import aim, render


def build(index, count):
    scene, pose_movement = build_movement(index, count)

    def pose(time):
        pose_movement(time)
        aim(scene.camera, (-.45, -.18, 2.07), (0, -.34, 1.77), 1.16)

    return scene, pose


if __name__ == "__main__":
    render(build)
