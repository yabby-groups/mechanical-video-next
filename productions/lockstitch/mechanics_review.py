"""Read evaluated positions and bounds of the lockstitch reconstruction."""
from episode_mechanics import position, require_range


def stitch_cycle(scene, graph):
    needle = scene.objects['Needle datum']
    eye = scene.objects['Needle eye']
    tip = scene.objects['Hook point']
    shuttle = scene.objects['Horizontal bobbin holder']
    holder = scene.objects['Dark stationary bobbin case']
    dogs = scene.objects['Feed dog carrier']
    swatch = scene.objects['Two-layer workpiece']
    lever = scene.objects['Take-up eye']
    loop = scene.objects['Upper thread flexible loop']

    def motion(depsgraph):
        needle_at = position(needle, depsgraph)
        eye_at = position(eye, depsgraph)
        beak = position(tip, depsgraph)
        case = position(shuttle, depsgraph)
        dog = position(dogs, depsgraph)
        cloth = position(swatch, depsgraph)
        radius = max(vertex.co.xy.length for vertex in holder.data.vertices)
        require_range('Beak runs outside carrier', (beak.xy-case.xy).length-radius, .145, .181)
        require_range('Needle eye on lower needle', eye_at.z-needle_at.z, .284, .286)
        require_range('Needle laterally stationary', abs(needle_at.x) + abs(needle_at.y+.25), 0, .001)
        if dog.z > .032 and cloth.y > .04:
            require_range('Needle clears the cloth when the feed grips it', needle_at.z, .172, 1.02)
        coordinates = [point.co.to_3d() for point in loop.evaluated_get(depsgraph).data.splines[0].points]
        return dict(needle=needle_at.z, beak_gap=(beak-eye_at).length,
                    cage_y=case.y, loop_width=max(p.y for p in coordinates)-min(p.y for p in coordinates),
                    lever=position(lever,depsgraph).z, dog_y=dog.y, dog_z=dog.z, cloth=cloth.y)

    return motion


RELATIONS = {'stitch_cycle': stitch_cycle}
