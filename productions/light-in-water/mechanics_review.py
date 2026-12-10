"""Verify the optical geometry and visible states of the Blender scenes."""
from math import acos, degrees

from episode_mechanics import require_range
from mathutils import Vector


def endpoints(scene, graph, name):
    obj = scene.objects[name].evaluated_get(graph)
    return [Vector((point.co.x, point.co.z)) for point in obj.data.splines[0].points]


def lab(scene, _graph):
    def sample(graph):
        jet = scene.objects["Water falling under gravity"].evaluated_get(graph)
        water = jet.data.bevel_factor_end - jet.data.bevel_factor_start
        card, tray = (float(not scene.objects[name].hide_render)
                      for name in ("Beam stop point", "Lit impact"))
        require_range("Exactly one receiver glows", card + tray, 1, 1)
        require_range("Tray only lights when the jet reaches it", tray * (1 - water), 0, .061)
        require_range("Valve agrees with the jet", jet.data.bevel_factor_start
                      + 1 - jet.data.bevel_factor_end
                      - scene.objects["Valve handle"].rotation_euler.z / 1.57079632679, -.001, .001)
        return dict(water=water, card=card, tray=tray)
    return sample


def interface(scene, _graph):
    def sample(graph):
        start, incident = endpoints(scene, graph, "Incoming ray")
        hit, reflected = endpoints(scene, graph, "Reflected ray")
        incoming = (incident - start).normalized()
        outgoing = (reflected - hit).normalized()
        require_range("Common reflection vertex", (incident - hit).length, 0, .00001)
        require_range("Reflection preserves the tangent", incoming.x - outgoing.x, -.00001, .00001)
        require_range("Reflection reverses the normal", incoming.y + outgoing.y, -.00001, .00001)
        transmitted = not scene.objects["Transmitted ray"].hide_render
        require_range("Transmitted ray visibility", float(transmitted), float(1.333 * incoming.x < 1),
                      float(1.333 * incoming.x < 1))
        if transmitted:
            vertex, exit_point = endpoints(scene, graph, "Transmitted ray")
            require_range("Refraction starts at the same vertex", (vertex - hit).length, 0, .00001)
            require_range("Snell relationship", (exit_point - vertex).normalized().x - 1.333 * incoming.x,
                          -.0001, .0001)
        return dict(incidence=degrees(acos(incoming.y)), transmitted=float(transmitted))
    return sample


def path(scene, _graph):
    def sample(graph):
        rays = [endpoints(scene, graph, f"Water ray {index}") for index in range(3)]
        for (start, hit), (vertex, end) in zip(rays, rays[1:]):
            require_range("Shared ray vertex", (vertex - hit).length, 0, .00001)
            wall = hit.y + .089 * hit.x**2
            require_range("Water interface", abs(wall), .1299, .1301)
            normal = Vector((.178 * hit.x, 1)).normalized()
            if wall < 0:
                normal.negate()
            incoming = (hit - start).normalized()
            outgoing = (end - hit).normalized()
            dot = incoming.dot(normal)
            require_range("Incident angle permits total reflection", degrees(acos(dot)), 48.61, 90)
            require_range("Outgoing ray obeys reflection",
                          (incoming - 2 * dot * normal - outgoing).length, 0, .0001)
        return {f"ray{index}": scene.objects[f"Water ray {index}"].data.bevel_factor_end
                for index in range(3)}
    return sample


def bend(scene, _graph):
    def sample(graph):
        angles = {}
        for label, radius, z in (("gentle", 16, .72), ("tight", 3, -1.40)):
            start, hit = endpoints(scene, graph, f"Bend R{radius} incident")
            vertex, end = endpoints(scene, graph, f"Bend R{radius} outgoing")
            outer = hit - Vector((0, z - radius))
            require_range("Ray reaches outer edge", outer.length, radius + .1199, radius + .1201)
            require_range("Bend endpoints meet", (vertex - hit).length, 0, .00001)
            normal = outer.normalized()
            incoming = (hit - start).normalized()
            outgoing = (end - vertex).normalized()
            dot = incoming.dot(normal)
            angles[label] = degrees(acos(dot))
            if label == "gentle":
                require_range("Gentle bend reflects", (incoming - 2 * dot * normal - outgoing).length, 0, .0001)
            else:
                require_range("Tight bend exits the core", outgoing.dot(normal), 0, 1)
                tangent = Vector((normal.y, -normal.x))
                require_range("Tight bend refraction", 1.48 * incoming.dot(tangent)
                              - 1.46 * outgoing.dot(tangent), -.0001, .0001)
        require_range("Gentle bend above critical angle", angles["gentle"], 80.58, 90)
        require_range("Tight bend below critical angle", angles["tight"], 0, 80.56)
        return dict(angles, escaped=scene.objects["Bend R3 outgoing"].data.bevel_factor_end)
    return sample


RELATIONS = {"lab": lab, "interface": interface, "path": path, "bend": bend}
