"""Compare reference-based installation detail with the original hinge on the same shots."""
import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scene import build, board, cylinder, ring
from cinematic import finish, render_bevel


def refine():
    steel = bpy.data.materials['Nickel finish']
    # The photo shows a light edge band and a distinct face/end grain direction.
    veneer = finish('Door edge band', 'wood', color=(.48, .278, .129),
                    grain_mm=(1.5, 120, 2.8), bump_mm=.09, mm_per_unit=25)
    recess = bpy.data.materials['Recess shadow']
    for panel in [obj for obj in bpy.context.scene.objects if obj.name in {'Oak door', 'Door reference'}]:
        half = panel.dimensions * .5
        location = panel.location.copy()
        location.x -= half.x
        board('Separate furniture edge band', location, (.026, 2 * half.y, 2 * half.z - .014),
              veneer, parent=panel.parent, bevel=.008)
    for cup in [obj for obj in bpy.context.scene.objects if obj.name.startswith('Door cup flange')]:
        for part in list(cup.children):
            bpy.data.objects.remove(part, do_unlink=True)
        panel = next(obj for obj in cup.parent.children if obj.name in {'Oak door', 'Door reference'})
        bore = cylinder('Temporary cup counterbore', .558, .275, 0, recess, cup, sides=72, edge=0)
        bore.rotation_euler.x = -pi / 2
        bore.location.y = -.102
        drill = panel.modifiers.new('Blind 35 mm cup bore, illustrative scale', 'BOOLEAN')
        drill.object = bore
        bpy.context.view_layer.update()
        with bpy.context.temp_override(object=panel):
            bpy.ops.object.modifier_apply(modifier=drill.name)
        bpy.data.objects.remove(bore, do_unlink=True)
        dish = ring('Drawn cup with rolled step', (
            (.40, -.215), (.48, -.215), (.55, -.165), (.586, -.065), (.602, .005),
            (.673, .013), (.690, .038), (.681, .060), (.596, .064), (.534, .047),
            (.510, .013), (.488, -.121), (.449, -.168), (.40, -.173),
        ), steel, cup, sides=96)
        dish.rotation_euler.x = -pi / 2
        render_bevel(dish, .009, segments=2)
        inner = cylinder('Recessed cup floor', .45, .045, 0, steel, cup, sides=64, edge=.008)
        inner.rotation_euler.x = -pi / 2
        inner.location.y = -.195
        for side in (-1, 1):
            x = side * .715
            board('Folded mounting ear', (x, .018, 0), (.385, .074, .495), steel,
                  parent=cup, bevel=.029)
            shoulder = ring('Pressed screw seat', ((.06, 0), (.128, 0), (.146, .018), (.13, .042),
                                                  (.093, .048), (.06, .028)), steel, cup, sides=40)
            shoulder.location = (x, .053, 0)
            shoulder.rotation_euler.x = -pi / 2
            head = cylinder('Mounting screw head', .099, .040, 0, steel, cup, sides=40, edge=.011)
            head.location = (x, .083, 0)
            head.rotation_euler.x = -pi / 2
            for width, height in ((.116, .024), (.025, .108)):
                board('Cross drive recess witness', (x, .104, 0), (width, .006, height), recess,
                      parent=cup, bevel=.002)
    for plate in [obj for obj in bpy.context.scene.objects if obj.name.startswith('Cabinet mounting plate')]:
        x, y, z = plate.location
        for side in (-1, 1):
            board('Splayed mounting base flange', (x-.112, y, z + side*.375), (.088, 1.27, .20),
                  steel, parent=plate.parent, bevel=.021)


def install_cad_heads(record):
    sys.path.insert(0, str(HERE.parents[1]))
    from production_asset import append_parts

    imported = append_parts(record)['mounting_head']
    mesh = imported.data.copy()
    mesh.transform(Matrix.Rotation(-pi / 2, 4, 'X') @ Matrix.Scale(40, 4) @ imported.matrix_world)
    mesh.materials.clear()
    mesh.materials.append(bpy.data.materials['Nickel finish'])
    for part in list(bpy.context.scene.objects):
        if part.name.startswith('Mounting screw head'):
            part.data = mesh
            part.rotation_euler = (0., 0., 0.)
            part.modifiers.clear()
        if part.name.startswith('Cross drive recess witness'):
            bpy.data.objects.remove(part, do_unlink=True)
    bpy.data.objects.remove(imported, do_unlink=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('variant', choices=['before', 'after'])
    parser.add_argument('--fastener-record', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.directory.mkdir(parents=True, exist_ok=True)
    for shot, start in ((0, .6), (1, 5.0)):
        scene, pose, _ = build(shot)
        if args.variant == 'after':
            refine()
            if args.fastener_record:
                install_cad_heads(args.fastener_record)
        scene.render.resolution_percentage = 33
        scene.eevee.taa_render_samples = 6
        scene.render.image_settings.file_format = 'JPEG'
        for index in range(12):
            pose(start + index / 8.)
            scene.render.filepath = str(args.directory / f'{shot}-{index:03d}.jpg')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
