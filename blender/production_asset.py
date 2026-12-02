"""Append the registered mesh objects and their actual parent transforms."""
import bpy

from mechanical_video_next.asset_import import installed, read_record


def append_parts(record_path):
    record = read_record(record_path)
    path = installed(record_path) / 'assembly.blend'
    names = list(record['parts'].values())
    with bpy.data.libraries.load(str(path), link=False) as (library, target):
        missing = set(names).difference(library.objects)
        if missing:
            raise ValueError(f'Registered objects missing in Blend: {sorted(missing)}')
        target.objects = names
    for mesh in target.objects:
        obj = mesh
        while obj is not None:
            if obj.name not in bpy.context.scene.objects:
                bpy.context.scene.collection.objects.link(obj)
            obj = obj.parent
    bpy.context.view_layer.update()
    return dict(zip(record['parts'], target.objects, strict=True))
