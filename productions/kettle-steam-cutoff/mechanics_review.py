"""Observe installed steam passage, evaluated blade deformation and switch contacts."""
from mathutils import Vector
from episode_mechanics import require_range


def near(name, actual, expected, tolerance=.0005):
    require_range(name, actual, expected-tolerance, expected+tolerance)


def polyline(curve):
    spline = curve.data.splines[0]
    return [Vector(point.co[:3]) for point in spline.points]


def duct(scene, graph):
    tube = scene.objects["Steam passage rear wall"]
    route = [point - Vector((0, .072, 0)) for point in polyline(tube)]
    mouth = scene.objects["Lid steam takeoff"]
    sensor = scene.objects["Steam sensor seat"]
    tracer = scene.objects["Steam route leading point"]
    water = scene.objects["Water volume half section"]
    require_range("Steam inlet sits above the waterline", mouth.location.z - max(
        v.co.z for v in water.data.vertices), .75, .95)
    near("Inlet connects to cut steam passage", (mouth.location - route[0]).length, 0)
    near("Passage ends at the thermostat", (sensor.location-route[-1]).length, .05)
    previous = route[0].z

    def sample(depgraph):
        nonlocal previous
        point = tracer.evaluated_get(depgraph).location
        offsets = []
        for start, end in zip(route, route[1:]):
            vector = end-start
            fraction = max(0, min(1, (point-start).dot(vector)/vector.length_squared))
            offsets.append((point-start-vector*fraction).length)
        near("Tracer stays inside the cut steam passage", min(offsets), 0)
        require_range("Flow travels from lid to base", point.z-previous, -.09, .0005)
        previous = point.z
        return {"steam": point.x, "height": point.z}
    return sample


def blade_tip(scene, graph, *, top=False):
    tongue = scene.objects["Free tip of snap tongue"].evaluated_get(graph)
    heights = [(tongue.matrix_world @ v.co).z for v in tongue.data.vertices[:4]]
    return max(heights) if top else sum(heights)/4


def snap(scene, graph):
    rim = scene.objects["Slotted bimetal rim"]
    initial = blade_tip(scene, graph)
    previous = initial

    def sample(depgraph):
        nonlocal previous
        obj = rim.evaluated_get(depgraph)
        lift = blade_tip(scene, depgraph)
        z = obj.data.vertices[6].co.z
        near("Outside mounting rim remains fixed", z, -.025)
        require_range("Tongue travels toward its hot position", lift-previous, -.0005, .08)
        previous = lift
        return {"lift": lift-initial}
    return sample


def contacts(scene, graph):
    pusher = scene.objects["Insulated pushpiece"]
    fixed = scene.objects["Fixed contact pad"]
    moving = scene.objects["Moving contact pad"]
    previous = 0

    def contact_face(pad, direction, depgraph):
        obj = pad.children[0].evaluated_get(depgraph)
        vertices = [direction * (obj.matrix_world @ v.co).z for v in obj.data.vertices]
        return direction * max(vertices)

    def sample(depgraph):
        nonlocal previous
        lift = blade_tip(scene, depgraph, top=True)
        push = pusher.evaluated_get(depgraph)
        underside = min((push.matrix_world @ v.co).z for v in push.data.vertices)
        gap = contact_face(moving, -1, depgraph) - contact_face(fixed, 1, depgraph)
        require_range("Contacts do not overlap or reclose", gap-previous, -.0005, .095)
        require_range("Tongue stays below the pusher face", underside-lift, -.004, .24)
        if gap > .006:
            near("Open contacts require tongue to meet pusher", underside-lift, 0, .003)
        previous = gap
        return {"lift": lift, "gap": gap}
    return sample


def cutoff(scene, graph):
    rocker = scene.objects["Power rocker"]
    lamp = scene.objects["Amber window"]
    state = 0

    def sample(depgraph):
        nonlocal state
        angle = rocker.evaluated_get(depgraph).rotation_euler.y
        off = int(angle < 0)
        near("Switch stays at the correct stop", angle, -.20 if off else .09)
        require_range("Switch latches in the off position", off - state, 0, 1)
        light = lamp.evaluated_get(depgraph).data.materials[0]
        assert light.name == ("unlit lens" if off else "lamp"), "Switch and indicator disagree"
        state = off
        return {"state": off}
    return sample


RELATIONS = {"cutoff": cutoff, "duct": duct, "snap": snap, "contacts": contacts}
