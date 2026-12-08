"""Check the evaluated wheel hierarchy, tread rings and rolling ratios."""
from math import cos, sin

from episode_mechanics import position, require_range
from mathutils import Vector

HALF_GAUGE = 1.08


def profile(wheel, side):
    radii = {}
    for x, y, z in (vertex.co for vertex in wheel.data.vertices):
        lateral = round(HALF_GAUGE - side*y, 4)
        radii[lateral] = max(radii.get(lateral, 0), (x*x+z*z)**.5)
    return radii[-.27], radii[.28]


def rolling(scene, _graph):
    mount = scene.objects["Hero"]
    axle = scene.objects["Common rotation Hero"]
    shaft = scene.objects["Single steel axle"]
    wheels = (scene.objects["Outer wheel"], scene.objects["Inner wheel"])
    if axle.parent != mount or any(part.parent != axle for part in (shaft, *wheels)):
        raise ValueError("Both wheels and shaft must share one rotating parent")
    if any(part.location.length > .00001 for part in (shaft, *wheels)):
        raise ValueError("Wheels must remain coaxial")
    profiles = [profile(wheel, side) for wheel, side in zip(wheels, (-1,1))]
    kind = scene["observation"]

    def sample(graph):
        theta = mount.evaluated_get(graph).rotation_euler.z
        turn = axle.evaluated_get(graph).rotation_euler.y
        centre = position(mount, graph)
        radius = 3.7 if kind == "tight" else 8.
        neutral = Vector((radius*sin(theta),radius*(1-cos(theta)),centre.z))
        inward = Vector((-sin(theta),cos(theta),0))
        shift = (neutral-centre).dot(inward)
        outer, inner = (small+(large-small)*((.27-side*shift)/.55)
                        for (small,large),side in zip(profiles,(-1,1)))
        require_range("Opposite tread changes balance", outer+inner, 1.1999, 1.2001)
        require_range("Tread positions remain within the model", shift, -.00002, .246)
        ratio_error = outer/inner - (radius+HALF_GAUGE)/(radius-HALF_GAUGE)
        if kind in {"train","distance","return"}:
            require_range("Ratio matches the rail path lengths", ratio_error, -.001,.001)
        elif kind == "flat":
            require_range("Flat tread radii match despite different path lengths", outer-inner, -.0001,.0001)
        elif kind == "tight":
            require_range("Limited tread shift leaves a radius deficit", ratio_error, -.48,-.36)
        if kind in {"shift","tight","return"}:
            for side in (-1,1):
                marker = position(scene.objects[f"Contact pointer {side}"],graph)
                expected = neutral + inward*side*HALF_GAUGE
                require_range("Contact pointer tracks its rail", (marker.xy-expected.xy).length, 0,.0001)
        return dict(shift=shift, outer=outer, inner=inner, turn=turn, theta=theta)

    return sample


RELATIONS = {"rolling": rolling}
