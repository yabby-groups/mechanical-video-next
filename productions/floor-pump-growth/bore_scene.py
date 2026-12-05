"""Compare two bore areas under equal stroke and equal pressure difference."""
from math import pi
from pathlib import Path
import runpy

import bpy

base = runpy.run_path(Path(__file__).resolve().parents[1] / 'floor-pump/scene.py')
block, cylinder, ring, group = (base[k] for k in ('block', 'cylinder', 'ring', 'group'))


def build(_index):
    scene, _, _ = base['build'](0)
    root = scene.objects['Pump']
    for child in list(root.children_recursive)[::-1]:
        bpy.data.objects.remove(child, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)

    blue = bpy.data.materials['blue']
    graphite = bpy.data.materials['dark']
    metal = bpy.data.materials['silver']
    gasket = bpy.data.materials['orange']
    air = bpy.data.materials['air']
    air.surface_render_method = 'DITHERED'
    air.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .32
    camera = scene.camera
    aim = base['Vector']((0, 0, 3.42))
    camera.location = aim + base['Vector']((2.6, -20, 6.0))
    camera.rotation_euler = (aim - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.ortho_scale = 13.8

    models = []
    for label, center, radius in (('Narrow', -2.48, .60), ('Wide', 2.48, .90)):
        root = group(label, (center, 0, 0), None)
        radius_outer = radius + .09
        ring(label + ' barrel', ((radius,.62), (radius_outer,.62), (radius_outer,4.85), (radius,4.85)),
             blue, root, end=pi, sides=56)
        block(label + ' foot', (0, 0, .30), (2.60, 1.80, .35), graphite, root, edge=.10)
        cylinder(label + ' bottom', radius_outer, .25, .50, metal, root, edge=.045)
        piston = cylinder(label + ' piston', radius, .21, 0, metal, root, edge=.012)
        seal = cylinder(label + ' seal', radius, .075, 0, gasket, root, edge=.008)
        rod = cylinder(label + ' rod', .105, 1.30, 0, metal, root, edge=.023)
        cap = block(label + ' handle', (0,0,0), (2.03,.39,.21), graphite, root, edge=.07)
        # Half-disc fills the visible portion of the swept volume in the cutaway.
        swept = ring(label + ' swept air', ((.02,0), (radius-.035,0),
                                            (radius-.035,1), (.02,1)), air, root, end=pi, sides=56)
        swept.rotation_euler.z = pi
        anchor = group(label + ' force', (0, -.95, 0), root)
        scale = radius**2 / .60**2
        force_length = .43 * scale
        stem = cylinder(label + ' force shaft', .061, force_length, force_length / 2, gasket, anchor)
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=.17, radius2=0, depth=.24)
        head = bpy.context.object
        head.name = label + ' force tip'
        head.parent = anchor
        head.location = (0, 0, force_length + .11)
        head.data.materials.append(gasket)
        models.append((piston, seal, rod, cap, swept, anchor, stem, head))

    def pose(time):
        progress = base['ease'](time, 1.15, 7.65)
        z = 4.51 - 2.45 * progress
        for piston, seal, rod, cap, swept, anchor, stem, head in models:
            piston.location.z = z
            seal.location.z = z - .118
            rod.location.z = z + .70
            cap.location.z = z + 1.41
            swept.scale.z = max(.001, 2.45 * progress)
            swept.location.z = z - .21
            anchor.location.z = z + .58
            stem.hide_render = head.hide_render = time < 1.15

    return scene, pose, lambda graph: {
        'bore_stroke': 4.51 - models[0][0].evaluated_get(graph).matrix_world.translation.z,
    }


if __name__ == '__main__':
    runner = base['main']
    runner.__globals__['build'] = build
    if 'check_mechanics' in globals():
        runner.__globals__['check_mechanics'] = check_mechanics
    runner()
