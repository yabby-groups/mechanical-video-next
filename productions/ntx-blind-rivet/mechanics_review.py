"""Source-reviewed axial relations for the illustrated NTX setting sequence."""

import bpy


def setting(scene, depsgraph):
    sleeve = bpy.data.objects['Aluminium rivet sleeve']
    tip = bpy.data.objects['Mandrel head retained']
    tip_mesh = tip.data.vertices
    local_top = max(vertex.co.z for vertex in tip_mesh)
    shapes = sleeve.data.shape_keys.key_blocks
    blank, loaded = [min(vertex.co.z for vertex in shapes[name].data)
                     for name in ('Loaded', 'Blind head formed')]

    def sample(graph):
        deform = shapes['Blind head formed'].value
        end = (1 - deform) * blank + deform * loaded
        upper = tip.evaluated_get(graph).matrix_world.translation.z + local_top
        gap = end - upper
        if abs(gap) > 1e-5:
            raise ValueError(f'Mandrel cap loses illustrated sleeve contact: {gap}')
        return {'flange_tip': upper, 'sleeve_upset': deform}

    return sample


RELATIONS = {'setting': setting}
