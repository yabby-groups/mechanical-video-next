"""Close views of a small bundle and the same zip tie before and after seating."""

from math import cos, pi, sin
import bpy
from mathutils import Vector
from cinematic import area, studio_world, surface


def eased(frame, lo, hi):
    t = min(1, max(0, (frame - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def box(name, center, size, material, bevel=.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    modifier = obj.modifiers.new("Molded edge", "BEVEL")
    modifier.width, modifier.segments = bevel, 3
    obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj


def cable(name, material, section, radius, phase):
    shape = bpy.data.curves.new(name, "CURVE")
    shape.dimensions = "3D"
    shape.resolution_u = 14
    shape.bevel_depth, shape.bevel_resolution = radius, 5
    s = shape.splines.new("BEZIER")
    s.bezier_points.add(6)
    for point, y in zip(s.bezier_points, range(-6, 7, 2)):
        point.co = (section[0] + .05*y*sin(.65*y+phase), y, section[1] + .09*sin(.70*y+phase))
        point.handle_left_type = point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, shape)
    bpy.context.collection.objects.link(obj)
    shape.materials.append(material)
    return obj


def loop_points(tightness):
    # The permanent root leaves the lower right corner. The free end approaches
    # the passage from the left and exits on the right.
    spare = 1 - tightness
    points = [(.30, .87), (.49+.18*spare, .66), (.53+.31*spare, .44),
              (.52+.37*spare, .25), (.42+.23*spare, .10), (.28, .058-.09*spare),
              (-.13, .07-.12*spare), (-.36, .081-.08*spare), (-.51-.24*spare, .19),
              (-.55-.33*spare, .34), (-.51-.29*spare, .49), (-.41-.30*spare, .63),
              (-.30-.23*spare, .77), (-.34-.12*spare, .97), (-.32, 1.09), (.35, 1.09)]
    values = [Vector(p) for p in points]
    result = [values[0]]
    for i, (a, b) in enumerate(zip(values, values[1:])):
        prev = values[max(0, i-1)]
        after = values[min(len(values)-1, i+2)]
        for step in range(1, 7):
            t = step/6
            result.append((2*a + (-prev+b)*t + (2*prev-5*a+4*b-after)*t*t
                           + (-prev+3*a-3*b+after)*t*t*t)*.5)
    # Keep the strap flat and fully supported while it is inside the passage.
    for index in range(len(result)-6, len(result)):
        result[index].y = 1.09
    return result


def ribbon_points(tightness):
    points = loop_points(tightness)
    for index, point in enumerate(points):
        tangent = (points[min(len(points)-1, index+1)] - points[max(0, index-1)]).normalized()
        nx, nz = -tangent.y*.027, tangent.x*.027
        yield from [(point.x+nx, -.188, point.y+nz), (point.x+nx, .188, point.y+nz),
                    (point.x-nx, .188, point.y-nz), (point.x-nx, -.188, point.y-nz)]


def ribbon(material):
    verts = list(ribbon_points(0))
    faces = [(0, 3, 2, 1), tuple(range(len(verts)-4, len(verts)))]
    for i in range(0, len(verts)-4, 4):
        for j in range(4):
            k = (j+1) % 4
            faces.append((i+j, i+k, i+4+k, i+4+j))
    mesh = bpy.data.meshes.new("Nylon loop")
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new("Nylon loop and molded root", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    modifier = obj.modifiers.new("Rounded ribbon edges", "BEVEL")
    modifier.width, modifier.segments = .015, 2
    obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj


def gloved_tip(name, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
    tip = bpy.context.object
    tip.name = name
    tip.scale = (1.12, .20, .13)
    tip.data.materials.append(material)
    for polygon in tip.data.polygons:
        polygon.use_smooth = True
    return tip


def build(cues, *, closing):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    studio_world(scene, (.11, .18, .26), .55)
    polymer = surface("Blue nylon", (.025, .21, .34), 0, .32, grain=(110, 110, 110), bump=.013)
    cut = surface("Nylon ridges", (.027, .26, .41), 0, .35)
    bench = surface("Slate worktop", (.035, .060, .073), 0, .54, grain=(54, 54, 54), bump=.025)
    glove = surface("Work glove", (.027, .039, .051), 0, .58, grain=(90, 90, 90), bump=.028)
    box("Worktop", (0, 0, -.45), (200, 200, .4), bench)

    wires = []
    sections = [(-.34, .29), (.29, .27), (-.03, .61)]
    for i, (color, section) in enumerate(zip([(.15,.19,.22), (.67,.25,.043), (.52,.59,.54)], sections)):
        jacket = surface("Wire jacket " + str(i), color, 0, .32)
        wires.append(cable("Insulated lead " + str(i), jacket, section, .19, i*2.1))

    for name, center, size in [
        ("Lock head top", (0, 0, 1.225), (.68,.57,.20)),
        ("Lock head base", (0, 0, .846), (.68,.57,.22)),
        ("Near channel wall", (0,-.249,1.045), (.68,.072,.27)),
        ("Far channel wall", (0,.249,1.045), (.68,.072,.27)),
    ]:
        box(name, center, size, polymer, .035)
    band = ribbon(polymer)
    tail = box("Threaded free end", (1.05,0,1.09), (2.8,.376,.054), polymer, .024)
    for i in range(24):
        tooth = box("Tail ridge", (-1.22+.105*i,0,.029), (.046,.27,.012), cut, .004)
        tooth.parent = tail
    fingers = [] if closing else [gloved_tip("Index fingertip", glove), gloved_tip("Thumb tip", glove)]

    look = Vector((.45, 0, .63))
    area(scene, "Long workshop key", (-2,-3,6), look, 760, (5.2,3.3), (1,.91,.78))
    area(scene, "Nylon rim", (1.4,3,4.6), look, 550, (3.4,1.9), (.64,.81,1))
    area(scene, "Worktop fill", (3,-4,2.5), look, 245, (3,2))
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    scene.camera = camera

    def pose(frame):
        tight = 1 if closing else eased(frame, *cues["pull"])
        release = 1 if closing else eased(frame, *cues["release"])
        move = eased(frame, *cues["out_camera" if closing else "in_camera"])
        tail.location.x = 1.05 + .52*tight - .028*release
        for vertex, point in zip(band.data.vertices, ribbon_points(tight), strict=True):
            vertex.co = point
        band.data.update()
        for index, wire in enumerate(wires):
            wire.location.x = (-.16 if index == 0 else .12 if index == 1 else 0)*(1-tight)
        for i, tip in enumerate(fingers):
            tip.location = (tail.location.x+1.86+1.30*release, -.06, 1.09+(-1)**i*(.14+.32*release))
        camera.location = Vector((4.10-.7*move, -7.2, 4.35+.18*move))
        camera.data.ortho_scale = (4.9-.34*move) if closing else (5.35-.66*move)
        target = Vector((.75 if closing else .85, 0, .79))
        camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
        return tight, release, move

    return scene, pose
