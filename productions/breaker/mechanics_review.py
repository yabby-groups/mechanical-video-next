"""Independently sample the visible inputs, common latch and contact faces."""
from mathutils import Vector
from episode_mechanics import position, require_range


def point_cloud(obj, graph):
    evaluated = obj.evaluated_get(graph)
    return [evaluated.matrix_world @ vertex.co for vertex in evaluated.data.vertices]


def mechanism(scene, graph):
    arm = scene.objects["Moving contact pivot"]
    latch = scene.objects["Trip lever"]
    plunger = scene.objects["Plunger"]
    fixed = scene.objects["Fixed contact face"]
    moving = scene.objects["Moving contact face"]
    spring = scene.objects["Opening spring"]
    layers = [scene.objects[f"Metal layer {index}"] for index in range(2)]
    long_arc = scene.objects["Contact gap arc"]
    plates = [obj for obj in scene.objects if obj.name.startswith("Arc splitter plate")]
    arc_segments = [obj for obj in scene.objects if obj.name.startswith("Arc segment")]

    def sample(depsgraph):
        fixed_face = position(fixed, depsgraph, (0,0,.06))
        moving_face = position(moving, depsgraph, (0,0,-.06))
        gap = (moving_face-fixed_face).length
        clear = min(point.z for point in point_cloud(moving,depsgraph)) - fixed_face.z
        require_range("Moving contact cannot cross below the fixed contact",
                      clear, -.001, 1.1)
        require_range("Fixed contact and its pivot keep their installed positions",
                      (fixed_face-Vector((.28,-.36,-.74))).length,0,.00001)
        first, second = (point_cloud(layer,depsgraph) for layer in layers)
        for offset in (0,40,84):
            require_range("The two layers share a bonded interface",
                          (first[offset+1]-second[offset]).length,0,.00001)
        require_range("Bimetal fixed end stays attached", abs(first[0].x-.793),0,.00001)
        press = position(plunger,depsgraph)
        require_range("Iron core translates along the coil axis",
                      (Vector((0,press.y,press.z))-Vector((0,-.37,.43))).length,0,.00001)
        arc = int(not long_arc.hide_render) + 2*int(any(not obj.hide_render for obj in arc_segments))
        hooks = spring.data.splines[0].points
        spring_length = (hooks[-1].co.xyz - hooks[0].co.xyz).length
        require_range("Spring stays on its rotating eye",
                      (hooks[-1].co.xyz-position(arm,depsgraph,(-.33,-.18,.16))).length,0,.00001)
        if gap > .80:
            require_range("Spring contracts after trip",spring_length,.46,.51)
        if gap < .001:
            require_range("Spring is extended with the contacts closed",spring_length,.65,.68)
        if arc:
            require_range("The visible arc follows mechanical separation",gap, .001,1.1)
        for arc_segment, upper, lower in zip(arc_segments,plates,plates[1:]):
            if not arc_segment.hide_render:
                first_z=arc_segment.data.splines[0].points[0].co.z
                final_z=arc_segment.data.splines[0].points[-1].co.z
                require_range("Short arc starts at an upper separator face",first_z-(upper.location.z-.026),-.004,.004)
                require_range("Short arc ends at a lower separator face",final_z-(lower.location.z+.026),-.004,.004)
        return dict(gap=gap,bend=.793-first[84].x,plunger=press.x+1.24,
                    latch=-latch.rotation_euler.y,arm=-arm.rotation_euler.y,arc=arc,
                    trip=int(gap >= .15),spring=spring_length)

    return sample


RELATIONS = {"mechanism": mechanism}
