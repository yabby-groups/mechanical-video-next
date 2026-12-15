"""Native EEVEE photography of an illustrative reverse-flow workshop cyclone."""

import argparse
import importlib.util
import json
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / "blender"), str(HERE), str(HERE.parent)]

import assembly

geometry_spec = importlib.util.spec_from_file_location("cyclone_v1_geometry", HERE.parent / "scene.py")
geometry = importlib.util.module_from_spec(geometry_spec)
geometry_spec.loader.exec_module(geometry)
from cinematic import area, finish, render_settings, studio_world, surface
from observation_path import observation_path


def eased(t):
    t = max(0., min(1., t))
    return t * t * (3 - 2 * t)


def link_mesh(name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def lamp_stage(scene, shop):
    studio_world(scene, (.047, .075, .104), .36)
    area(scene, "Long warm softbox", (-3, -4, 6), (0, 0, 1.4), 1800, (5.0, 2.7), (1, .80, .60))
    area(scene, "Cool edge from rear", (2, 3.2, 4.4), (0, 0, 1.8), 1550, (3.3, 4.8), (.48, .71, 1))
    area(scene, "Bounce", (4, -3.2, 3.0), (0, 0, 1.5), 560, (3.2, 2.1), (.75, .88, 1))
    if shop:
        area(scene, "Over the work surface", (-4, -.2, 4.1), (-4, 0, 1.2), 540, (2.0, 1.0), (1, .77, .46))


def materials():
    palette = {
        "floor": surface("Satin concrete", (.043, .061, .071), .03, .76,
                         grain=(5, 5, 5), bump=.016),
        "plywood": surface("Long grain of the worktop", (.35, .16, .064), 0, .48,
                          grain=(2, 62, 23), grain_colors=((.12, .050, .020), (.49, .265, .104)), bump=.013),
        "plastic": finish("Blue-grey moulded polymer", "abs", color=(.057, .105, .129),
                          roughness=.32, grain_mm=(25, 25, 25), bump_mm=2, illustrative=True),
        "shell": finish("Powder coated cone", "lacquer", color=(.055, .27, .31),
                        roughness=.29, grain_mm=(17, 17, 17), bump_mm=1, illustrative=True),
        "lip": surface("Satin metal at exposed sections", (.40, .52, .53), .53, .31,
                       grain=(4, 100, 19), bump=.019, anisotropy=.28),
        "dark": surface("Corrugated hose rubber", (.024, .032, .036), 0, .36),
        "seal": surface("Rubber seals", (.011, .019, .026), 0, .59),
        "dust": surface("Cut grain on shavings", (.58, .28, .086), 0, .52,
                        grain=(2, 78, 18), grain_colors=((.19, .06, .013), (.72, .391, .137)), bump=.002),
        "fine": surface("Fine wood powder", (.77, .44, .16), 0, .82),
        "paper": finish("Pleated filter media", "paper", color=(.73, .59, .39),
                        grain_mm=(12, 15, 11), bump_mm=2.4, illustrative=True),
    }
    for name, color, power in (
        ("air", (.04, .56, 1), 2.0), ("return", (.15, 1, .64), 1.75),
        ("outer-tracer", (.015, .34, .95), 1.25), ("inner-tracer", (.09, .79, .34), 1.45),
        ("dim-air", (.018, .19, .28), .30), ("dim-return", (.035, .30, .20), .35),
    ):
        material = surface(name, color, 0, .40)
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = power
        palette[name] = material
    return palette


def painted_shape(palette):
    # Use the validated V1 profiles and bore as the dimensions of the teaching
    # model. Bind the material callback only in this Blender process.
    def apply(obj, name):
        obj.data.materials.append(palette[name])
        return obj
    geometry.finish = apply


def chip_patterns(mat):
    variants = []
    for n in range(5):
        vertices, faces = [], []
        for i in range(9):
            t = (i - 4) * .22
            width = .21 + .08 * sin(i * 2.25 + n)
            for y, h in ((-width, 0), (width, 0), (-width, .055), (width, .055)):
                vertices.append((t, y + .10 * sin(2.6 * t + n), (.48 + .09*n) * t*t + h))
            if i:
                j = i * 4
                faces.extend(((j-4, j, j+1, j-3), (j-2, j-1, j+3, j+2),
                              (j-4, j-2, j+2, j), (j-3, j+1, j+3, j-1)))
        faces.extend(((0, 1, 3, 2), (32, 34, 35, 33)))
        mesh = bpy.data.meshes.new(f"Curled shaving profile {n}")
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        mesh.materials.append(mat)
        variants.append(mesh)
    return variants


def powder_meshes(material):
    meshes = []
    for i in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.36)
        obj = bpy.context.object
        mesh = obj.data.copy()
        rng = random.Random(i)
        for vert in mesh.vertices:
            vert.co *= rng.uniform(.52, 1.12)
        mesh.materials.append(material)
        meshes.append(mesh)
        bpy.data.objects.remove(obj, do_unlink=True)
    return meshes


