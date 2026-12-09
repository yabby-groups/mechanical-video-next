"""Time the tray and clamp demonstration against its spoken phrases."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as original


initial_build = original.build


def build(index, count):
    scene, pose = initial_build(index, count)
    duration = count / 30
    closure = 1.31
    clamped = 2.82

    def retimed_pose(t):
        if t <= closure:
            progress = .67 * t / closure
        elif t <= clamped:
            progress = .67 + .22 * (t - closure) / (clamped - closure)
        else:
            progress = .89 + .11 * (t - clamped) / (duration - clamped)
        pose(progress * duration)

    return scene, retimed_pose


if __name__ == "__main__":
    original.build = build
    original.check_mechanics = globals().get("check_mechanics")
    original.render()
