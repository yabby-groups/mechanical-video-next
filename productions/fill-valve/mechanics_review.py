"""Check the cutaway interfaces using the actual evaluated Blender objects."""
from mathutils import Vector

from episode_mechanics import position, require_range


def exterior(scene, graph):
    cup = scene.objects["Float cup"]
    stem = scene.objects["Adjustment stem"]
    lever = scene.objects["Cap lever"]
    water = scene.objects.get("Near edge of water surface")

    def sample(graph):
        a = position(cup, graph)
        b = position(stem, graph)
        require_range("Cup and adjustment stem travel together", b.z-a.z, -.0001, .0001)
        mesh = lever.evaluated_get(graph)
        pivot = mesh.matrix_world @ Vector((0, 0, -.5))
        tip = mesh.matrix_world @ Vector((0, 0, .5))
        require_range("Cover lever rotates about its fixed pivot", (pivot-a).x, .469, .471)
        require_range("Lever retains its connection to adjustment stem", tip.z-b.z, 2.34, 2.38)
        return {"cup": a.z, "water": position(water, graph).z if water else 0}

    return sample


def service(scene, graph):
    cover = scene.objects["Removable valve cover"]
    seal = scene.objects["242 rubber seal"]

    def sample(graph):
        cover_lift = position(cover, graph).z
        seal_lift = position(seal, graph).z
        require_range("Cover moves up to uncover the seal", cover_lift-seal_lift, -.001, 1.54)
        return {"cover": cover_lift, "seal": seal_lift}

    return sample


def hydraulics(scene, graph):
    diaphragm = scene.objects["Flexible diaphragm with clamped rim"]
    seat = scene.objects["Body and valve seat"]
    plug = scene.objects["Pilot sealing element"]
    lip = scene.objects["Opening lip"]
    pivot = scene.objects["Fixed lever pivot"]
    main = scene.objects["Main discharge to tank"]
    discharge = scene.objects["Pilot discharge"]

    def section_levels(obj, graph, radius):
        evaluated = obj.evaluated_get(graph)
        return [v.co.z for v in evaluated.data.vertices
                if radius[0] <= v.co.xy.length <= radius[1]]

    def sample(graph):
        contact_z = min(section_levels(diaphragm, graph, (.40, .46)))
        seat_z = max(section_levels(seat, graph, (.32, .67)))
        require_range("Outer rim remains clamped", max(section_levels(diaphragm, graph, (1.27,1.29))),5.989,5.991)
        require_range("Lift stays within the drawn valve", contact_z-seat_z, -.0001,.281)
        vent_z = max(section_levels(lip, graph, (.05,.18)))
        # The lower end of the sealing element is tracked relative to the seated transport.
        plug_bottom = position(plug, graph).z - .034
        require_range("Pilot sealing element stays within its travel", plug_bottom-6.316,-.0001,.166)
        require_range("Fixed lever axis above pilot aperture", position(pivot, graph).z-vent_z,.32,.34)
        return {"lift": contact_z-seat_z, "pilot": plug_bottom-6.316,
                "main": float(not main.hide_render), "vent": float(not discharge.hide_render)}

    return sample


RELATIONS = {"exterior": exterior, "service": service, "hydraulics": hydraulics}