def chip_set(meshes, amount, seed, size):
    randomizer = random.Random(seed)
    result = []
    for i in range(amount):
        chip = bpy.data.objects.new(f"Wood shaving {seed}-{i}", meshes[i % len(meshes)])
        bpy.context.collection.objects.link(chip)
        width = randomizer.uniform(*size)
        chip.scale = (width, width * randomizer.uniform(.55, 1.25), width)
        chip.rotation_euler = (randomizer.uniform(-.5, .5), randomizer.uniform(-.5, .5),
                               randomizer.random() * tau)
        result.append(chip)
    return result


def pile(meshes, count, center, spread, *, seed=12):
    rng = random.Random(seed)
    chips = chip_set(meshes, count, seed, (.043, .125))
    for i, chip in enumerate(chips):
        radius = sqrt(rng.random()) * spread
        cx, cy, cz = center
        theta = rng.random() * tau
        rise = (1-radius/spread) * min(.29, count/420) * rng.random()
        chip.location = (cx + radius*cos(theta), cy + radius*sin(theta), cz + rise + i*.00008)
    return chips


def workshop():
    assembly.cyclone(geometry)
    assembly.pickup(geometry)
    assembly.hose(geometry, "Bench suction hose", assembly.inlet_center)
    assembly.hose(geometry, "Exhaust hose to extractor", assembly.exhaust_center)
    assembly.vacuum(geometry, assembly.VACUUM)
    for x in (-5.16, -3.35):
        for y in (-.50, .60):
            geometry.box("Workbench leg", (x, y, .70), (.18, .20, 1.4), "plywood", .018)
    geometry.box("Hardwood work top", (-4.26, .20, 1.42), (2.22, 1.55, .17), "plywood", .022)
    geometry.box("Board with exposed end grain", (-4.26, -.18, 1.526), (1.32, .52, .048), "plywood", .013)
    geometry.box("Shop wall", (-1.8, 3.24, 2.55), (12, .18, 5.2), "floor", .025)
    for x in (-5.5, -3.1, -.7, 1.7, 4.1):
        geometry.box("Vertical shop wall seam", (x, 3.136, 2.52), (.026, .035, 5), "seal", .005)
    geometry.box("Workbench riser", (-4.25, .94, 1.69), (2.16, .10, .38), "plywood", .015)


def fine_path(t):
    if t < .71:
        point = Vector(geometry.inner_point(t / .71))
        flatten = eased((t-.63)/.08)
        point.xy *= 1 - flatten
        point.z += .14*flatten
        return point
    return assembly.exhaust_center((t-.71)/.29)


def coarse_path(t):
    # V1 wall-following guide, with a smooth transition into the open throat.
    if t <= .82:
        return Vector(geometry.coarse_point(t))
    outlet = Vector(geometry.coarse_point(.82))
    outlet.z = 1.28 - 1.07 * ((t-.82)/.18)**1.55
    return outlet

