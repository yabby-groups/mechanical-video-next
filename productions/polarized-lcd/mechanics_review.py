"""Check the depicted axes, projection and brightness against the optical model."""
from math import cos, pi

import bpy
from episode_mechanics import require_range
from mathutils import Vector


def curve_points(scene, graph, name):
    obj = scene.objects[name].evaluated_get(graph)
    return [Vector(point.co[:3]) for point in obj.data.splines[0].points]


def emission(material):
    return bpy.data.materials[material].node_tree.nodes[
        "Principled BSDF"].inputs["Emission Strength"].default_value


def instrument(scene, _graph):
    def measure(graph):
        obj = scene.objects["Eyewear rotation about readout"].evaluated_get(graph)
        angle = obj.rotation_euler.y
        require_range("Lens rotates about the fixed readout", angle, -.00001, pi/2+.00001)
        output = (emission("LCD characters")-.008)/2.40
        require_range("Readout follows cos squared", output-cos(angle)**2, -.0001, .0001)
        return dict(relative_light=output)
    return measure


def field(scene, _graph):
    def measure(graph):
        start, end = curve_points(scene, graph, "Local field")
        first, last = curve_points(scene, graph, "Propagation")
        require_range("Electric field is transverse", (end-start).dot((last-first).normalized()),
                      -.00001, .00001)
        return dict(field_z=end.z-start.z)
    return measure


def layers(scene, _graph):
    names = ("Backlight", "Rear polarizer", "Liquid-crystal panel", "Front polarizer")

    def measure(graph):
        axis = [scene.objects[name].evaluated_get(graph).location.x for name in names]
        for back, front in zip(axis, axis[1:]):
            require_range("Layers follow the direction of light", front-back, .20, .49)
        start, end = curve_points(scene, graph, "LCD output axis")
        require_range("The output-axis glyph is past the front film", start.x-axis[-1], .88, .90)
        require_range("Output electric field does not point along propagation", end.x-start.x,
                      -.0001, .0001)
        return dict(layer_span=axis[-1]-axis[0])
    return measure


def projection(scene, _graph):
    def measure(graph):
        start, end = curve_points(scene, graph, "Incoming E field")
        axis0, axis1 = curve_points(scene, graph, "Polarizer axis")
        p0, p1 = curve_points(scene, graph, "Transmitted E field")
        incoming = end-start
        axis = (axis1-axis0).normalized()
        expected = incoming.dot(axis)*axis
        require_range("The transmitted arrow is the vector projection", (p1-p0-expected).length,
                      0, .0001)
        intensity = (emission("Transmitted intensity")-.012)/2.65
        require_range("Intensity follows squared amplitude", intensity-(expected.length/incoming.length)**2,
                      -.0001, .0001)
        return dict(projected=(p1-p0).length, relative_light=intensity)
    return measure


def water(scene, _graph):
    def measure(graph):
        start, end = curve_points(scene, graph, "Vertical analyzer")
        require_range("Analyzer remains vertical", end.x-start.x, -.00001, .00001)
        start, end = curve_points(scene, graph, "Glare polarization component")
        require_range("Glare component depicted is horizontal", end.z-start.z, -.00001, .00001)
        return dict(glare=emission("Variable reflected glare"))
    return measure


RELATIONS = dict(instrument=instrument, field=field, layers=layers, projection=projection, water=water)
