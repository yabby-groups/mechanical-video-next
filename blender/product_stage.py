"""Scale-aware product lighting for authored Blender and Blueprint shots."""

import bpy
from mathutils import Vector

from cinematic import area, finish, studio_world


STAGES = {
    'workbench': {
        'ground': ('wood', (.18, .093, .044)),
        'world': ((.36, .29, .23), .45),
        'lights': {
            'Window': ((-2.5, -3, 4), (5.6, 3.5), 970, (1, .88, .73)),
            'Bench bounce': ((0, -4, 1.5), (5, 3), 460, (.80, .88, 1)),
            'Edge reflection': ((1.8, 2, 3), (1.2, 5), 680, (.83, .94, 1)),
        },
    },
    'inspection': {
        'ground': ('coated_metal', (.025, .065, .074)),
        'world': ((.25, .35, .40), .62),
        'lights': {
            'Long reflection': ((-2, -2, 4), (5.7, 1.15), 1240, (.92, .96, 1)),
            'Contact fill': ((0, -4, 2.0), (3.8, 3), 710, (1, .91, .78)),
            'Machined edge': ((1.8, 2, 2.8), (.75, 5.2), 880, (.74, .90, 1)),
        },
    },
    'experiment': {
        'ground': ('coated_metal', (.10, .12, .20)),
        'world': ((.28, .30, .42), .5),
        'lights': {
            'Comparison key': ((0, -1, 4.0), (6, 5), 1360, (.89, .94, 1)),
            'Comparison bounce': ((0, 2.8, 2), (6, 3), 620, (1, .88, .76)),
            'Cross reflection': ((-2, -2, 4), (1.2, 4.2), 700, (.82, .88, 1)),
        },
    },
}


def product_stage(scene, style, center, scale, *, floor=None):
    """Light a product around an authored center, using a quarter-width scale.

    Floors are presentation geometry. Set their height from the actual context.
    Existing scene lamps can be retained alongside this rig by the caller.
    """
    if style not in STAGES or scale <= 0:
        raise ValueError('Choose a product stage and a positive framing scale')
    stage = STAGES[style]
    center = Vector(center)
    studio_world(scene, *stage['world'])
    for name, (position, dimensions, power, color) in stage['lights'].items():
        area(scene, name, center + Vector(position) * scale, center, power * scale ** 2,
             tuple(size * scale for size in dimensions), color)
    if floor is not None:
        size = 45 * scale
        mesh = bpy.data.meshes.new('Product stage floor')
        mesh.from_pydata([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)],
                         (), [(0, 1, 2, 3)])
        mesh.update()
        obj = bpy.data.objects.new('Product stage floor', mesh)
        scene.collection.objects.link(obj)
        obj.location = (center.x, center.y, floor)
        family, color = stage['ground']
        mesh.materials.append(finish(style + ' backdrop', family, color=color, roughness=.58,
                                     illustrative=True))
    return style
