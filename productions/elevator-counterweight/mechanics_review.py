"""Measure the evaluated rig used for the rendered elevator shots."""

from math import atan2, pi

from episode_mechanics import position, require_range


def close(label, value, expected):
    require_range(label, value, expected - .00002, expected + .00002)


def shaft(scene, graph):
    car = scene.objects["Car frame"]
    weight = scene.objects["Counterweight frame"]
    wheel = scene.objects["Traction sheave"]
    rim = scene.objects["Sheave rim"]
    start = position(car, graph).z
    # Some shots enter partway through the journey. Use both the local
    # start pose and accumulated sheave rotation to recover zero travel.
    start -= wheel.rotation_euler.y * (rim.dimensions.x / 2 + .016)
    ropes = sorted(obj.name for obj in scene.objects if obj.name.startswith("Vertical wire rope"))
    car_ends = sorted(obj.name for obj in car.children if obj.name.startswith("Car rope termination"))
    weight_ends = sorted(obj.name for obj in weight.children if obj.name.startswith("Weight rope termination"))
    axle = position(wheel, graph)
    radius = rim.dimensions.x / 2 + .016
    reference_sum = position(car, graph).z + position(weight, graph).z
    index = scene.objects["Sheave index mark"]
    marker = scene.objects["Paint mark on one rope"]

    def sample(graph):
        car_z = position(car, graph).z
        weight_z = position(weight, graph).z
        travel = car_z - start
        close("Opposite vertical displacement", car_z + weight_z, reference_sum)
        # Read the marked face in world space across the complete half-turn.
        mark = position(index, graph) - axle
        phase = (atan2(mark.z, -mark.x) - atan2(index.location.z, -index.location.x)) % (2*pi)
        if phase > 2*pi - .00002:
            phase = 0
        close("Index and rope advance together", phase * radius, travel)
        for left_rope, right_rope, left, right in zip(ropes[::2], ropes[1::2], car_ends, weight_ends, strict=True):
            for rope_name, end_name in ((left_rope, left), (right_rope, right)):
                rope = scene.objects[rope_name]
                end = scene.objects[end_name]
                close("Rope meets termination", position(rope,graph,(0,0,-.5)).z,
                      position(end,graph,(0,0,.11)).z)
                close("Rope meets tangent height", position(rope,graph,(0,0,.5)).z, axle.z)
        result = dict(travel=travel, weight=weight_z, sheave=phase)
        if not marker.hide_render:
            point = marker.evaluated_get(graph).data.splines[0].points[7].co
            if point.z < axle.z:
                lane = 0 if point.x < 0 else 2
                close("Paint stays on a vertical strand", abs(point.x), radius)
            else:
                lane = 1
                close("Paint stays in the sheave groove", (point.x**2+(point.z-axle.z)**2)**.5, radius)
            result.update(lane=lane, marker_x=point.x, marker_z=point.z)
        if cabin_arrow := scene.objects.get("Cabin gravity"):
            weight_arrow = scene.objects["Counterweight gravity"]
            cabin_height = abs(min(vertex.co.z for vertex in cabin_arrow.data.vertices))
            weight_height = abs(min(vertex.co.z for vertex in weight_arrow.data.vertices))
            occupied = any(obj.name.startswith("Passenger") for obj in car.children)
            require_range("Load comparison", cabin_height - weight_height,
                          .24 if occupied else -.25, .26 if occupied else -.23)
            result["difference"] = cabin_height - weight_height
        if (sill := scene.objects.get("Landing sill")) and scene.objects.get("Readout 3"):
            left = scene.objects["Car door panel"]
            landing_door = scene.objects["Landing door"]
            opened = -(left.evaluated_get(graph).location.x + .375)
            floor = scene.objects["Cabin floor"]
            deck = position(floor,graph,(0,0,.0375)).z
            # The third-floor sill moves as part of the editorial reveal.
            if opened > .00002:
                close("Car level at door opening", deck, position(sill,graph,(0,0,.0135)).z)
                close("Car and landing doors open together",
                      -(landing_door.evaluated_get(graph).location.x + 1.14 + .385)/.76, opened/.69)
            result["opening"] = opened
        return result

    return sample


def seesaw(scene, _graph):
    left = scene.objects["Left rider"]
    right = scene.objects["Right rider"]
    seats = [scene.objects[name] for name in ("Seat", "Seat.001")]
    close("Seat arms are the same length", abs(seats[0].location.x), seats[1].location.x)
    return lambda graph: dict(tilt=position(left,graph).z-position(right,graph).z)


RELATIONS = dict(opposed=shaft, traction=shaft, empty=shaft, loaded=shaft, lever=seesaw, arrival=shaft)
