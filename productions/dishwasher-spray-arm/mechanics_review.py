"""Observe evaluated water curves and contact surfaces independently of the poses."""

from mathutils import Vector
from mathutils.bvhtree import BVHTree


def jets(scene, graph):
    arm = scene.objects["Lower spray arm"]
    streams = [
        obj for obj in scene.objects
        if obj.type == "CURVE" and obj.name.startswith("Moving water jet")
        and obj.data.materials[0].name == "Warm cyan drive water"
    ]
    if len(streams) != 2:
        streams = [
            obj for obj in scene.objects
            if obj.type == "CURVE" and obj.name.startswith("Moving water jet")
            and obj.data.bevel_depth > .03
        ]
    if len(streams) != 2:
        raise ValueError("Expected two visible drive-jet curves")

    def sample(graph):
        axle = arm.evaluated_get(graph).matrix_world
        if any(stream.hide_render for stream in streams):
            torques = [0, 0]
            opposition = 0
        else:
            tangents, torques = [], []
            for stream in streams:
                evaluated = stream.evaluated_get(graph)
                points = evaluated.data.splines[0].points
                start, end = (evaluated.matrix_world @ Vector(points[index].co[:3])
                              for index in (0, 1))
                radius = start - axle.translation
                tangent = (end - start).normalized()
                tangents.append(tangent)
                torques.append(-radius.cross(tangent).z)
            opposition = tangents[0].dot(tangents[1])
        return {"axis_x": axle.translation.x, "axis_y": axle.translation.y,
                "first_torque": torques[0], "second_torque": torques[1],
                "opposition": opposition, "angle": arm.rotation_euler.z}

    return sample


def contact(scene, graph):
    arm = scene.objects["Lower spray arm"]
    grip = scene.objects["Handle protruding through the dish basket"]
    shell_names = ("Spray arm gray", "Spray arm joined", "End drive nozzle", "Upward wash nozzle")
    shells = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(shell_names)]

    def mesh(obj, graph):
        evaluated = obj.evaluated_get(graph)
        vertices = [evaluated.matrix_world @ vertex.co for vertex in evaluated.data.vertices]
        polygons = [tuple(face.vertices) for face in evaluated.data.polygons]
        return vertices, polygons

    def sample(graph):
        grip_vertices, grip_faces = mesh(grip, graph)
        grip_tree = BVHTree.FromPolygons(grip_vertices, grip_faces)
        shell_meshes = [mesh(shell, graph) for shell in shells]
        touching = any(grip_tree.overlap(BVHTree.FromPolygons(vertices, faces))
                       for vertices, faces in shell_meshes)
        arm_top = max(vertex.z for vertices, _ in shell_meshes for vertex in vertices)
        return {"contact": int(touching), "angle": arm.rotation_euler.z,
                "vertical_clearance": min(vertex.z for vertex in grip_vertices) - arm_top}

    return sample


RELATIONS = {"jets": jets, "contact": contact}
