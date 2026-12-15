"""Editable original teaching models for a North American freight consist.

All lengths use a consistent arbitrary unit, with railhead at z=0 and the
long axis along X.  Models represent common visual features, not one specific
prototype.  Braking valve and moving brake gear are handled by the scene.
"""

import math

import bpy


_MESHES = {}


def _material(name, color, metallic=0.0, roughness=0.55, emission=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        mat.use_nodes = True
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*color, 1)
        node.inputs["Metallic"].default_value = metallic
        node.inputs["Roughness"].default_value = roughness
        node.inputs["Emission Color"].default_value = (*color, 1)
        node.inputs["Emission Strength"].default_value = emission
    return mat


def palette():
    return {
        "orange": _material("Rail - faded orange", (.57, .18, .045), .28, .53),
        "orange_dark": _material("Rail - oxide stripe", (.31, .065, .025), .3, .58),
        "cream": _material("Rail - pale lining", (.78, .67, .46), .15, .55),
        "window": _material("Rail - cab glass", (.045, .11, .14), .32, .22),
        "dark": _material("Rail - graphite metal", (.052, .065, .068), .62, .48),
        "wheel": _material("Rail - wheel steel", (.11, .12, .115), .78, .34),
        "steel": _material("Rail - rail polished steel", (.32, .35, .34), .75, .33),
        "rust": _material("Rail - rusty steel", (.30, .15, .085), .48, .70),
        "brass": _material("Rail - hose fitting brass", (.50, .33, .12), .7, .4),
        "box": _material("Rail - red oxide wagon", (.35, .13, .075), .3, .62),
        "hopper": _material("Rail - dusty olive wagon", (.27, .29, .23), .28, .65),
        "shoe": _material("Rail - brake shoe", (.32, .20, .12), .48, .58),
        "hose": _material("Rail - black air hose", (.028, .034, .03), .03, .78),
        "lamp": _material("Rail - headlight", (1.0, .78, .40), .08, .3, 2.2),
        "timber": _material("Rail - sleepers", (.19, .14, .105), .05, .91),
        "ballast": _material("Rail - ballast", (.25, .24, .22), 0, .95),
        "earth": _material("Rail - earth", (.30, .31, .235), 0, .96),
    }


def group(name, parent=None, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = location
    return obj


def _mesh(name, vertices, faces, key):
    mesh = _MESHES.get(key)
    if mesh is None or mesh.name not in bpy.data.meshes:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        _MESHES[key] = mesh
    return mesh


def _object(name, mesh, mat, parent, location):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = location
    if not obj.data.materials:
        obj.data.materials.append(mat)
    return obj


def box(name, size, location, mat, parent=None):
    x, y, z = (v / 2 for v in size)
    verts = [(-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z),
             (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z)]
    faces = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5),
             (2,3,7,6), (3,0,4,7)]
    key = ("box", *size, mat.name)
    return _object(name, _mesh(name, verts, faces, key), mat, parent, location)


def cylinder(name, radius, length, location, mat, parent=None, axis="Y", sides=20):
    vertices = []
    for z in (-length / 2, length / 2):
        for i in range(sides):
            angle = 2 * math.pi * i / sides
            vertices.append((radius * math.cos(angle), radius * math.sin(angle), z))
    faces = [tuple(reversed(range(sides))), tuple(range(sides, sides * 2))]
    faces.extend((i, (i+1) % sides, (i+1) % sides + sides, i+sides)
                 for i in range(sides))
    key = ("cylinder", radius, length, sides, mat.name)
    obj = _object(name, _mesh(name, vertices, faces, key), mat, parent, location)
    if axis == "Y":
        obj.rotation_euler.x = math.pi / 2
    elif axis == "X":
        obj.rotation_euler.y = math.pi / 2
    for face in obj.data.polygons[2:]:
        face.use_smooth = True
    return obj


def _hose(name, parent, sign, mat):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 8
    data.bevel_depth = .045
    data.bevel_resolution = 2
    curve = data.splines.new("BEZIER")
    curve.bezier_points.add(2)
    for point, pos in zip(curve.bezier_points,
                          [(sign*5.05, -.52, .67), (sign*5.36, -.52, .41),
                           (sign*5.68, -.52, .54)]):
        point.co = pos
        point.handle_left_type = point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat)
    return obj


