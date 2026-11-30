"""Keep the cassette tracking marker out of the exploded shot."""
from pathlib import Path
import runpy


base = runpy.run_path(Path(__file__).with_name("scene.py"))
base_build = base["build"]


def build(shot):
    scene, pose = base_build(shot)
    scene.objects["Cassette witness head"].hide_render = True
    return scene, pose


if __name__ == "__main__":
    main = base["main"]
    main.__globals__.update(build=build)
    if "check_mechanics" in globals():
        main.__globals__["check_mechanics"] = check_mechanics
    main()
