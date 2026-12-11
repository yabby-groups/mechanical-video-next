"""Keep the wide-shot headings legible and return to the scored pane."""
from pathlib import Path
import sys


RETURN_FRAME = 171
SCORED_POSE = 0.231
ENDING_RETURN_FRAME = 198


def build_wide_view(original_build, index, count):
    from scene import box, surface

    headings = {0: "玻璃刀", 6: "划线  →  弯曲", 7: "普通可划切平板玻璃"}
    scene, original_pose = original_build(0 if index == 7 else index, count)
    heading = scene.objects[headings[0 if index == 7 else index]]
    camera = scene.camera
    initial_scale = camera.data.ortho_scale
    score = scene.objects["Surface score"]
    background = surface("Heading background", (.012, .029, .053), 0, 1)
    box("Heading backing", (0, 1.70, -3.04), (2.55, .34, .02), background,
        parent=camera, bevel=.014)

    def pose(seconds):
        show_scored_pane = (
            (index == 0 and seconds >= RETURN_FRAME / 30)
            or (index == 7 and seconds >= ENDING_RETURN_FRAME / 30)
        )
        pose_seconds = seconds
        if show_scored_pane:
            pose_seconds = SCORED_POSE * (count - 1) / 30
        elif index == 7:
            pose_seconds = .92 * (count - 1) / 30
        original_pose(pose_seconds)
        heading.data.body = "划线后 · 弯曲前" if show_scored_pane else headings[index]
        camera.data.ortho_scale = initial_scale * (0.94 if show_scored_pane and index == 0 else 1)
        score.scale.x = 1.6 if show_scored_pane else 1

    return scene, pose


if __name__ == "__main__":
    from functools import partial

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import scene

    scene.build = partial(build_wide_view, scene.build)
    if "check_mechanics" in globals():
        scene.check_mechanics = check_mechanics
    scene.main()