def _running_gear(root, prefix, mat, axle_centers, wheel_radius=.48):
    wheels, shoes = [], []
    for truck_index, truck_x in enumerate(axle_centers):
        box(f"{prefix} truck {truck_index}", (2.3, 2.0, .30),
            (truck_x, 0, .54), mat["dark"], root)
        for axle_offset in (-.71, .71):
            axle_x = truck_x + axle_offset
            cylinder(f"{prefix} axle", .11, 2.04, (axle_x, 0, wheel_radius),
                     mat["steel"], root)
            for side in (-1, 1):
                # A separate wheel pivot makes its natural roll easy to keyframe.
                pivot = group(f"{prefix} wheel pivot", root,
                              (axle_x, side * .91, wheel_radius))
                cylinder(f"{prefix} wheel", wheel_radius, .18, (0, 0, 0),
                         mat["wheel"], pivot)
                cylinder(f"{prefix} wheel hub", .12, .22, (0, 0, 0),
                         mat["steel"], pivot)
                wheels.append(pivot)
                shoe = box(f"{prefix} brake shoe", (.18, .17, .42),
                           (axle_x + wheel_radius + .09, side*.91, wheel_radius),
                           mat["shoe"], root)
                shoes.append(shoe)
        for side in (-1, 1):
            box(f"{prefix} truck side", (2.3, .17, .42),
                (truck_x, side*1.02, .58), mat["dark"], root)
    return wheels, shoes


def _ends(root, name, mat):
    couplers, hoses = [], []
    for sign in (-1, 1):
        coupler = group(f"{name} {'front' if sign > 0 else 'rear'} coupler", root,
                        (sign * 5.28, 0, .79))
        # Mirrored jaws run beside one another. They remain engaged while the
        # coupled cars use .20 units of illustrated slack. These are teaching
        # silhouettes, not dimensioned or operational knuckle castings.
        box(f"{name} coupler shank", (.47, .18, .22),
            (sign*.025, sign*.10, 0), mat["dark"], coupler)
        outline = [(.09, .01), (.09, .22), (.16, .27), (.47, .27),
                   (.61, .18), (.61, .01)]
        vertices = [(sign*x, sign*y, z) for z in (-.14, .14) for x, y in outline]
        faces = [tuple(reversed(range(6))), tuple(range(6, 12))]
        faces.extend((i, (i+1) % 6, (i+1) % 6 + 6, i+6) for i in range(6))
        head = _mesh("knuckle teaching shape", vertices, faces,
                     ("knuckle", sign, mat["rust"].name))
        _object(f"{name} coupler knuckle", head, mat["rust"], coupler, (0, 0, 0))
        cylinder(f"{name} knuckle pin", .055, .31, (sign*.15, sign*.20, 0),
                 mat["steel"], coupler, axis="Z", sides=12)
        couplers.append(coupler)
        hoses.append(_hose(f"{name} air hose", root, sign, mat["hose"]))
        cylinder(f"{name} hose brass gland", .072, .075,
                 (sign*5.635, -.52, .54), mat["brass"], root, axis="X", sides=12)
        cylinder(f"{name} hose rubber end", .062, .055,
                 (sign*5.683, -.52, .54), mat["hose"], root, axis="X", sides=12)
    return couplers, hoses


def hopper(name, x=0, brake=True, material=None):
    """Make a stylized freight hopper, returning animateable named components."""
    mat = palette()
    root = group(name, location=(x, 0, 0))
    box(f"{name} frame", (10.05, 2.25, .25), (0, 0, 1.18), mat["dark"], root)
    body_mat = material or mat["hopper"]
    # The four sloped walls join a narrower bottom into an open-top hopper body.
    verts = [(-4.6,-1.12,1.37), (4.6,-1.12,1.37), (4.6,1.12,1.37),
             (-4.6,1.12,1.37), (-4.90,-1.35,3.65), (4.90,-1.35,3.65),
             (4.90,1.35,3.65), (-4.90,1.35,3.65)]
    faces = [(0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7), (0,3,2,1)]
    body = _object(f"{name} hopper shell", _mesh("hopper shell", verts, faces,
                   ("hopper shell", body_mat.name)), body_mat, root, (0, 0, 0))
    for side in (-1, 1):
        for xrib in (-4.25, -3.0, -1.75, -.5, .75, 2.0, 3.25, 4.5):
            rib = box(f"{name} stiffening rib", (.10, .10, 2.33),
                      (xrib, side*1.255, 2.50), mat["dark"], root)
            rib.rotation_euler.x = side * -.10
        box(f"{name} upper rim", (9.98, .12, .12),
            (0, side*1.36, 3.67), mat["dark"], root)
    for end in (-1, 1):
        box(f"{name} end rim", (.12, 2.8, .12),
            (end*4.96, 0, 3.67), mat["dark"], root)
        for step in range(5):
            box(f"{name} ladder rung", (.08, .68, .055),
                (end*5.0, -.45, 1.55 + step*.4), mat["cream"], root)
    wheels, shoes = _running_gear(root, name, mat, (-3.35, 3.35))
    couplers, hoses = _ends(root, name, mat)
    reservoir = cylinder(f"{name} auxiliary reservoir", .24, 1.65,
                         (.6, -.61, .92), mat["dark"], root, axis="X")
    pipe = box(f"{name} brake pipe", (10.7, .075, .075), (0, -.52, .63),
               mat["hose"], root)
    return {"root": root, "body": body, "wheels": wheels,
            "shoes": shoes if brake else [], "couplers": couplers,
            "hoses": hoses, "reservoir": reservoir, "brake_pipe": pipe}


