"""Check evaluated geometry in the water-hammer teaching animation."""
from episode_mechanics import position, require_range


def bounds_z(obj, graph):
    evaluated = obj.evaluated_get(graph)
    heights = [(evaluated.matrix_world @ vertex.co).z for vertex in evaluated.data.vertices]
    return min(heights), max(heights)


def pipe_wave(scene, _graph):
    gate = scene.objects["Valve closing gate"]
    front = scene.objects["Pressure front"]
    pipe = scene.objects["Copper pipe section"]

    def inspect(graph):
        gate_z = position(gate, graph).z
        front_x = position(front, graph).x
        require_range("Gate travel", gate_z, 1.6099, 2.0501)
        require_range("Front stays within pipe", front_x, -2.781, 3.021)
        require_range("Pipe fixed", position(pipe, graph).x, -.0001, .0001)
        return {"gate_z": gate_z, "front_x": front_x, "front_visible": not front.hide_render}

    return inspect


def laundry(scene, _graph):
    pipe = scene.objects["Wall feed copper"]

    def inspect(graph):
        displacement = position(pipe, graph).x
        require_range("Wall pipe vibration", displacement, -.019, .019)
        return {"pipe_shudder": displacement}

    return inspect


def piston(scene, _graph):
    moving = scene.objects["Floating piston"]
    water = scene.objects["Water beneath piston"]
    air = scene.objects["Sealed air above piston"]
    body = scene.objects["Piston body"]
    side_inlet = scene.objects["Side inlet"]

    def inspect(graph):
        center = position(moving, graph).z
        lower, upper = bounds_z(body, graph)
        water_bottom, water_top = bounds_z(water, graph)
        air_bottom, air_top = bounds_z(air, graph)
        require_range("Piston inside housing", center, 1.7199, 2.2701)
        require_range("Water below piston", lower-water_top, .019, .021)
        require_range("Air above piston", air_bottom-upper, .019, .021)
        require_range("Fixed air chamber ceiling", air_top, 3.879, 3.881)
        require_range("Side inlet below piston", center-position(side_inlet, graph).z, 1.49, 2.06)
        return {"piston_z": center, "water_top": water_top,
                "air_bottom": air_bottom, "air_height": air_top-air_bottom,
                "water_bottom": water_bottom}

    return inspect


def bend(scene, _graph):
    copper = scene.objects["Copper elbow"]
    front = scene.objects["Elbow pressure front"]

    def inspect(graph):
        elbow_z = position(copper, graph).z
        pulse = position(front, graph)
        require_range("Displacement near wall supports", elbow_z, -.04, .04)
        require_range("Pressure front follows the horizontal or rising pipe", pulse.x, -2.201, 3.101)
        if pulse.z > 1.3001:
            require_range("The rising front follows the elbow axis", pulse.x, -2.201, -2.199)
        return {"elbow_z": elbow_z, "front_x": pulse.x, "front_z": pulse.z}

    return inspect


RELATIONS = {"laundry": laundry, "pipe_wave": pipe_wave, "bend": bend, "piston": piston}
