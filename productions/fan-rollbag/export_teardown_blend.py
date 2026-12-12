"""Save the teardown assembly and sectional shots with native Blender animation."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_blend import key_shapes
from drive_scene import PULL, RETURN, build as build_drive
from explode_scene import EXPLODE, build as build_exploded
from teardown_extract_scene import build as build_extraction
from teardown_scene import ASSEMBLE, EXTRACT, OPEN, build

SHOT_NAMES = {
    OPEN: '外壳打开',
    EXTRACT: '卷轴组件取出',
    EXPLODE: '卷轴组件拆开',
    PULL: '卷簧回卷示意 · 拉出',
    RETURN: '卷簧回卷示意 · 回收',
    ASSEMBLE: '装回外壳',
}


def bake_shot(shot, frames, folder):
    builders = {EXTRACT: build_extraction, EXPLODE: build_exploded,
                PULL: build_drive, RETURN: build_drive}
    scene, pose = builders.get(shot, build)(shot)
    scene.name = SHOT_NAMES[shot]
    scene.frame_end = frames
    transforms = {
        'Lower housing': 'location',
        'Upper housing': 'location',
        'Removable spindle and guide assembly': 'location',
        'Rotating spindle': 'rotation_euler',
        'Guide roller 1': 'location' if shot == EXPLODE else 'rotation_euler',
        'Guide roller 2': 'location' if shot == EXPLODE else 'rotation_euler',
        'End support group -1': 'location',
        'End support group 1': 'location',
        'Pull stop': 'location',
    }
    animated = [(scene.objects[name], path) for name, path in transforms.items()
                if name in scene.objects]
    animated.extend([
        (scene.camera, 'location'),
        (scene.camera, 'rotation_euler'),
        (scene.camera.data, 'ortho_scale'),
    ])
    meshes = [scene.objects[name] for name in (
        'Continuous ripstop tote · twin panels with openings', 'Flat spiral drive spring',
    )] if shot in (PULL, RETURN) else []
    step = .5 if meshes else 1
    for tick in range(round((frames - 1) / step) + 1):
        frame = 1 + tick * step
        pose((frame - 1) / scene.render.fps)
        for datablock, path in animated:
            datablock.keyframe_insert(data_path=path, frame=frame)
        for mesh in meshes:
            key_shapes(mesh, frame, step, frames)
    tracks = {datablock for datablock, _path in animated}
    for mesh in meshes:
        keys = mesh.data.shape_keys
        tracks.add(keys)
        basis = keys.key_blocks[0]
        coords = np.empty(len(mesh.data.vertices) * 3, dtype=np.float32)
        basis.data.foreach_get('co', coords)
        mesh.data.vertices.foreach_set('co', coords)
        mesh.data.update()
    for datablock in tracks:
        anim = datablock.animation_data
        for curve in action_get_channelbag_for_slot(anim.action, anim.action_slot).fcurves:
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
    scene.frame_set(1)
    path = Path(folder) / f'{shot}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('target', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(__file__).resolve().parent
    cuts = json.loads((source / 'edit.json').read_text())['shots']
    target = args.target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='teardown-blend-', dir=target.parent) as folder:
        paths = [
            bake_shot(cut['scene_shot'], cut['frames'], folder)
            for cut in cuts if cut['scene_shot'] in SHOT_NAMES
        ]
        bpy.ops.wm.open_mainfile(filepath=str(paths[0]))
        for path in paths[1:]:
            with bpy.data.libraries.load(str(path), link=False) as (external, local):
                local.scenes = external.scenes
                # Imported shots are selectable in the scene menu and must survive reopen.
        for scene in bpy.data.scenes:
            scene.use_fake_user = True
        for name in ('teardown.md', 'teardown_scene.py', 'teardown_extract_scene.py',
                     'explode_scene.py', 'drive_scene.py',
                     'scene.py', 'mechanism.py'):
            note = bpy.data.texts.new(name)
            note.write((source / name).read_text())
        bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)


if __name__ == '__main__':
    main()
