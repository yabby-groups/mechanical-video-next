"""Keep the complete bird and cup in frame through the closing dip and reset."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import aim, build as build_tabletop, render


def build(index, count):
    scene, pose = build_tabletop(index, count)
    aim(scene.camera, (3.5, -10, 3.7), (.32, 0, 1.86), 7.42)
    return scene, pose


if __name__ == "__main__":
    render(build)
