"""Keep the complete fracture cross-section and its labels in view."""

from pathlib import Path
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as original


original_build = original.build


def build(index, count):
    scene, pose = original_build(index, count)
    if index == 2:
        scene.objects["纵向剖面 · 裂纹放大"].location = (0, -1.06, -3)
    else:
        camera = scene.camera
        camera.location = (.52, -8, 1.06)
        camera.rotation_euler = (Vector((0, 0, .80)) - camera.location).to_track_quat("-Z", "Y").to_euler()
        heading = scene.objects["划线一侧受拉"]
        heading.data.body = "横向剖面 · 划线一侧受拉"
        heading.data.size = .152
    return scene, pose


if __name__ == "__main__":
    original.build = build
    original.check_mechanics = globals().get("check_mechanics")
    original.main()
