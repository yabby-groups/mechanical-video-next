"""Import scene data and inventory independently selectable mesh objects."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def import_blend(source):
    # Append data rather than opening a downloaded file as the active document.
    # External libraries must already be packed into the supplied source.
    with bpy.data.libraries.load(str(source), link=False) as (library, target):
        target.objects = library.objects
    for obj in target.objects:
        if obj is not None and obj.name not in bpy.context.scene.objects:
            bpy.context.scene.collection.objects.link(obj)


def import_geometry(source, unit_scale):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    suffix = source.suffix.lower()
    if suffix == '.blend':
        import_blend(source)
    elif suffix in {'.glb', '.gltf'}:
        bpy.ops.import_scene.gltf(filepath=str(source))
    elif suffix == '.stl':
        bpy.ops.wm.stl_import(filepath=str(source), global_scale=unit_scale)
    elif suffix == '.obj':
        bpy.ops.wm.obj_import(filepath=str(source), global_scale=unit_scale)
    elif suffix == '.fbx':
        bpy.ops.import_scene.fbx(filepath=str(source))
    else:
        raise ValueError(f'Unsupported Blender import format {suffix}')
    bpy.context.view_layer.update()
    if any(library for library in bpy.data.libraries):
        raise ValueError('Asset still has external Blender libraries')


def inventory(require_assembly):
    nodes = list(bpy.context.scene.objects)
    meshes = [obj for obj in nodes if obj.type == 'MESH' and obj.data.vertices]
    if not meshes or (require_assembly and len(meshes) < 2):
        raise ValueError('Expected independently selectable mesh objects')
    corners = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    rows = []
    for obj in meshes:
        obj.data.calc_loop_triangles()
        rows.append({'name': obj.name, 'vertices': len(obj.data.vertices),
                     'triangles': len(obj.data.loop_triangles), 'mesh': obj.data.name,
                     'parent': obj.parent.name if obj.parent else None,
                     'materials': [slot.name for slot in obj.material_slots],
                     'world_matrix': [v for row in obj.matrix_world for v in row],
                     'bounds': [list(v) for v in obj.bound_box]})
    return {'independent_objects': len(meshes), 'parts': rows,
            'nodes': {obj.name: obj.parent.name if obj.parent else None for obj in nodes},
            'dimensions_m': [max(v[i] for v in corners) - min(v[i] for v in corners) for i in range(3)],
            'triangles': sum(row['triangles'] for row in rows),
            'status': 'STRUCTURAL_ONLY_NEEDS_PART_MAPPING_AND_LICENSE_REVIEW'}


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--unit-scale', type=float, default=1.)
parser.add_argument('--allow-part', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
import_geometry(args.source, args.unit_scale)
report = inventory(require_assembly=not args.allow_part)
bpy.ops.file.pack_all()
missing_images = [img.name for img in bpy.data.images if img.source == 'FILE' and not img.packed_file]
if missing_images:
    raise ValueError(f'Asset has unpacked file textures: {missing_images}')
bpy.ops.wm.save_as_mainfile(filepath=str(args.output))
args.output.with_suffix('.inventory.json').write_text(json.dumps(report, indent=2))
