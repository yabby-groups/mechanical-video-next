"""Keep the highlighted exit step occluded beneath the upper landing."""
from pathlib import Path
import runpy

retake = runpy.run_path(str(Path(__file__).with_name("scene-retake.py")))


def build(shot, count):
    scene, pose, measure = retake["build"](shot, count)
    upper_floor_height = retake["original"]["END_Z"]
    for obj in scene.objects:
        if (obj.name.startswith("Stone floor")
                and obj.data.vertices[0].co.z > upper_floor_height - .1):
            # The landing surface must sit above the moving tread beneath it.
            obj.location.z += .014
    return scene, pose, measure


if __name__ == "__main__":
    main = retake["original_main"]
    main.__globals__["build"] = build
    if "check_mechanics" in globals():
        main.__globals__["check_mechanics"] = check_mechanics
    main()
