"""Original EEVEE scenes for the water guide and glass fiber."""
import argparse
import json
from math import asin, cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "blender")]
from cinematic import area, render_settings, studio_world, surface
from optics import JET_HALF_WIDTH, JET_LENGTH, fiber_section, water_height, water_ray


def cylinder(name, start, end, radius, material, vertices=32):
    start, end = Vector(start), Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=(end-start).length,
                                       location=(start+end)/2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = (end-start).to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def block(name, position, dimensions, material, bevel=.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    obj = bpy.context.object
    obj.name, obj.dimensions = name, dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        rounding = obj.modifiers.new("Machined edges", "BEVEL")
        rounding.width, rounding.segments = bevel, 3
        obj.modifiers.new("Corner normals", "WEIGHTED_NORMAL")
    return obj


def curve(name, points, radius, material, *, radial_resolution=3):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth, data.bevel_resolution = radius, radial_resolution
    spline = data.splines.new("POLY")
    spline.points.add(len(points)-1)
    for point, position in zip(spline.points, points):
        point.co = (*position, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def ribbon(name, upper, lower, material):
    vertices = [p for pair in zip(upper, lower) for p in pair]
    faces = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(upper)-1)]
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def glow(name, rgb, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Emission Color'].default_value = (*rgb, 1)
    shader.inputs['Emission Strength'].default_value = strength
    return mat


def ease(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def water_surface():
    material = surface("Water with soft surface ripples", (.025, .22, .29), 0, .14,
                       grain=(4, 19, 19), bump=.004)
    material.surface_render_method = 'BLENDED'
    material.use_backface_culling = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['IOR'].default_value = 1.333
    fresnel = nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.333
    weight = nodes.new('ShaderNodeMapRange')
    weight.inputs['To Min'].default_value = .38
    links.new(fresnel.outputs[0], weight.inputs['Value'])
    mix = nodes.new('ShaderNodeMixShader')
    links.new(weight.outputs[0], mix.inputs[0])
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    links.new(shader.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.get('Material Output').inputs['Surface'])
    return material


def light_spot(name, center, normal, radius, mat):
    bpy.ops.mesh.primitive_plane_add(size=radius * 2, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = Vector(normal).to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    return obj


def spot_material():
    material = bpy.data.materials.new("Amber light on the receiver")
    material.use_nodes = True
    material.surface_render_method = 'BLENDED'
    nodes, links = material.node_tree.nodes, material.node_tree.links
    uv = nodes.new('ShaderNodeTexCoord')
    distance = nodes.new('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    distance.inputs[1].default_value = (.5, .5, 0)
    links.new(uv.outputs['UV'], distance.inputs[0])
    profile = nodes.new('ShaderNodeValToRGB')
    profile.color_ramp.interpolation = 'EASE'
    core, edge = profile.color_ramp.elements
    core.color = (1, 1, 1, 1)
    edge.position, edge.color = .5, (0, 0, 0, 0)
    profile.color_ramp.elements.new(.18).color = (1, .45, .085, .94)
    profile.color_ramp.elements.new(.31).color = (1, .25, .028, .34)
    links.new(distance.outputs['Value'], profile.inputs[0])
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Strength'].default_value = 3.0
    links.new(profile.outputs['Color'], emission.inputs['Color'])
    mix = nodes.new('ShaderNodeMixShader')
    links.new(profile.outputs['Alpha'], mix.inputs[0])
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.get('Material Output').inputs['Surface'])
    return material


def lab(kind, mat):
    water = water_surface()
    spot = spot_material()
    brushed = surface("Brushed stainless steel", (.31, .37, .39), .72, .26,
                      grain=(10, 105, 105), grain_colors=((.19, .24, .26), (.37, .43, .45)))
    card_finish = surface("Matte projection card", (.095, .113, .117), 0, .64)
    stage_floor = surface("Slate studio floor", (.034, .044, .057), .06, .58)
    block("Studio floor", (2.45, 0, -2.98), (120, 120, .18), stage_floor, bevel=0)
    block("Graphite test table", (2.45, .20, -2.75), (8.3, 3.15, .26), mat["table"])
    block("Machined supply pedestal", (-.70, 0, -1.43), (1.04, .80, 2.25), mat["steel"])
    cylinder("Valve union", (-.95, 0, 0), (-.40, 0, 0), .34, mat["gold"])
    cylinder("Brushed nozzle", (-.45, 0, 0), (.012, 0, 0), .23, brushed, 64)
    cylinder("Nozzle aperture", (.014, 0, 0), (.02, 0, 0), .142, mat["black"])
    cylinder("Valve hub", (-.64, 0, .18), (-.64, 0, .73), .105, mat["gold"])
    handle = block("Valve handle", (-.64, 0, .75), (.96,.17,.14), mat["red"])
    block("Far upright", (5.64, .32, -1.38), (.14, .17, 2.72), mat["steel"])
    card = block("Beam stop card", (5.43, 0, 0), (.10, 1.22, 1.02), card_finish, bevel=.031)
    card.rotation_euler.z = .55
    # The incoming horizontal ray strikes the front face at y=z=0.
    normal = (-cos(.55), -sin(.55), 0)
    stop = light_spot("Beam stop point", (5.43 - .054 / cos(.55), 0, 0), normal, .35, spot)
    basin = (4.76, 0, -2.56)
    cylinder("Receiver tray", basin, (4.76,0,-2.39), .82, mat["steel"], 64)
    cylinder("Still water in tray", (4.76,0,-2.38), (4.76,0,-2.34), .73, mat["water"], 96)
    receiver = light_spot("Lit impact", (5.12, 0, -2.327), (0, 0, 1), .355, spot)
    rings = []
    for index in range(3):
        ring = curve("Small impact ripple", [
            (cos(i*pi/32)*.32, sin(i*pi/32)*.32, 0) for i in range(65)
        ], .008, mat["rim"])
        rings.append(ring)
        ring.location = (5.12, 0, -2.32+index*.003)
    # The receiver is below the model boundary. Extend the visual stream to the tray.
    length = 5.13
    jet = curve("Water falling under gravity", [
        (x, 0, water_height(x)) for x in (length*i/96 for i in range(97))
    ], .131, water, radial_resolution=8)
    def pose(seconds):
        transition = 7.35 if kind == "lab" else 1.38
        progress = ease((seconds-transition)/.83)
        flowing = (1-progress) if kind == "lab" else progress
        handle.rotation_euler.z = (1-flowing)*pi/2
        # The effect travels downstream as the valve opens or closes.
        jet.data.bevel_factor_start = (1-flowing) if kind == "lab" else 0.0
        jet.data.bevel_factor_end = 1.0 if kind == "lab" else flowing
        stop.hide_render = flowing > .94
        receiver.hide_render = flowing < .94
        for index, ring in enumerate(rings):
            ring.hide_render = flowing < .94
            radius = .48 + index*.28
            ring.scale = (radius,radius,1)
    return pose


def angle_demo(kind, mat):
    block("Water cross-section", (0,.32,-.94),(6.5,.75,1.88),mat["table"])
    curve("Water-air boundary", [(-3.25,-.09,0),(3.25,-.09,0)], .028, mat["rim"])
    for i in range(-4,5):
        curve("Normal dash", [(0,-.25,i*.31),(0,-.25,i*.31+.17)],.013,mat["gold"])

    def ray(name, color):
        return curve(name, [(0,-.23,0),(1,-.23,0)], .027, mat[color])

    incident = ray("Incoming ray", "beam")
    refracted = ray("Transmitted ray", "beam")
    reflected = ray("Reflected ray", "dim")

    def orient(obj, start, end):
        for point, co in zip(obj.data.splines[0].points, (start,end)):
            point.co = (*co, 1)

    def pose(seconds):
        start = 2.9 if kind == "critical" else 8.0
        change = 5.4 if kind == "critical" else 2.3
        maximum = 61 if kind == "critical" else 43
        angle = radians(28 + (maximum-28)*ease((seconds-start)/change))
        x,z = sin(angle),cos(angle)
        orient(incident, (-1.88*x,-.23,-1.88*z), (0,-.23,0))
        orient(reflected, (0,-.23,0), (1.88*x,-.23,-1.88*z))
        sx = 1.333*x
        refracted.hide_render = sx >= 1
        if sx < 1:
            orient(refracted, (0,-.23,0), (2.10*sx,-.23,2.1*(1-sx*sx)**.5))
        reflected.data.materials[0] = mat["beam" if sx >= 1 else "dim"]
    return pose


def sheet(name, upper, lower, mat):
    ribbon(name, [(x,.02,z) for x,z in upper], [(x,.02,z) for x,z in lower], mat["water"])
    for edge in (upper,lower):
        curve("Section boundary", [(x,-.12,z) for x,z in edge], .024, mat["rim"])


def path_slide(mat):
    samples = [(JET_LENGTH*i/100, water_height(JET_LENGTH*i/100)) for i in range(101)]
    sheet("Idealized longitudinal water section",
          [(x,z+JET_HALF_WIDTH) for x,z in samples],
          [(x,z-JET_HALF_WIDTH) for x,z in samples], mat)
    points, _ = water_ray()
    lines = [curve(f"Water ray {index}", [(x,-.17,z) for x,z in pair], .032, mat["beam"])
             for index,pair in enumerate(zip(points,points[1:]))]
    def pose(seconds):
        for index, obj in enumerate(lines):
            obj.data.bevel_factor_end = ease((seconds - index*1.56 - 2.0)/1.56)
    return pose


def fiber(mat):
    cable_end = -1.28
    jacket = surface("Matte cable jacket", (.031, .038, .045), 0, .43, grain=(35, 35, 35))
    cladding = surface("Polished cladding", (.10, .34, .43), .13, .16)
    cylinder("Outer jacket", (-3.6,0,0),(cable_end,0,0),.66,jacket,96)
    cylinder("Glass cladding", (-3.5,0,0),(3.05,0,0),.44,cladding,96)
    cylinder("Core exposed for illustration", (2.61,0,0),(3.65,0,0),.18,mat["gold"],96)
    cylinder("Polished glass face", (3.65,0,0),(3.666,0,0),.18,mat["beam"],96)
    return lambda _: None


def bends(mat):
    emerging = []
    for offset, radius in ((.72,16.0),(-1.40,3.0)):
        w = .12
        wall = lambda x, side: ((radius+side*w)**2-x*x)**.5-radius+offset
        extent = 2.77 if radius > 3 else 1.79
        samples = [extent*i/96 for i in range(97)]
        sheet("Core in a glass bend", [(x,wall(x,1)) for x in samples],
              [(x,wall(x,-1)) for x in samples], mat)
        x, angle = fiber_section(radius,w)
        ray = curve(f"Bend R{radius:g} incident", [(0,-.20,offset),(x,-.20,offset)], .026, mat["beam"])
        # The tight-bend ray refracts into the cladding. Segment lengths are illustrative.
        # In the gentle bend, reflect the unit ray about the local outer normal.
        if radius > 3:
            phi = radians(2*(90-angle))
            end = (x+.76*cos(phi),-.20,offset-.76*sin(phi))
        else:
            normal_angle = radians(90-angle)
            transmitted = asin(1.48/1.46*sin(radians(angle)))
            phi = pi/2-normal_angle-transmitted
            end = (x+.75*cos(phi),-.20,offset+.75*sin(phi))
        onward = curve(f"Bend R{radius:g} outgoing", [(x,-.20,offset),end],.026,
                       mat["beam" if radius>3 else "dim"])
        emerging.extend([ray,onward])
    def pose(seconds):
        for onset, obj in zip((.55,1.35,2.45,3.35), emerging):
            obj.data.bevel_factor_end = ease((seconds-onset)/.80)
    return pose


def build(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene["observation"] = kind
    style = dict(table=((.035,.079,.094),.42,.33),steel=((.31,.40,.44),.68,.24),
                 gold=((.74,.37,.10),.65,.26),black=((.035,.049,.053),.22,.31),
                 red=((.44,.05,.025),.32,.28),water=((.043,.37,.51),.32,.18))
    mat = {key:surface(key,*values) for key,values in style.items()}
    mat.update(beam=glow("Warm amber tracer", (1,.42,.055), 4),
               dim=glow("Amber reflected or scattered light", (.96,.46,.08), 1.3),
               rim=glow("Cyan highlight", (.12,.67,.87), .36))
    render_settings(scene, 'BLENDER_EEVEE', 1920,1080,8)
    studio_world(scene, (.022, .030, .043), .6)
    stages = {
        "lab": ((3.05,-10.7,3.13),(2.29,0,-.98),8.30,lambda:lab(kind,mat)),
        "return": ((3.65,-10.8,2.54),(2.29,0,-.98),8.30,lambda:lab(kind,mat)),
        "interface": ((.02,-11,2.0),(0,0,.21),7.4,lambda:angle_demo(kind,mat)),
        "critical": ((.01,-12,1.53),(0,0,.27),6.4,lambda:angle_demo(kind,mat)),
        "path": ((2.47,-10,1.34),(2.40,0,-.64),6.55,lambda:path_slide(mat)),
        "fiber": ((7.4,-9.8,3.73),(.03,0,0),7.65,lambda:fiber(mat)),
        "bend": ((1.32,-11,.33),(1.32,0,-.76),5.85,lambda:bends(mat)),
    }
    location,target,scale,scenery = stages[kind]
    movement = scenery()
    area(scene,"Softbox", (1,-4,6),(1,0,0),1450,(6,4),(.91,.96,1))
    area(scene,"Turquoise edge", (3,5,4),(1,0,0),2200,(6,2),(.52,.81,1))
    area(scene,"Amber bounce",(-4,-3,2),(0,0,0),500,(3,2),(1,.82,.66))
    data = bpy.data.cameras.new("Camera")
    data.type, data.ortho_scale = "ORTHO", scale
    obj = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(obj)
    scene.camera = obj

    def pose(seconds):
        movement(seconds)
        intervals = {"fiber": (4.1,8.4), "path": (2.0,6.2)}
        first,last = intervals.get(kind, (0,0))
        lift = ease((seconds-first)/(last-first)) if intervals.get(kind) else 0
        obj.location = Vector(location) + Vector((.17,-.13,.15))*lift
        obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
        data.ortho_scale = scale*(1-(.09 if kind == "fiber" else .023)*lift)
    return scene, pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    kind = ("lab","interface","critical","path","fiber","bend","return")[args.shot]
    scene, pose = build(kind)
    if check := globals().get("check_mechanics"):
        if check(scene, pose, count, lambda _: {}, model=lambda _: None):
            return
    scene.render.resolution_percentage = 45 if args.preview else 100
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    rendered = {}
    intervals = ((221,247),(240,309),(87,249),(60,202),(123,252),(16,125),(41,67))
    for frame in range(0,count,4 if args.preview else 1):
        out = folder/f"{frame:05d}.jpg"
        first,last = intervals[args.shot]
        source = min(max(frame, first), last)
        if not out.exists():
            if source in rendered:
                out.hardlink_to(rendered[source])
            else:
                pose(source/30)
                scene.render.filepath = str(out)
                bpy.ops.render.render(write_still=True)
        rendered[source] = out


if __name__ == "__main__":
    main()
