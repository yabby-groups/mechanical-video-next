"""Reference-driven Blender surfaces and observation around an installed mechanism."""

from math import cos, sin, tau

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view


def loft(name, stations, material, *, parent=None, sides=48, source):
    """Build a closed, smooth surface from measured or illustrative X sections.

    Each station gives X, center Y/Z, half width and lower/upper heights.
    The asymmetric ellipse keeps the silhouette and the cross-section editable.
    """
    if (len(stations) < 2 or sides < 8 or not source.strip()
            or any(width <= 0 or lower <= 0 or upper <= 0
                   for _, _, _, width, lower, upper in stations)
            or any(a[0] >= b[0] for a, b in zip(stations, stations[1:]))):
        raise ValueError('Loft sections need increasing X, positive radii and a reference')
    vertices = []
    for x, y, z, width, lower, upper in stations:
        for index in range(sides):
            angle = tau * index / sides
            height = sin(angle)
            vertices.append((x, y + width * cos(angle),
                             z + (upper if height >= 0 else lower) * height))
    faces = [tuple(reversed(range(sides)))]
    for station in range(len(stations) - 1):
        first = station * sides
        for index in range(sides):
            a = first + index
            b = first + (index + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces.append(tuple(range(len(vertices) - sides, len(vertices))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    mesh.materials.append(material)
    obj['visual_reference'] = source
    for face in mesh.polygons[1:-1]:
        face.use_smooth = True
    return obj


def observe(camera, anchor, direction, distance, lens, *, screen=(.5, .5)):
    """Aim at a world point and place it at a chosen normalized picture position.

    Use the same physical point and screen position on adjacent cameras when the
    discovery continues through a cut. Screen Y is measured from the bottom.
    """
    if distance <= 0 or lens <= 0 or any(not 0 < value < 1 for value in screen):
        raise ValueError('A perspective view needs positive optics and an on-screen anchor')
    outward = Vector(direction)
    if not outward.length:
        raise ValueError('Observation direction cannot be zero')
    anchor = Vector(anchor)
    outward.normalize()
    camera.data.type = 'PERSP'
    camera.data.lens = lens
    camera.location = anchor + outward * distance
    camera.rotation_euler = (-outward).to_track_quat('-Z', 'Y').to_euler()
    camera.data.shift_x = 0
    camera.data.shift_y = 0
    bpy.context.view_layer.update()
    origin = world_to_camera_view(bpy.context.scene, camera, anchor)
    # Shift Y is expressed in the same sensor units as shift X. Measure the
    # actual projection so portrait and non-square-pixel scenes work as well.
    camera.data.shift_x = camera.data.shift_y = .1
    offset = world_to_camera_view(bpy.context.scene, camera, anchor)
    camera.data.shift_x = .1 * (screen[0] - origin.x) / (offset.x - origin.x)
    camera.data.shift_y = .1 * (screen[1] - origin.y) / (offset.y - origin.y)


def rail_pose(obj, assembled, clearance, amount):
    """Pose a part on an authored removal axis, with a reversible source clock."""
    if not 0 <= amount <= 1:
        raise ValueError('Removal progress must stay within the assembled and clear poses')
    obj.location = Vector(assembled).lerp(Vector(clearance), amount)
