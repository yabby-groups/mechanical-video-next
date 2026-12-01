"""An axial cover lift with a seal-level observation on the original valve clock."""

from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'blender'))
from product_visuals import observe, rail_pose

base = runpy.run_path(str(Path(__file__).with_name('scene.py')))
bpy, ease = base['bpy'], base['ease']


def build(shot):
    scene, original_pose, measure = base['build'](shot)
    cover = next(obj for obj in scene.objects if obj.name.startswith('Removable'))
    location = cover.location.copy()
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.14, .17, .12, 1)
    for light in scene.objects:
        if light.type == 'LIGHT':
            light.data.energy *= 1.15

    def pose(time):
        original_pose(time)
        # The cover's measured height is preserved while framing the exposed rim.
        amount = ease(time, .58, 2.37) * (1 - ease(time, 5.27, 7.35))
        rail_pose(cover, location, location + type(location)((0, 0, 1.53)), amount)
        approach = ease(time, 1.10, 2.88)
        observe(scene.camera, (0, 0, 5.91), (.42 - .16 * approach, -1, .37 - .10 * approach),
                9.0 - .65 * approach, 46, screen=(.48, .37))

    return scene, pose, measure
