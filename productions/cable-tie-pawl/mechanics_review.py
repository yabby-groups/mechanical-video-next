"""Measure the pawl lift and marked tooth's clearance in the cutaway mesh."""


def lock(scene, graph):
    def vertices(name):
        obj = scene.objects[name].evaluated_get(graph)
        return [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]

    pawl_name = "Integral flexure and its two locking faces"
    face_x = max(point.x for point in vertices(pawl_name) if point.z < .65)
    neutral = min(point.z for point in vertices(pawl_name) if abs(point.x - face_x) < .0001)

    def sample(graph):
        pawl_face = [point for point in vertices(pawl_name) if abs(point.x - face_x) < .0001]
        marker = vertices("Mark on the tooth that stops the pullback")
        marker_x = min(point.x for point in marker)
        strap_face = [
            point for point in vertices("Strap and teeth")
            if marker_x - .09 < point.x < marker_x - .03 and point.z >= 0
        ]
        low, high = min(point.z for point in pawl_face), max(point.z for point in pawl_face)
        return {
            "lift": low - neutral,
            "gap": strap_face[0].x - face_x,
            "overlap": min(high, max(point.z for point in strap_face)) - low,
        }

    return sample


RELATIONS = {"lock": lock}
