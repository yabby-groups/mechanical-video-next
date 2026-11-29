"""Evaluate contacts on the reconstructed Blender geometry."""
from mathutils import Vector

from episode_mechanics import position, require_range, surface_hit


def extrema(obj, graph, axis):
    evaluated = obj.evaluated_get(graph)
    values = [(evaluated.matrix_world @ Vector(point))[axis] for point in evaluated.bound_box]
    return min(values), max(values)


def gasket(scene, graph):
    seal, rim = (scene.objects[name] for name in ("Gasket", "Box flange"))
    lid = scene.objects["Lid"]
    if seal.parent.parent != lid:
        raise ValueError("The ring must travel with the lid groove")
    lip = surface_hit(rim, graph, (.4,-2.44,2), (0,0,-1)).z

    def sample(graph):
        bottom = surface_hit(seal, graph, (.4,-2.44,.8), (0,0,1)).z
        thickness = extrema(seal,graph,2)[1] - bottom
        require_range("Silicone compression", thickness,.253,.387)
        require_range("Rim cannot enter the ring", bottom-lip,-.001,.60)
        return {"gap":max(0,bottom-lip), "thickness":thickness}
    return sample


def clip_polygon(polygon, axis, edge, sign):
    clipped = []
    for first,second in zip(polygon, [*polygon[1:],polygon[0]], strict=True):
        a,b = sign*(first[axis]-edge),sign*(second[axis]-edge)
        if a >= 0:
            clipped.append(first)
        if (a < 0) != (b < 0):
            clipped.append(first.lerp(second,a/(a-b)))
    return clipped


def swept_clearance(claw, height, outer, inside):
    # Compare the swept hook with the hard rectangular part of the flange.
    overlap = claw
    for axis,edge,sign in ((0,inside,1),(0,outer,-1),(1,height,1),(1,height+.12,-1)):
        if not overlap:
            return
        overlap = clip_polygon(overlap,axis,edge,sign)
    if overlap:
        depth = max(point.y for point in overlap)-height
        require_range("Hook must pass around the lip without penetrating it",depth,-.001,.001)


def hook(scene, graph):
    latch,rim,hinge,lid = (scene.objects[name] for name in ("Latch 1","Box flange","Hinge 1","Lid"))
    if latch.parent != hinge or hinge.parent.parent != lid:
        raise ValueError("The latch pivot must be attached to the lid")
    outside = -extrema(rim,graph,1)[0]
    under = surface_hit(rim,graph,(.4,-2.63,.79),(0,0,1)).z
    profile = [vertex.co.copy() for vertex in latch.data.vertices[:len(latch.data.vertices)//2]]
    tip = min(profile,key=lambda vertex:(-vertex.y,-vertex.z))

    def sample(graph):
        points = [position(latch,graph,p) for p in profile]
        section = [Vector((-point.y,point.z)) for point in points]
        swept_clearance(section,under,outside,outside-.22)
        world_tip = position(latch,graph,tip)
        angle = -hinge.evaluated_get(graph).rotation_euler.x
        reach = outside + world_tip.y
        seat = under - world_tip.z
        if angle < .002:
            require_range("Hook tip overlaps the flange",reach,.135,.145)
            require_range("Hook bears against the underside", seat,-.001,.002)
        return {"angle":angle, "reach":reach, "seat":seat, "locked":float(angle < 1e-7)}
    return sample


def chambers(scene, graph):
    seal = scene.objects["Gasket"]
    if len(seal.data.vertices) != 32:
        raise ValueError("Expected two open cavities in the section")
    check_contact = gasket(scene, graph)

    def sample(graph):
        # Ray-cast the exposed end: two passages are divided by one solid web.
        elevated = position(seal,graph).z
        ring_height = extrema(seal,graph,2)[1] - extrema(seal,graph,2)[0]
        for fraction,solid in ((.29,False),(.48,True),(.69,False)):
            local_world = (-.15,-2.44,elevated-fraction*ring_height)
            evaluated = seal.evaluated_get(graph)
            inverse = evaluated.matrix_world.inverted()
            hit = evaluated.ray_cast(inverse @ Vector(local_world),
                                     inverse.to_3x3() @ Vector((1,0,0)),distance=.25)[0]
            if hit != solid:
                raise ValueError("The cut face must show two tunnels and the dividing web")
        return check_contact(graph)
    return sample


def perimeter(scene, graph):
    seal = scene.objects["Gasket"]
    pivots = [scene.objects[f"Hinge {i}"] for i in range(1,5)]
    if len(seal.data.polygons) != len(seal.data.vertices):
        raise ValueError("Expected a continuous seal profile around the box")
    for i,pivot in enumerate(pivots):
        if len([obj for obj in pivot.children if obj.name.startswith(f"Latch {i+1}.")]) != 2:
            raise ValueError("Each flap has two contact lugs in the full view")
    rim = scene.objects["Box flange"]

    def sample(graph):
        count = 0
        for pivot in pivots:
            angle = -pivot.evaluated_get(graph).rotation_euler.x
            if angle < .002:
                count += 1
        gap = []
        for x,y in ((1,-2.44), (1,2.44), (-3.78,.3),(3.78,.3)):
            box_top = surface_hit(rim,graph,(x,y,2),(0,0,-1)).z
            seal_bottom = surface_hit(seal,graph,(x,y,.7),(0,0,1)).z
            gap.append(seal_bottom-box_top)
        return {"closed":float(count), "gap":max(gap)}
    return sample


def obstruction(scene, graph):
    seal,rim,crumb = (scene.objects[name] for name in ("Gasket", "Box flange", "Debris"))
    marker = scene.objects["Path marker"]
    route = scene.objects["Possible route"]
    lip = surface_hit(rim,graph,(.31,-2.44,2),(0,0,-1)).z

    def sample(graph):
        bottom = surface_hit(seal,graph,(.30,-2.44,.8),(0,0,1)).z
        gap = require_range("Local gap under raised gasket", bottom-lip,-.001,.2)
        showing = not route.evaluated_get(graph).hide_render
        if showing:
            points = route.data.splines[0].points
            for first,last in zip(points,points[1:]):
                # Check the path across the width where the seal meets the lip.
                for k in range(9):
                    x,y,z = first.co.lerp(last.co,k/8)[:3]
                    if -2.52 <= y <= -2.36:
                        shelf = surface_hit(rim,graph,(x,y,2),(0,0,-1)).z
                        underside = surface_hit(seal,graph,(x,y,.8),(0,0,1)).z
                        if not shelf+.01 < z < underside-.01:
                            raise ValueError("Illustrated path is obstructed at the sealing band")
            if not marker.evaluated_get(graph).hide_render:
                distance = (position(marker,graph)-position(crumb,graph)).length
                require_range("Path marker stays beside the solid debris",distance,.12,4)
        return {"gap":gap, "route":float(showing)}
    return sample


RELATIONS = {"gasket":gasket,"hook":hook,"chambers":chambers,
             "perimeter":perimeter,"obstruction":obstruction}