def cloud(meshes, path, *, duration, amount, seed, start=0, spread=.036, settle=False, fine=False):
    rng = random.Random(seed)
    chips = chip_set(meshes, amount, seed, (.019, .061) if fine else (.034, .115))
    specs = [(rng.uniform(0, .86), rng.uniform(.84, 1.17),
              Vector(tuple(rng.uniform(-spread, spread) for _ in range(3))),
              rng.uniform(3, 11)) for _ in chips]
    specs[0] = (0, 1, Vector((0, 0, 0)), 5)
    witness = chips[0]

    def update(seconds):
        for index, (chip, (lag, rate, drift, spin)) in enumerate(zip(chips, specs, strict=True)):
            raw = (seconds - start - lag) * rate / duration
            visible = 0 <= raw <= 1 or settle and raw >= 0
            # Location remains evaluable before and after the photographed event.
            t = min(1., max(0., raw))
            offset = drift * (.58 + .42*sin(pi*t))
            if settle and raw > 1:
                offset *= 1 + 3 * eased((raw-1)*4)
                offset.z = abs(offset.z)*.35
            chip.hide_render = not visible
            chip.location = path(t) + offset
            chip.rotation_euler = (.52 + t*spin, .37*sin(t*spin), index + 2*t*spin)
    return update, witness


def ribbon(name, path, material, delay, duration, width, *, long=.19, repeat=True):
    obj = geometry.tube(name, [path(i/127) for i in range(128)], width, material)
    curve = obj.data
    curve.bevel_resolution = 1
    curve.bevel_factor_mapping_start = curve.bevel_factor_mapping_end = "SPLINE"
    for i, point in enumerate(curve.splines[0].points):
        point.radius = .32 + .68*sin(pi*i/127)**.45

    def animate(seconds):
        time = (seconds - delay) / duration
        front = time % (1 + long + .32) if repeat else time
        curve.bevel_factor_start = min(1, max(0, front - long))
        curve.bevel_factor_end = min(1, front)
        obj.hide_render = time < 0 or front > 1 + long or front < .008
    return animate


def routes(scene):
    moves = []
    markers = []
    # The endpoints meet at the cone. Reveal that turn before drawing the
    # eye up the center, with each completed path left as a dim reference.
    for name, family, route, light, idle, lag, transit in (
        ("outer", "Descending outer air", geometry.outer_point, "outer-tracer", "dim-air", 2.42, 3.82),
        ("inner", "Rising central air", geometry.inner_point, "inner-tracer", "dim-return", 6.24, 3.55),
    ):
        moves.append(ribbon(family, route, light, lag, transit, .020, long=.38, repeat=False))
        trail = geometry.tube(f"{family} afterglow", [route(i/127) for i in range(128)], .008, idle)
        trail.data.bevel_factor_mapping_end = "SPLINE"
        marker = bpy.data.objects.new(name, None)
        scene.collection.objects.link(marker)
        markers.append(marker)

        def reveal(seconds, trail=trail, lag=lag, transit=transit, marker=marker, route=route):
            progress = max(0, min(1, (seconds - lag) / transit))
            trail.hide_render = progress <= .01
            trail.data.bevel_factor_end = progress
            marker.location = route(progress)

        moves.append(reveal)
    return moves, tuple(markers)


