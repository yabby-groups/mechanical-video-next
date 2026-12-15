"""Original reverse-flow cyclone and woodworking extractor teaching scenes."""
import argparse
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

TAU = math.tau
INLET_Z = 2.60
OUTLET_BOTTOM = 2.45
CONE_BOTTOM = 1.38
CYLINDER_BOTTOM = 2.25
TOP = 2.88

COLORS = {
    "floor": (.042, .072, .105), "plywood": (.44, .24, .105),
    "plastic": (.16, .25, .32), "dark": (.045, .074, .095),
    "shell": (.26, .40, .49), "lip": (.53, .66, .70),
    "air": (.01, .84, .98), "turn": (.32, .65, .98),
    "dust": (.97, .44, .10), "fine": (1, .75, .34),
    "paper": (.82, .80, .59), "seal": (.065, .09, .11),
}


def finish(obj, color):
    obj.color = (*COLORS[color], 1)
    return obj


def box(name, position, size, color, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        modifier = obj.modifiers.new("Rounded edges", "BEVEL")
        modifier.width, modifier.segments = bevel, 3
    return finish(obj, color)


def sphere(name, color, size, ratio=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size)
    obj = bpy.context.object
    obj.name = name
    obj.scale = ratio
    return finish(obj, color)


def wall(name, profile, color, cut=False, sides=64):
    """Closed thick-walled surface of revolution with matching cut faces."""
    start = 0 if cut else -math.pi
    extent = math.pi if cut else TAU
    ring_count = sides + 1 if cut else sides
    coords = [(radius * math.cos(start + extent * side / sides),
               radius * math.sin(start + extent * side / sides), height)
              for side in range(ring_count) for radius, height in profile]
    n = len(profile)
    faces = []
    for side in range(sides):
        first, second = side * n, ((side + 1) % ring_count) * n
        for edge in range(n):
            following = (edge + 1) % n
            faces.append((first + edge, second + edge, second + following, first + following))
    if cut:
        faces.extend((tuple(reversed(range(n))), tuple(sides * n + i for i in range(n))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coords, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for face in mesh.polygons[:sides*n]:
        face.use_smooth = True
    return finish(obj, color)


def sleeve(name, radius, thickness, bottom, top, color, cut=False):
    return wall(name, [(radius-thickness, bottom), (radius, bottom),
                       (radius, top), (radius-thickness, top)], color, cut)


def tube(name, points, radius, color):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(points)-1)
    for node, point in zip(spline.points, points, strict=True):
        node.co = (*point, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    return finish(obj, color)


def cubic(points, samples=46):
    a,b,c,d = map(Vector, points)
    return [tuple((1-t)**3*a + 3*t*(1-t)**2*b + 3*t*t*(1-t)*c + t**3*d)
            for t in (i/(samples-1) for i in range(samples))]


def polar(radius, angle, z):
    return (radius*math.cos(angle), radius*math.sin(angle), z)


def chamber(cut, bucket=True, roof=True):
    sleeve("Tangential entry collar", .165, .026, -1.36, -.57, "lip").rotation_euler.y = math.pi/2
    bpy.data.objects["Tangential entry collar"].location = (0, .77, INLET_Z)
    shell = wall("Cyclone shell", [(.13,CONE_BOTTOM),(.18,CONE_BOTTOM),(.99,CYLINDER_BOTTOM),
                           (.99,TOP),(.95,TOP),(.95,CYLINDER_BOTTOM)], "shell", cut)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.139, depth=1.5,
                                       location=(-.76,.77,INLET_Z), rotation=(0,math.pi/2,0))
    bore = bpy.context.object
    modifier = shell.modifiers.new("Open inlet bore", "BOOLEAN")
    modifier.object = bore
    modifier.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(bore, do_unlink=True)
    if roof:
        sleeve("Top plate", .99, .76, TOP-.02, TOP+.055, "plastic", cut)
    sleeve("Vortex finder", .235, .045, OUTLET_BOTTOM, 3.19, "lip", cut)
    sleeve("Dust outlet", .18, .043, 1.23, CONE_BOTTOM, "lip", cut)
    if bucket:
        wall("Collector drum", [(.66,.08),(.74,.08),(.845,1.29),(.79,1.29)], "plastic", cut)
        sleeve("Gasket lid", .90, .72, 1.24, 1.33, "seal", cut)
        sleeve("Drum rim", .85, .05, 1.14, 1.18, "lip", cut)
        box("Drum floor", (0, .12 if cut else 0, .095), (1.19, 1.06, .12), "plastic", .05)


def workshop():
    chamber(False)
    tube("Inlet hose", cubic([(-3.00,.56,.14),(-2.50,.64,2.55),(-2.24,.77,INLET_Z),
                             (-1.27,.77,INLET_Z)]), .13, "dark")
    tube("Outlet hose to extractor", cubic([(0,0,3.16),(.48,.04,3.94),(1.34,.10,2.65),
                                             (2.23,.02,1.52)]), .13, "dark")
    box("Extractor lower body", (2.19,.12,.60), (1.20,.94,1.05), "dark", .15)
    box("Extractor head", (2.19,.12,1.20), (1.26,.98,.42), "plastic", .12)
    box("Socket", (2.19,.12,1.46), (.41,.36,.16), "lip", .04)
    box("Power indicator", (2.38,-.37,1.22), (.16,.035,.10), "air", .02)
    for x in (1.72,2.66):
        for y in (-.19,.44):
            box("Caster", (x,y,.10), (.22,.21,.19), "seal", .08)
    box("Plywood offcut", (-2.72,.22,.09), (1.11,.70,.16), "plywood", .03)
    for i in range(4):
        box("Back wall seam", (i*2-3,3.08,2.2), (.013,.05,4.3), "dark")
    box("Shop backdrop", (0,3.16,2.3), (14,.12,5.2), "floor")


def inlet_point(t):
    if t < .32:
        u = t/.32
        return (-1.24 * (1-u), .77, INLET_Z)
    return polar(.77, math.pi/2 - TAU * (t-.32)/.68, INLET_Z)


def outer_point(t):
    return polar(.77 - .56*t, math.pi/2 - TAU * 1.68*t, INLET_Z - 1.03*t)


def inner_point(t):
    return polar(.103 + .107 * (1-t)**4, math.pi/2 - TAU * (1.68 + 2.04*t),
                 1.57 + 1.58*t)


def coarse_point(t):
    if t < .24:
        return (-1.28*(1-t/.24), .77, INLET_Z)
    if t < .40:
        u = (t-.24)/.16
        return polar(.77 + .148*u, math.pi/2 - 1.6*u, INLET_Z - .13*u)
    if t < .82:
        u = (t-.40)/.42
        z = 2.47 - 1.19*u
        radius = min(.918, .082 + max(0,z-CONE_BOTTOM) * .935)
        return polar(radius, math.pi/2 - 1.6 - 6.38*u, z)
    u = (t-.82)/.18
    return polar(.082, math.pi/2 - 7.98, 1.28 - 1.08*u)


def make_family(name, number, color, size, path, cycle, *, oblong=False):
    trail = [sphere(name if i == 0 else f"{name} {i:02}", color,
                    size if i == 0 else size*.65,
                    (1.9, .78, .62) if oblong else (1, 1, 1)) for i in range(number)]

    def move(seconds):
        for i, obj in enumerate(trail):
            phase = (seconds/cycle - i/number) % 1
            obj.location = path(phase)
            if oblong:
                obj.rotation_euler = (phase*5+i, .40, phase*18+i*.5)
    return move


def shavings(amount):
    rng = random.Random(23)
    for i in range(amount):
        chip = sphere(f"Collected chip {i}", "dust", rng.uniform(.025,.068), (1.72,.73,.45))
        radial = .55 * math.sqrt(rng.random())
        chip.location = polar(radial, TAU*rng.random(), rng.uniform(.17,.27))
        chip.rotation_euler = (rng.random(), rng.random()/2, rng.random()*TAU)


def filter_element(center=(1.43,0,1.55), small=False):
    scale = .72 if small else 1
    for i in range(36):
        theta = i*TAU/36
        x,y,z = polar(.54*scale,theta,center[2])
        panel = box("Filter paper pleat", (center[0]+x,center[1]+y,z),
                    (.21*scale,.035*scale,1.16*scale), "paper", .012)
        panel.rotation_euler.z = theta
    for z in (center[2]-.6*scale,center[2]+.55*scale):
        ring = sleeve("Filter gasket", .66*scale, .27*scale, z, z+.095*scale, "plastic")
        ring.location = (center[0],center[1],0)


def filter_connection(center_x, center_z):
    """Route the cyclone outlet to the dirty side of the downstream filter."""
    elbow = cubic([(0, 0, 3.15), (1.98, 0, 3.45), (1.04, 0, center_z),
                   (center_x - .43, 0, center_z)])
    tube("Line to dirty side of filter", elbow, .075, "dark")
    filter_element((center_x, 0, center_z), True)
    housing = sleeve("Filter housing", .52, .026, center_z-.49, center_z+.48,
                     "shell", True)
    housing.location.x = center_x
    clean_throat = sleeve("Filter clean-air exit", .14, .025, center_z+.44,
                          center_z+.7, "lip", True)
    clean_throat.location.x = center_x
    return elbow


def cart_turn():
    """Show an initially straight velocity and a lateral push before the turn."""
    bpy.ops.object.empty_add(type="PLAIN_AXES")
    cart = bpy.context.object
    deck = box("Push cart deck", (0, 0, .39), (1.00, .63, .15), "plastic", .07)
    payload = box("Push cart load", (.06, 0, .62), (.55, .49, .34), "plywood", .05)
    handle = tube("Handle", [(-.45,-.26,.42),(-.52,-.26,.99),(-.52,.26,.99),
                            (-.45,.26,.42)], .04, "lip")
    for part in (deck, payload, handle):
        part.parent = cart
    for x in (-.34,.34):
        for y in (-.26,.26):
            wheel = sleeve("Cart wheel", .14, .12, -.05, .05, "dark")
            wheel.rotation_euler.x = math.pi / 2
            wheel.location = (x, y, .14)
            wheel.parent = cart
    tube("Straight travel", [(-2.15,-.55,.025),(-.22,-.55,.025)], .024, "lip")
    route = cubic([(-.22,-.55,.025),(.58,-.55,.025),(.80,.04,.025),(.78,.97,.025)])
    tube("Turned travel", route, .028, "air")
    tube("Turned travel arrowhead", [(.58,.70,.03),(.78,.97,.03),(1.00,.72,.03)], .028, "air")
    push = tube("Lateral push", [(-.22,-1.50,.055),(-.22,-.80,.055),
                                (-.38,-1.02,.055),(-.22,-.80,.055),(-.06,-1.02,.055)],
                .045, "dust")

    def move(seconds):
        phase = min(1, seconds / 4.9)
        push.hide_render = phase < .42 or phase > .80
        if phase < .49:
            cart.location = (-2.15 + 1.93 * phase / .49, -.55, 0)
            cart.rotation_euler.z = 0
        else:
            i = min(len(route)-1, int((phase-.49)/.51*(len(route)-1)))
            point = route[i]
            dx = point[0]-route[max(0, i-1)][0]
            dy = point[1]-route[max(0, i-1)][1]
            cart.location = (point[0], point[1], 0)
            cart.rotation_euler.z = math.atan2(dy, dx)
    return move


def setup():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    renderer = scene.render
    renderer.engine = "BLENDER_WORKBENCH"
    renderer.resolution_x, renderer.resolution_y = 1920,1080
    renderer.resolution_percentage = 100
    renderer.image_settings.media_type = "IMAGE"
    renderer.image_settings.file_format = "JPEG"
    renderer.image_settings.quality = 94
    renderer.fps = 30
    scene.view_settings.view_transform = "Standard"
    display = scene.display
    display.render_aa = "5"
    shading = display.shading
    shading.light = "STUDIO"
    shading.studiolight_rotate_z = .48
    shading.color_type = "OBJECT"
    shading.background_type = "WORLD"
    scene.world.color = (.035,.06,.087)
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.curvature_ridge_factor = 1.15
    shading.curvature_valley_factor = .85
    scene.display.shadow_shift = .13
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    return scene


def build(index, frames):
    scene = setup()
    cams = [
        ((5.0,-10.5,6.5),(0,0,1.47),7.55),
        ((-.66,-.68,9.8),(-.27,.16,2.36),4.65),
        ((2.7,-9.3,4.41),(-.37,0,1.47),6.97),
        ((-.7,-9.9,5.75),(-.51,.17,2.31),4.02),
        ((2.05,-9.7,4.73),(-.37,0,1.45),6.88),
        ((2.0,-10.0,4.6),(.50,0,1.48),7.57),
        ((.2,-9.5,4.7),(0,0,1.35),6.71),
        ((3.18,-9.5,5.5),(0,0,1.61),7.85),
        ((1.10,-10,5.0),(.54,0,1.48),7.03),
        ((1.70,-6.40,7.60),(-.30,-.20,.4),5.80),
    ]
    location, target, scale = cams[index]
    moves = []
    if index in (0, 7):
        workshop()
        if index == 7:
            for i in range(23):
                chip = sphere("Remaining bench shavings", "dust", .033, (1.74,.73,.39))
                chip.location = (-2.74+.39*math.cos(i*2.19), .21+.24*math.sin(i*1.1), .19)
                chip.rotation_euler.z = i*.71
        else:
            rng = random.Random(17)
            hose = bpy.data.objects["Inlet hose"]
            path = [tuple(p.co.xyz) for p in hose.data.splines[0].points]
            def pickup(t):
                if t < .52:
                    u = t/.52
                    return (-2.48-.52*u, .20+.36*u, .19+.035*math.sin(math.pi*u))
                return path[0]
            moves.append(make_family("Moving bench chip", 4, "dust", .039,
                                     pickup, 2.85, oblong=True))
            for i in range(30):
                chip = sphere("Worktop shavings", "dust", rng.uniform(.019,.065), (1.85,.71,.37))
                chip.location = (rng.uniform(-3.10,-2.32), rng.uniform(-.10,.52), .19)
                chip.rotation_euler.z = rng.random()*TAU
    elif index in (1, 3):
        chamber(index != 1, bucket=False, roof=False)
        if index == 1:
            moves.append(make_family("Inlet air",20,"air",.055,inlet_point,2.85))
        else:
            moves.append(make_family("Inlet air",15,"air",.044,inlet_point,2.65))
            moves.append(make_family("Coarse chip",5,"dust",.107,coarse_point,3.45,oblong=True))
    elif index in (2,4,5):
        chamber(True)
        shavings(92 if index != 2 else 30)
        def connected_air(t):
            if t < .58:
                return outer_point(t/.58)
            return inner_point((t-.58)/.42)
        moves.append(make_family("Continuous cyclone air",37,"air",.043,connected_air,5.25))
        moves.append(make_family("Outer air",4,"air",.061,outer_point,3.05))
        moves.append(make_family("Inner air",5,"turn",.049,inner_point,2.22))
        tube("Outer stream guide", [outer_point(i/130) for i in range(131)], .018, "air")
        tube("Inner stream guide", [inner_point(i/95) for i in range(96)], .015, "turn")
        if index in (4,5):
            moves.append(make_family("Coarse chip",9,"dust",.023,coarse_point,3.35,oblong=True))
        if index == 5:
            elbow = filter_connection(2.18, 1.62)
            def fine(t):
                if t < .58:
                    return inner_point(t/.58)
                progress = (len(elbow)-1)*(t-.58)/.42
                index = int(progress)
                following = min(len(elbow)-1, index+1)
                point = Vector(elbow[index]).lerp(Vector(elbow[following]), progress-index)
                # The guide dots sit on the cutaway side so the flow stays legible.
                visibility = min(1, (t-.58) / .045)
                return point.x, point.y-.078*visibility, point.z
            moves.append(make_family("Fine dust",12,"fine",.032,fine,2.95))
    elif index == 8:
        chamber(True)
        shavings(42)
        filter_connection(2.23, 1.51)
        moves.append(make_family("Outer air", 21, "air", .044, outer_point, 3.05))
        moves.append(make_family("Inner air", 14, "turn", .04, inner_point, 2.22))
        moves.append(make_family("Coarse chip", 7, "dust", .023, coarse_point, 3.35, oblong=True))
    elif index == 9:
        moves.append(cart_turn())
    else:
        filter_element((-.07,0,1.23))
        holder = sleeve("Filter housing", .75,.035,.48,1.96,"shell",True)
        holder.location.x = -.07
        sleeve("Clean-air throat", .26,.04,1.82,2.43,"lip").location.x = -.07
        tube("Dust inlet throat", [(-2,0,1.66),(-.79,0,1.66)], .12,"dark")
        def filter_dust(t):
            if t < .60:
                return (-2+1.20*t/.60, -.125, 1.66)
            u = (t-.60)/.40
            return (-.80+.28*u, -.125-.23*u, 1.66-.42*u)
        moves.append(make_family("Fine dust", 18, "fine", .039, filter_dust, 2.52))
        moves.append(make_family("Clean air",11,"air",.04,
                                 lambda t:(-.08,.036*math.sin(t*TAU),1.0+1.48*t),1.71))
    box("Stage", (0,0,-.17), (35,35,.30), "floor")
    if index in (2,4,5,8):
        sleeve("Under bucket shadow edge", .80,.07,.025,.065,"dark",True)

    def pose(seconds):
        progress = seconds/max(1,(frames-1)/30)
        slide = .56 if index in (0, 7) else -.28
        scene.camera.location = Vector(location) + Vector((slide, 0, -.17))*progress
        look = Vector(target)
        if index == 8:
            look.x += .62 * max(0, progress-.40) / .60
        scene.camera.rotation_euler = (look-scene.camera.location).to_track_quat("-Z","Y").to_euler()
        scene.camera.data.ortho_scale = scale*(1-.045*progress)
        for move in moves:
            move(seconds)
    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot,count)
    pose(0)
    if "check_mechanics" in globals() and check_mechanics(
        scene,pose,count,lambda _: {"camera_scale": scene.camera.data.ortho_scale},
        model=lambda _: None,
    ):
        return
    scene.render.resolution_percentage = 45 if args.preview else 100
    scene.display.render_aa = "OFF" if args.preview else "5"
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    for frame in range(0,count,6 if args.preview else 1):
        path = folder / f"{frame:05}.jpg"
        if path.exists():
            continue
        pose(frame/30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
