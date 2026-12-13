"""Check the authored cut using its Blender meshes and evaluated transforms."""
from math import atan2, hypot, pi, remainder, tau

from episode_mechanics import position, require_range


def vertex(obj, graph, index):
    evaluated = obj.evaluated_get(graph)
    return evaluated.matrix_world @ obj.data.vertices[index].co


def helix(scene, graph):
    axis = scene.objects["Inclined mixer axis"]
    blades = [scene.objects[f"Helical blade {index}"] for index in (1, 2)]
    inverse = axis.matrix_world.inverted()

    def angle(point):
        return atan2(-point.y, point.z)

    # The base mesh retains the paired root and tip vertices before thickness.
    root0, root1 = (blades[0].data.vertices[i].co for i in (0, 2))
    pitch = remainder(angle(root1) - angle(root0), tau) / (root1.x - root0.x)
    require_range("Right-handed sweep along the inclined axis", pitch, 1.45, 1.47)

    shell_names = ("Rotating steel drum", "Forward drum exterior", "Sectioned far side of drum")
    shells = [scene.objects[name] for name in shell_names if name in scene.objects]
    profile = sorted({(round(v.co.x, 5), round(hypot(v.co.y, v.co.z), 5))
                      for shell in shells for v in shell.data.vertices})

    for index in range(0, len(blades[0].data.vertices), 10):
        root, opposed = (blade.data.vertices[index].co for blade in blades)
        intervals = [(a, b) for a, b in zip(profile, profile[1:]) if a[0] <= root.x <= b[0]]
        if not intervals:
            raise ValueError("A blade root lies outside the drum profile")
        (x0, r0), (x1, r1) = intervals[0]
        radius = r0 + (root.x - x0) * (r1 - r0) / (x1 - x0)
        require_range("Blade root meets steel shell", hypot(root.y, root.z) - radius, 0, .013)
        require_range("Twin roots oppose each other", hypot(root.y + opposed.y, root.z + opposed.z), 0, .0001)

    previous = None

    def sample(graph):
        nonlocal previous
        roots = [inverse @ vertex(blade, graph, 0) for blade in blades]
        require_range("Blade roots remain diametrically opposite",
                      hypot(roots[0].y + roots[1].y, roots[0].z + roots[1].z), 0, .0001)
        orientation = angle(roots[0])
        speed = 0. if previous is None else remainder(orientation - previous, tau) * 60
        previous = orientation
        return {"speed": speed, "sweep": -speed / pitch}

    return sample


def lift(scene, graph):
    axis = scene.objects["Inclined mixer axis"]
    grains = [obj for obj in scene.objects if obj.name.startswith("Representative lifted concrete")]
    inverse = axis.matrix_world.inverted()

    def sample(graph):
        points = [inverse @ position(obj, graph) for obj in grains]
        representative = points[0]
        require_range("Tracers remain inside the drum", max(p.z for p in points), -1.38, .10)
        return {"height": representative.z, "axial": representative.x}

    return sample


def discharge(scene, graph):
    chute = scene.objects["Fixed receiving chute"]
    stream = scene.objects["Continuous wet concrete stream"]
    form = scene.objects["Form base"]
    base = position(form, graph)
    fixed = chute.matrix_world.copy()
    start, end = (vertex(chute, graph, i) for i in (6, 19))

    def sample(graph):
        evaluated = chute.evaluated_get(graph)
        require_range("Receiving chute remains fixed",
                      max(abs(value - saved) for row, old in zip(evaluated.matrix_world, fixed)
                          for value, saved in zip(row, old)), 0, .0001)
        mesh = stream.evaluated_get(graph).data
        positions = [sum((v.co for v in mesh.vertices[offset:offset + 12]), mesh.vertices[0].co * 0) / 12
                     for offset in (0, 432, 864)]
        mouth, middle, last = positions
        channel = start.lerp(end, (middle.x - start.x) / (end.x - start.x))
        require_range("Stream follows the center of the fixed chute", abs(middle.y - channel.y), 0, .09)
        require_range("Stream rides above the trough floor", middle.z - channel.z, .075, .145)
        require_range("The final fall meets the form width", abs(last.y - base.y), 0, .60)
        require_range("The final fall meets the form length", abs(last.x - base.x), 0, .70)
        require_range("Stream leaves a raised opening before falling", mouth.z - start.z, .10, 1.0)
        return {"fall": mouth.z - last.z}

    return sample


RELATIONS = {"helix": helix, "lift": lift, "discharge": discharge}
