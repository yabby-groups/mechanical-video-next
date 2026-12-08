"""Evaluate the authored optical geometry from Blender objects and poses."""
from episode_mechanics import require_range
from mathutils import Vector


def road(scene, _graph):
    camera = scene.camera
    coat = scene.objects["Red molded reflector insert"]
    shader = coat.data.materials[0].node_tree.nodes["Principled BSDF"]

    def sample(graph):
        viewpoint = camera.evaluated_get(graph).location.x
        gain = shader.inputs["Emission Strength"].default_value
        require_range("Diagrammatic brightness stays finite", gain, .10, 4.72)
        require_range("The camera observes from the lamp side", viewpoint, .61, 4.93)
        return {"brightness": gain, "viewpoint": viewpoint}
    return sample


def comparison(scene, _graph):
    incoming = scene.objects["Same incoming ray"]
    mirror_ray = scene.objects["Flat mirror outgoing ray"]
    returned = scene.objects["Corner array return ray"]

    def sample(graph):
        def direction(obj):
            rotation = obj.evaluated_get(graph).rotation_euler
            return (rotation.to_matrix() @ Vector((0, 0, 1))).normalized()

        incident = direction(incoming)
        require_range("Flat reflection follows the fixed mirror normal",
                      (incident.reflect(Vector((0, -1, 0))) - direction(mirror_ray)).length, 0, 1e-5)
        require_range("Returned direction is antiparallel to incident",
                      (incident + direction(returned)).length, 0, 1e-5)
        if not mirror_ray.hide_render and not returned.hide_render:
            raise ValueError("Two comparison modes are visible at the same time")
        return {"mirror": float(scene["use_mirror"]), "return": float(not returned.hide_render)}
    return sample


def array(scene, _graph):
    miniature = [obj for obj in scene.objects if obj.name.startswith("Molded microprism perpendicular")]
    enlarged = [obj for obj in scene.objects if obj.name.startswith("Enlarged element perpendicular")]
    if len(miniature) != 96 or len(enlarged) != 3:
        raise ValueError("Expected the molded array and a single three-face enlargement")
    normals = [obj.data.polygons[0].normal for obj in enlarged]
    for i, normal in enumerate(normals):
        for other in normals[i + 1:]:
            require_range("Enlarged normals are orthogonal", abs(normal.dot(other)), 0, 1e-6)

    def sample(graph):
        return {"width": scene.camera.evaluated_get(graph).data.ortho_scale}
    return sample


def three_reflections(scene, _graph):
    segments = [scene.objects[f"Geometric ray segment {i}"] for i in range(5)]
    planes = [scene.objects[f"Cutaway trihedral perpendicular face {i}"] for i in range(3)]
    directions = [obj.rotation_euler.to_matrix() @ Vector((0, 0, 1)) for obj in segments]
    order = list(scene["reflection_order"])
    if sorted(order) != [0, 1, 2]:
        raise ValueError("Each perpendicular face must be hit once")
    require_range("Output reverses the incoming direction", (directions[0] + directions[-1]).length, 0, 1e-5)
    extents = [(min(v.co.z for v in obj.data.vertices), max(v.co.z for v in obj.data.vertices))
               for obj in segments]

    def sample(graph):
        evaluated = [obj.evaluated_get(graph) for obj in segments]
        for index, face in enumerate(order, start=1):
            incoming, outgoing = evaluated[index:index + 2]
            if incoming.scale.z < 1.0:
                continue
            plane = planes[face]
            normal = plane.data.polygons[0].normal
            hit = incoming.matrix_world @ Vector((0, 0, extents[index][1]))
            next_start = outgoing.matrix_world @ Vector((0, 0, extents[index + 1][0]))
            require_range("Adjacent visible ray segments meet", (next_start - hit).length, 0, 1e-5)
            vertices = [vertex.co for vertex in plane.data.vertices]
            origin, a, b = vertices[0], vertices[1] - vertices[0], vertices[2] - vertices[0]
            delta = hit - origin
            require_range("Hit lies on its visualized reflecting face", abs(delta.dot(normal)), 0, 1e-5)
            u, v = delta.dot(a) / a.length_squared, delta.dot(b) / b.length_squared
            require_range("Hit falls inside the triangle", u, 0, 1)
            require_range("Hit falls inside the triangle", v, 0, 1-u)
            error = (directions[index].reflect(normal) - directions[index + 1]).length
            require_range("Specular law at the hit", error, 0, 1e-5)
        return {"return_length_fraction": evaluated[-1].scale.z}
    return sample


RELATIONS = dict(road=road, comparison=comparison, array=array, three_reflections=three_reflections)
