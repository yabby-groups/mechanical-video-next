"""Re-observation of the three-jaw chuck with a clean comparison silhouette."""
from pathlib import Path
import runpy
from mathutils import Vector

source = runpy.run_path(str(Path(__file__).with_name('scene.py')))
build_base = source['build']


def build(index):
    scene, pose_base, measure = build_base(index)
    drills = [scene.objects[name] for name in ('Larger drill', 'Smaller drill')]
    window = scene.objects['Fixed sectional window']

    def pose(seconds):
        pose_base(seconds)
        for drill in drills:
            for mesh in drill.children:
                mesh.hide_render = drill.hide_render
        if index == 5:
            # Back the camera up and follow the nut during the staged exploded view.
            amount = -window.location.z / 2.35
            outward = scene.camera.rotation_euler.to_matrix() @ Vector((0, 0, 1))
            scene.camera.location += outward * (-window.location.z * .67)
            scene.camera.location.z += .67 * amount

    return scene, pose, measure


if __name__ == '__main__':
    main = source['main']
    main.__globals__['build'] = build
    if 'check_mechanics' in globals():
        main.__globals__['check_mechanics'] = check_mechanics
    main()
