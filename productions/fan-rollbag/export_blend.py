"""Bake the editable product and a section view into a self-contained .blend."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from bpy_extras.anim_utils import action_get_channelbag_for_slot

from mechanism import FREE_MAX, pose_values


def key_shapes(obj, frame, step, end):
    if not obj.data.shape_keys:
        obj.shape_key_add(name='Basis', from_mix=False)
    block = obj.shape_key_add(name=f'Pose {frame:06.1f}', from_mix=False)
    coords = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
    obj.data.vertices.foreach_get('co',coords)
    block.data.foreach_set('co',coords)
    for when,value in ((frame-step,0),(frame,1),(frame+step,0)):
        if 1 <= when <= end:
            block.value=value
            block.keyframe_insert(data_path='value', frame=when)


def cycle_pose(t):
    if t<9:
        free, opened, jam, unlocked = pose_values(1,t+.8)
        return free,opened,jam,unlocked
    if t<11:
        return FREE_MAX,1,0,0
    return pose_values(8,t-11+3.35)


def bake(scene, pose, directory, section):
    scene.name='剖面 · 卷收循环' if section else '完整外壳 · 卷收循环'
    pieces=['Continuous ripstop tote · twin panels with openings','Flat spiral drive spring']
    parts=[scene.objects[name] for name in pieces]
    scene.frame_end=753
    # Keep the chord between consecutive cloth poses outside the core.
    step=.5
    transforms={'Rotating spindle':'rotation_euler','Pull stop':'location',
                'Guide roller 1':'rotation_euler','Guide roller 2':'rotation_euler',
                'Axial dog and external slider':'location'}
    for sample in range(2*(scene.frame_end-1)+1):
        frame=1+sample*step
        t=(frame-1)/30
        pose(t,cycle_pose(t))
        for item in parts:
            key_shapes(item,frame,step,scene.frame_end)
        for name,path in transforms.items():
            scene.objects[name].keyframe_insert(data_path=path,frame=frame)
        scene.camera.keyframe_insert(data_path='location',frame=frame)
        scene.camera.keyframe_insert(data_path='rotation_euler',frame=frame)
        scene.camera.data.keyframe_insert(data_path='ortho_scale',frame=frame)
    # Make the source interpretation available inside Blender.
    for datablock in [*(obj.data.shape_keys for obj in parts), scene.camera, scene.camera.data,
                      *(scene.objects[name] for name in transforms)]:
        animation = datablock.animation_data
        channels = action_get_channelbag_for_slot(animation.action, animation.action_slot)
        for curve in channels.fcurves:
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
    for (frame,label) in ((1,'抽出'),(171,'锁销入槽'),(184,'展开'),(331,'合拢'),
                          (421,'释放'),(449,'回卷'),(703,'收纳')):
        scene.timeline_markers.new(label,frame=frame)
    scene['motion_model']='布面与卷簧的约束参数化；设定的位移轨迹用于概念演示。'
    scene.frame_set(230)
    for item in parts:
        basis=item.data.shape_keys.key_blocks[0]
        coords=np.empty(len(item.data.vertices)*3,dtype=np.float32)
        basis.data.foreach_get('co',coords)
        item.data.vertices.foreach_set('co',coords)
        item.data.update()
    bpy.context.view_layer.update()
    path=Path(directory)/('section.blend' if section else 'complete.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    return path


def save(scene, pose, args):
    from scene import build

    target=args.blend.resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=target.parent,prefix='bake-') as folder:
        full=bake(scene,pose,folder,False)
        section,section_pose=build(8,section_override=True,product_only=True)
        cut=bake(section,section_pose,folder,True)
        bpy.ops.wm.open_mainfile(filepath=str(full))
        with bpy.data.libraries.load(str(cut),link=False) as (source, local):
            local.scenes=source.scenes
        for filename in ('concept.md','sizing.md','mechanism.py','scene.py'):
            note=bpy.data.texts.new(filename)
            note.write((Path(__file__).parent/filename).read_text())
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
        summary={s.name: {'objects':len(s.objects),'frames':s.frame_end,'fps':s.render.fps}
                 for s in bpy.data.scenes}
        target.with_suffix('.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
