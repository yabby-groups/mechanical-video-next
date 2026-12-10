"""Keep the slow-motion caption in view as the camera follows the fracture."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import GLASS_SAMPLES, build as original_build, render


def build(index, count):
    scene, pose = original_build(index, count)
    camera = scene.camera
    caption = scene.objects["慢放示意"]
    caption.parent = camera
    caption.rotation_euler = (0, 0, 0)

    def pose_with_caption(t):
        pose(t)
        width = camera.data.ortho_scale
        caption.location = (.29 * width, .176 * width, -3)
        caption.data.size = .045 * width

    return scene, pose_with_caption


if __name__ == "__main__":
    render(build, samples=GLASS_SAMPLES)