def frame(scene, keys):
    data = bpy.data.cameras.new("Physical perspective lens")
    camera = bpy.data.objects.new("Photographed view", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    data.clip_start = .028
    return observation_path(camera, keys)


def view(at, anchor, direction, distance, lens, screen=(.5, .55)):
    return at, anchor, direction, distance, lens, screen


def build(index):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render_settings(scene, "BLENDER_EEVEE", 1920, 1080, 32)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.fps = 30
    palette = materials()
    painted_shape(palette)
    meshes = chip_patterns(palette["dust"])
    witnesses = {}
    moves = []
    shop = index in (0, 1, 9)
    lamp_stage(scene, shop)
    geometry.box("Floor", (0, 0, assembly.FLOOR_Z - .055), (24, 24, .11), "floor")
    if shop:
        workshop()
    if index == 0:
        chips = pile(meshes, 108, (-4.20, -.20, 1.561), .36)
        origins = [chip.location.copy() for chip in chips]
        powder = chip_set(powder_meshes(palette["fine"]), 360, 29, (.014, .048))
        rng = random.Random(29)
        for grain in powder:
            radius = sqrt(rng.random())
            angle = rng.random() * tau
            grain.location = (-4.52 + .25*radius*cos(angle),
                              -.30 + .115*radius*sin(angle), 1.554 + rng.uniform(0, .014))
        grain_origins = [grain.location.copy() for grain in powder]

        def pickup(t):
            target = Vector((-3.95, -.21, 1.59))
            for i, (chip, start) in enumerate(zip(chips, origins, strict=True)):
                u = eased((t - 1.4 - i*.018) / .47)
                chip.location = start.lerp(target, u)
                chip.location.z += sin(pi*u) * (.03 + .08 * (i%5)/4)
                chip.rotation_euler.z = i + u*3
                chip.hide_render = u >= 1 and i % 11 != 0
            for i, (grain, start) in enumerate(zip(powder, grain_origins, strict=True)):
                u = eased((t - 1.43 - i*.0044) / .50)
                grain.location = start.lerp(target, u)
                grain.location.z += sin(pi*u) * (.035 + .06 * (i%6)/5)
                grain.hide_render = u >= 1
        moves.append(pickup)
        # Product photography: near table level, with the nose, socket and
        # the bend into the room visible at different depths.
        cam = frame(scene, [view(0, (-4.03,-.19,1.61), (-.67,-1,.30), 1.84, 49),
                            view(1.35, (-4.02,-.19,1.62), (-.59,-1,.25), 1.72, 48),
                            view(4.8, (-3.72,-.16,1.66), (-.32,-1,.28), 1.67, 49)])
        witnesses["pickup"] = (chips[12],)
    elif index == 1:
        # Real-space establishing move. Approach on a diagonal and then
        # track up to the two mounted fittings rather than flattening the room.
        cam = frame(scene, [view(0, (-1.43,.18,1.82), (-.85,-1,.20), 9.1, 36),
                            view(3.6, (-.79,.16,1.91), (-.62,-1,.22), 8.10, 36),
                            view(7.1, (-.72,.33,2.43), (-.70,-1,.44), 5.12, 40),
                            view(11.5, (-.31,.31,2.84), (-.83,-1,.58), 4.15, 44),
                            view(14.4, (-.22,.23,2.81), (-.62,-1,.81), 4.13, 44)])
    elif index == 2:
        assembly.cyclone(geometry, roof=False)
        for slot in range(3):
            moves.append(ribbon("Entry pulse", geometry.inlet_point, "air", .14 + slot*.39, 2.35, .021))
        # Weak perspective on purpose: plan-like observation of the offset bore.
        cam = frame(scene, [view(0, (-.32,.22,2.62), (-.83,-.61,1.87), 6.55, 65),
                            view(2.5, (-.26,.21,2.63), (-.50,-.42,2.4), 6.38, 65),
                            view(6, (-.22,.20,2.62), (.08,-.52,2.0), 6.35, 64)])
        guide = bpy.data.objects.new("Inlet witness", None)
        scene.collection.objects.link(guide)
        moves.append(lambda t: setattr(guide, "location", geometry.inlet_point(eased((t-.14)/2.35))))
        witnesses["inlet"] = (guide,)
    elif index == 3:
        assembly.cyclone(geometry, section=True)
        flow, witnesses["vortex"] = routes(scene)
        moves.extend(flow)
        cam = frame(scene, [view(0, (0,.03,2.07), (-.39,-1,.19), 6.61, 56),
                            view(3.6, (0,.02,1.94), (-.10,-1,.045), 6.45, 55),
                            view(7.2, (0,.02,2.12), (.16,-1,.10), 6.51, 57),
                            view(9.8, (0,0,2.28), (.24,-1,.16), 6.15, 57)])
    elif index in (4, 5):
        assembly.cyclone(geometry, section=True, roof=index == 5)
        if index == 5:
            pile(meshes, 95, (0, .12, .166), .48)
            path = lambda t: coarse_path(.72 + .28*t)
            move, chip = cloud(meshes, path, duration=2.8, amount=36, seed=71, start=.36,
                               spread=.024, settle=True)
            cam = frame(scene, [view(0, (-.06,.0,1.28), (.3,-1,.14), 4.80, 56),
                                view(1.40, (0,.0,.90), (.13,-1,.035), 4.41, 56),
                                view(3.40, (.0,.0,.64), (.08,-1,.038), 4.13, 56)])
        else:
            path = lambda t: coarse_path(.72*t)
            move, chip = cloud(meshes, path, duration=5.4, amount=31, seed=51, start=.33, settle=True)
            moves.append(ribbon("Air continues around the bend", geometry.inlet_point,
                                "air", .20, 3.0, .013, long=.29))
            anchor = lambda: chip.location.lerp(Vector((-.10,.41,2.60)), .50)
            cam = frame(scene, [view(0, anchor, (-.60,-.53,1.37), 4.22, 52),
                                view(2.55, anchor, (-.38,-.58,1.55), 3.74, 53),
                                view(6.4, anchor, (.18,-1,.38), 3.64, 54)])
        moves.append(move)
        witnesses["coarse" if index == 4 else "drop"] = (chip,)
    elif index == 6:
        assembly.cyclone(geometry, section=True)
        assembly.hose(geometry, "Exhaust hose to extractor (section)", assembly.exhaust_center, section=True)
        assembly.vacuum(geometry, assembly.VACUUM, section=True)
        moves.append(ribbon("Fine fraction travels with the inner flow", geometry.inner_point,
                            "return", .25, 2.7, .015, long=.32))
        move, dust = cloud(powder_meshes(palette["fine"]), fine_path, duration=5.9, amount=50, seed=41, start=.21,
                           spread=.018, fine=True)
        moves.append(move)
        anchor = lambda: (dust.location.x*.88, 0, max(1.85, dust.location.z))
        cam = frame(scene, [view(0, anchor, (.17,-1,.05), 3.85, 57),
                            view(2.8, anchor, (.45,-1,.19), 4.30, 57),
                            view(6.1, anchor, (.16,-1,.24), 5.1, 49)])
        witnesses["fine"] = (dust,)
    elif index in (7, 8):
        if index == 7:
            assembly.vacuum(geometry, section=True)
            move, dust = filter_dust(palette)
            moves.append(move)
            cam = frame(scene, [view(0, (-.12,.08,1.10), (-.25,-1,.20), 4.28, 56),
                                view(1.9, (-.08,.10,1.11), (-.12,-1,.19), 4.19, 57),
                                view(3.2, (.06,.09,1.12), (.10,-1,.15), 4.20, 57)])
            witnesses["filter"] = (dust,)
        else:
            moves.extend(fiber_detail(palette))
            cam = frame(scene, [view(0, (0,0,1.70), (-.36,-1,.54), 3.30, 57),
                                view(4.0, (.09,0,1.70), (-.06,-1,.39), 2.80, 56)])
    elif index == 9:
        cam = frame(scene, [view(0, (-.63,.10,1.72), (.71,-1,.18), 8.78, 34),
                            view(4, (-.22,.12,1.84), (.57,-1,.25), 7.93, 35),
                            view(8.5, (.73,.12,1.70), (.25,-1,.20), 6.85, 37),
                            view(14, (.45,.12,1.59), (-.20,-1,.32), 7.20, 37)])
    elif index == 10:
        assembly.drum(geometry, closed=False)
        pile(meshes, 272, (0,.08,.19), .58)
        # Show the real deposit in the open bucket with a descending inspection.
        cam = frame(scene, [view(0, (0,0,.97), (.25,-1,1.45), 4.14, 49),
                            view(2.5, (0,0,.67), (.10,-.55,2.4), 3.07, 51),
                            view(5, (0,0,.67), (.10,-.55,2.4), 3.07, 51)])
    elif index == 11:
        assembly.vacuum(geometry, section=True, intact_cartridge=True)
        filter_deposit()
        cam = frame(scene, [view(0, (-.29,.11,1.08), (-.24,-1,.16), 3.45, 57),
                            view(2.1, (-.34,.17,1.09), (-.18,-1,.14), 2.94, 60),
                            view(3.5, (-.34,.17,1.09), (-.18,-1,.14), 2.94, 60)])
    else:
        raise ValueError(f"Unknown cyclone shot {index}")

    def pose(seconds):
        for move in moves:
            move(seconds)
        cam(seconds)
    return scene, pose, witnesses


def filter_dust(palette):
    mesh = powder_meshes(palette["fine"])
    # From the side socket to the outer paper fold. The motor draws air
    # through the paper into the open core above the blind lower cap.
    path = lambda t: Vector((-.89 + .495*t, .21+.012*sin(pi*t), 1.26 - .14*t*t))
    return cloud(mesh, path, duration=1.75, amount=47, seed=17, start=.10, spread=.038, settle=True, fine=True)


def filter_deposit():
    """Put settled dust on the upstream faces of the existing paper folds."""
    rng = random.Random(27)
    media = bpy.data.objects["Continuous accordion-folded filter media"]
    vertices = media.data.vertices
    paper = media.data.materials[0].copy()
    paper.name = "Pleated paper with settled dust"
    media.data.materials[0] = paper
    nodes, links = paper.node_tree.nodes, paper.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (-.18, -.38, 1.10)
    links.new(coordinates, distance.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 85
    links.new(coordinates, noise.inputs["Vector"])
    patch = nodes.new("ShaderNodeMath")
    patch.operation = "MULTIPLY_ADD"
    links.new(noise.outputs["Fac"], patch.inputs[0])
    patch.inputs[1].default_value = .19
    links.new(distance.outputs["Value"], patch.inputs[2])
    tint = nodes.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].position = .11
    tint.color_ramp.elements[0].color = (.45, .265, .124, 1)
    tint.color_ramp.elements[1].position = .36
    base = nodes["Principled BSDF"].inputs["Base Color"]
    tint.color_ramp.elements[1].color = base.default_value
    links.new(patch.outputs[0], tint.inputs["Fac"])
    links.new(tint.outputs["Color"], base)

    deposit = surface("Accumulated wood powder", (.42, .20, .060), 0, .90)
    grains = chip_set(powder_meshes(deposit), 900, 27, (.008, .019))
    for grain in grains:
        fold = rng.randrange(87, 129)
        edge = vertices[2 * fold].co
        next_edge = vertices[2 * fold + 2].co
        point = edge.lerp(next_edge, rng.uniform(.12, .88))
        tangent = next_edge - edge
        outward = Vector((tangent.y, -tangent.x, 0)).normalized()
        grain.location = point + outward * .003
        grain.location.z = rng.triangular(.70, 1.39, 1.14)


def fiber_detail(palette):
    rng = random.Random(33)
    for i in range(56):
        z = rng.uniform(1.0, 2.2)
        y = rng.uniform(-.15, .14)
        x = rng.uniform(-.51, .29)
        geometry.tube("Enlarged filter fiber", [(x-.21,y,z-.24), (x-.15,y-.04,z-.13),
                      (x+.04,y+.05,z+.07), (x+.11,y+.06,z+.30)], .014 + .012*rng.random(), "paper")
    mesh = powder_meshes(palette["fine"])
    moves = []
    for j in range(3):
        z = 1.44 + j*.16
        def path(t, z=z):
            return Vector((-.72 + .84*t, -.67 + .58*t, z+.05*t))
        move, _ = cloud(mesh, path, duration=2.3, amount=16, seed=18+j, start=j*.46,
                        spread=.053, settle=True, fine=True)
        moves.append(move)
        moves.append(ribbon("Air crossing the fiber web",
                            lambda t, z=z: (-.68 + 1.55*t, -.63 + 1.10*t, z+.14), "return",
                            .15+j*.42, 2.25, .014, long=.29))
    return moves


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, witnesses = build(args.shot)
    pose(0)
    if "check_mechanics" in globals():
        def measure(graph):
            return {f"{relation}_{index}_{axis}": value
                    for relation, objects in witnesses.items()
                    for index, obj in enumerate(objects)
                    for axis, value in zip("xyz", obj.evaluated_get(graph).matrix_world.translation)}
        if check_mechanics(scene, pose, count, measure, model=lambda _graph: None):
            return
    scene.render.resolution_percentage = 50 if args.preview else 100
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    sequence = [args.sample_frame] if args.sample_frame is not None else range(0, count, 3 if args.preview else 1)
    for number in sequence:
        path = folder / f"{number:05}.jpg"
        if path.exists():
            continue
        scene.frame_set(number)
        pose(number / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
