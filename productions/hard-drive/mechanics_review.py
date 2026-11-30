"""Measure the reconstructed relationships in evaluated Blender geometry."""
from mathutils import Vector

from episode_mechanics import position, require_range, surface_hit


def drive(scene, graph):
    rotor = scene.objects["Actuator"]
    spindle = scene.objects["Spindle"]
    axle = scene.objects["Actuator axle"]
    first_head = scene.objects["Head 1"]
    heads = [scene.objects[f"Head {i}"] for i in range(1,5)]
    platters = [scene.objects[f"Platter {i}"] for i in range(1,3)]
    coil = scene.objects["Voice coil winding"]
    magnet = scene.objects["Fixed lower magnet yoke"]

    def sample(graph):
        hub = position(spindle,graph)
        tip = position(first_head,graph)
        pivot = position(rotor,graph)
        delta = tip-pivot
        radius = (tip.xy-hub.xy).length
        require_range("Head keeps its lever length",delta.xy.length,3.86,3.88)
        require_range("Slider travels within the disk annulus",radius,.71,3.82)
        require_range("Pivot and spindle are distinct", (hub.xy-pivot.xy).length,4.79,4.84)
        require_range("Actuator stays on its bearing axis",
                      (pivot.xy-position(axle,graph).xy).length,0,.0001)
        coil_matrix = coil.evaluated_get(graph).matrix_world
        require_range("Coil moves on actuator axis",
                      (coil_matrix.translation-pivot).length,0,.0001)
        require_range("Fixed yoke rests on chassis below the coil",
                      position(magnet,graph).z,-.001,.001)
        gaps = []
        # Cast from each slider toward the corresponding disk surface.
        for index,(head,platter) in enumerate(zip(heads,[platters[1],platters[1],platters[0],platters[0]],strict=True)):
            center = position(head,graph)
            normal = Vector((0,0,-1 if index%2==0 else 1))
            mesh = head.evaluated_get(graph)
            edge_z = (min if index%2==0 else max)((mesh.matrix_world@v.co).z
                                                for v in mesh.data.vertices)
            disk = surface_hit(platter,graph,center,normal)
            gap = (disk.z-edge_z)*normal.z
            require_range(f"Slider {index+1} clears its own recording surface",gap,-.0001,.51)
            gaps.append(gap)
        return {"radius":radius,"disk":spindle.evaluated_get(graph).rotation_euler.z,
                "angle":rotor.evaluated_get(graph).rotation_euler.z,"gap":gaps[0]}

    return sample


def servo(scene, graph):
    centerline = scene.objects["Target track centerline"]
    head = scene.objects["Diagram head"]

    def sample(graph):
        offset = position(head,graph).y-position(centerline,graph).y
        return {"offset":require_range("Feedback diagram approaches the target",offset,-.001,.961)}

    return sample


def air(scene, graph):
    head = scene.objects["Head at slider's trailing edge"]
    disk = scene.objects["Magnified disk coating"]

    def sample(graph):
        low = min((head.evaluated_get(graph).matrix_world @ vertex.co).z for vertex in head.data.vertices)
        top = surface_hit(disk,graph,position(head,graph),(0,0,-1)).z
        return {"gap":require_range("Enlarged head remains off the running disk",low-top,.34,.36)}

    return sample


RELATIONS = {"drive":drive, "servo":servo, "air":air}