def locomotive(name="Locomotive", x=0):
    """Make a diesel-electric-style locomotive facing +X."""
    mat = palette()
    root = group(name, location=(x, 0, 0))
    box(f"{name} chassis", (10.05, 2.52, .32), (0, 0, 1.18), mat["dark"], root)
    box(f"{name} long hood", (5.9, 1.95, 1.75), (-1.65, 0, 2.19), mat["orange"], root)
    box(f"{name} long hood roof", (5.95, 2.02, .16), (-1.65, 0, 3.13), mat["dark"], root)
    box(f"{name} cab", (2.1, 2.25, 2.0), (2.12, 0, 2.31), mat["orange"], root)
    box(f"{name} cab roof", (2.26, 2.40, .16), (2.12, 0, 3.38), mat["dark"], root)
    box(f"{name} short nose", (1.85, 1.85, 1.20), (4.03, 0, 1.94), mat["orange"], root)
    for side in (-1, 1):
        box(f"{name} cab side window", (1.25, .035, .61),
            (2.16, side*1.14, 2.74), mat["window"], root)
        box(f"{name} side stripe", (9.45, .045, .16),
            (-.03, side*1.17, 1.57), mat["cream"], root)
        for vent in range(9):
            box(f"{name} cooling vent", (.13, .055, .65),
                (-3.75 + vent*.35, side*1.0, 2.45), mat["dark"], root)
        box(f"{name} walkway railing", (8.65, .065, .065),
            (0, side*1.27, 2.17), mat["cream"], root)
        for post in (-4.0, -2.0, 0, 2.0, 4.0):
            box(f"{name} railing post", (.055, .055, .58),
                (post, side*1.27, 1.90), mat["cream"], root)
    for side in (-1, 1):
        box(f"{name} windshield", (.035, .78, .56),
            (3.18, side*.44, 2.76), mat["window"], root)
    for z in (2.05, 2.32):
        cylinder(f"{name} headlight", .13, .06, (4.98, 0, z), mat["lamp"], root, axis="X")
    wheels, shoes = _running_gear(root, name, mat, (-3.15, 3.15))
    couplers, hoses = _ends(root, name, mat)
    return {"root": root, "wheels": wheels, "shoes": shoes,
            "couplers": couplers, "hoses": hoses}


def consist(count=5, origin=0, spacing=11.4):
    """Return ordered cars, with the locomotive at the +X end."""
    cars = [locomotive(x=origin)]
    mat = palette()
    for i in range(count):
        cars.append(hopper(f"Freight {i+1}", x=origin - (i+1)*spacing,
                           material=mat["hopper"] if i % 2 == 0 else mat["box"]))
    return cars


def track(length=100, center=0):
    """Build twin rails, sleepers and a simple neutral terrain backdrop."""
    mat = palette()
    root = group("Railway and terrain", location=(center, 0, 0))
    box("Terrain", (length, 30, .15), (0, 0, -.48), mat["earth"], root)
    box("Ballast bed", (length, 3.9, .22), (0, 0, -.31), mat["ballast"], root)
    for y in (-.91, .91):
        box("Rail web", (length, .11, .24), (0, y, -.12), mat["rust"], root)
        box("Rail head", (length, .15, .075), (0, y, -.025), mat["steel"], root)
    for index in range(int(length / .8) + 1):
        box("Rail sleeper", (.18, 2.7, .15),
            (-length / 2 + index * .8, 0, -.20), mat["timber"], root)
    return root
