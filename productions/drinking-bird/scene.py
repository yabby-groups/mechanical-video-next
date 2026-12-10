"""Original tabletop, section and cooling-tower animation for the drinking bird."""
from math import atan2, cos, pi, sin, sqrt, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "music-box-cylinder"))
from stage import aim, area, joint, line, material, mesh, render as render_shots, setup, shape, smooth, tube
from cinematic import surface


PIVOT = 2.20
HEAD = 1.09
BELLY = -.75
RADIUS = .465
MOUTH = -1.085
BEAK = (.61, 0, .995)
WATER = 1.840
CUP_X = 1.12
N = 48


def render(build):
    render_shots(build, samples=9)


def ramp(t, a, b):
    return smooth((t-a)/(b-a))


def ball(name, location, scale, mat, detail=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=detail, ring_count=detail//2, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def lathe(name, profile, mat, section=False, segments=96):
    angles = [(pi*i/segments if section else tau*i/segments) for i in range(segments+1)]
    vertices = [(r*cos(a), r*sin(a), z) for z, r in profile for a in angles]
    stride = segments+1
    faces = [(j*stride+i, j*stride+i+1, (j+1)*stride+i+1, (j+1)*stride+i)
             for j in range(len(profile)-1) for i in range(segments)]
    obj = mesh(name, vertices, faces, mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def shell(name, center, radius, mat, section):
    return lathe(name, [(center+radius*sin(pi*(i/28-.5)), radius*cos(pi*(i/28-.5)))
                        for i in range(29)], mat, section)


def glass_material(name, color, edge=.58, face=.025, roughness=.17):
    # A thin reflective surface with deterministic transparency in EEVEE.
    mat = material(name, color, metallic=.19, roughness=roughness)
    mat.surface_render_method = "BLENDED"
    mat.use_transparent_shadow = True
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    fresnel = nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.43
    opacity = nodes.new("ShaderNodeMapRange")
    opacity.inputs["From Min"].default_value = .032
    opacity.inputs["From Max"].default_value = .72
    opacity.inputs["To Min"].default_value = face
    opacity.inputs["To Max"].default_value = edge
    links.new(fresnel.outputs["Fac"], opacity.inputs["Value"])
    links.new(opacity.outputs["Result"], nodes.get("Principled BSDF").inputs["Alpha"])
    return mat


def arrow(name, a, b, color, radius=.012):
    start, end = Vector(a), Vector(b)
    axis = (end-start).normalized()
    side = Vector((-axis.z, 0, axis.x))*.073
    tail = end-.13*axis
    return line(name, [start, end, tail+side, end, tail-side], radius, color)


def letter(scene, name, body, origin, size, mat):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.location = origin
    obj.rotation_euler.x = pi/2
    obj.data.materials.append(mat)
    return obj


def fill_vertices(center, depth):
    radius = .43
    tip = atan2(depth, sqrt(radius*radius-depth*depth))
    for ring in range(13):
        latitude = -pi/2+(tip+pi/2)*ring/12
        r = radius*cos(latitude)
        for index in range(N+1):
            angle = tau*index/N
            yield (center.x+r*cos(angle), center.y+r*sin(angle), center.z+radius*sin(latitude))


def reservoir(color):
    span = N+1
    faces = [(j*span+i, j*span+i+1, (j+1)*span+i+1, (j+1)*span+i)
             for j in range(12) for i in range(N)]
    faces.append(tuple(12*span+i for i in range(N)))
    obj = mesh("Working liquid in the belly", list(fill_vertices(Vector((0,0,0)), -.10)), faces, color)
    for polygon in obj.data.polygons[:-1]:
        polygon.use_smooth = True
    return obj


def felt_material(name, dark, light):
    felt = surface(name, light, 0, .78, grain=(43, 43, 43),
                   grain_colors=(dark, light), bump=.019)
    shader = felt.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Sheen Weight"].default_value = .26
    shader.inputs["Sheen Roughness"].default_value = .62
    shader.inputs["Sheen Tint"].default_value = (.95, .39, .42, 1)
    return felt


def bird_model(scene, section, palette):
    teal, gold, ivory, crimson, amber, aqua, dark = palette
    pivot = joint("Bird pivot", (0,0,PIVOT))
    glass = glass_material("Transparent hand-blown glass", (.43,.66,.72))
    rear = material("Cut glass wall", (.022,.068,.098), .28, .28)
    felt = felt_material("Crimson felt", (.14,.008,.021), (.58,.037,.087))
    shell("Belly glass", BELLY, RADIUS, rear if section else glass, section).parent = pivot
    if section:
        for center, radius in [(BELLY, RADIUS), (HEAD, .355)]:
            points = [(radius*cos(tau*i/96), -.012, center+radius*sin(tau*i/96))
                      for i in range(97)]
            line("Glass section edge", points, .016, aqua).parent = pivot
        shell("Inside the felt head", HEAD, .355, rear, True).parent = pivot
        shell("Felt on back of head", HEAD, .389, felt, True).parent = pivot
    else:
        ball("Felt-covered head", (0,0,HEAD), (.38,.335,.37), felt, 40).parent = pivot
        ball("Eye white", (.125,-.299,HEAD+.084), (.131,.061,.137), ivory).parent = pivot
        ball("Eye pupil", (.177,-.344,HEAD+.097), (.063,.031,.071), dark).parent = pivot
        ball("Eye catchlight", (.192,-.369,HEAD+.12), (.018,.009,.019), ivory).parent = pivot
        hat = felt_material("Wine-red hat", (.060,.007,.018), (.28,.021,.054))
        lathe("Felt hat", [(HEAD+.308,0),(HEAD+.308,.218),(HEAD+.32,.24),(HEAD+.34,.238),
                          (HEAD+.355,.173),(HEAD+.52,.154),(HEAD+.546,.139),
                          (HEAD+.546,0)], hat).parent = pivot
        band = material("Satin hat band", (.26,.063,.027), .15, .38)
        lathe("Hat band", [(HEAD+.357,.177), (HEAD+.392,.174)], band).parent = pivot
    a = (.26, 0, HEAD+.016)
    axis = Vector(BEAK)-Vector(a)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=.146, radius2=.032, depth=axis.length,
                                    location=(Vector(BEAK)+Vector(a))/2)
    beak = bpy.context.object
    beak.name = "Absorbent tapered beak"
    beak.rotation_euler = axis.to_track_quat("Z","Y").to_euler()
    beak.data.materials.append(gold)
    beak.parent = pivot
    line("Split in felt beak", [(.315,-.115,1.064), (.49,-.08,1.022), (.585,-.034,1.0)], .01, dark).parent = pivot

    if section:
        for x in (-.085,.085):
            line("Open-ended narrow tube", [(x,-.02,MOUTH),(x,-.02,HEAD-.29)], .013, aqua).parent = pivot
        line("Visible lower tube opening", [(-.082,-.024,MOUTH),(.082,-.024,MOUTH)], .013, ivory).parent = pivot
    else:
        tube("Glass neck", (0,0,BELLY+.36),(0,0,HEAD-.28),.096,glass,64).parent = pivot
    mouth = joint("Tube mouth reference", (0,0,MOUTH))
    mouth.parent = pivot
    belly = joint("Belly center", (0,0,BELLY))
    belly.parent = pivot
    beak_tip = joint("Beak contact reference", BEAK)
    beak_tip.parent = pivot
    liquid = reservoir(crimson)
    meniscus = joint("Belly free surface", (0,0,0))
    column = tube("Working liquid in the tube", (0,0,0),(0,0,1),.057,crimson,32)
    column.parent = pivot
    head_liquid = ball("Condensed working liquid in the head", (0,-.025,HEAD-.24), (.22,.14,.11), crimson)
    head_liquid.parent = pivot
    frame = joint("Fixed stand", (0,0,0))
    for y in ((.425,) if section else (-.425,.425)):
        shape("Enamel stand upright", (0,y,1.09), (.178,.16,2.16), teal, .055).parent = frame
        shape("Enamel stand foot", (0,y,.07), (.90,.27,.14), teal, .066).parent = frame
        tube("Brass pivot cap", (0,y-.105,PIVOT),(0,y+.105,PIVOT),.135,gold,48)
        tube("Inset pivot screw", (0,y-.114,PIVOT),(0,y-.106,PIVOT),.055,dark,32)
        shape("Slot in pivot screw", (0,y-.115,PIVOT), (.057,.004,.009), gold, .002)
    tube("Steel pivot axle", (0,.10 if section else -.435,PIVOT),(0,.435,PIVOT),.046,gold)
    return pivot, liquid, meniscus, column, head_liquid


def cup(palette):
    _, _, ivory, _, _, _, _ = palette
    glass = glass_material("Clear tumbler", (.53,.70,.73), .56)
    wall = lathe("Tumbler glass", [(0,.315),(.026,.344),(.16,.365),(1.39,.448),
                                 (1.93,.475),(1.938,.456),(1.916,.446),
                                 (.16,.33),(.12,0)], glass)
    wall.location.x = CUP_X
    water = glass_material("Water through the cup", (.040,.29,.36), .58, .18)
    fill = lathe("Water inside the tumbler", [(.13,.328),(.16,.331),(WATER,.437)], water)
    fill.location.x = CUP_X
    reflection = material("Soft water surface reflection", (.067,.25,.30), .40, .17)
    tube("Cup water surface", (CUP_X,0,WATER-.009),(CUP_X,0,WATER),.434,reflection,96)
    rim_glass = material("Polished glass edge", (.34,.58,.62), .36, .19)
    for z, rad, thickness in [(1.931,.463,.012), (.034,.342,.014), (WATER,.437,.005)]:
        line("Tumbler rim", [(CUP_X+rad*cos(tau*i/96),rad*sin(tau*i/96),z)
                             for i in range(97)], thickness, rim_glass)
    return [line("Surface ripple", [(cos(tau*i/N),sin(tau*i/N),0) for i in range(N+1)],
                 .020, ivory) for _ in range(2)]


def tabletop(palette):
    *_, dark = palette
    wood = material("Warm walnut", (.26,.098,.036), roughness=.47)
    nodes = wood.node_tree.nodes
    links = wood.node_tree.links
    coords = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (2,75,10)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 3.4
    color = nodes.new("ShaderNodeValToRGB")
    color.color_ramp.elements[0].color = (.093,.042,.021,1)
    color.color_ramp.elements[1].color = (.28,.132,.067,1)
    links.new(coords.outputs["Generated"], scale.inputs[0])
    links.new(scale.outputs["Vector"], grain.inputs["Vector"])
    links.new(grain.outputs["Fac"], color.inputs[0])
    links.new(color.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])
    shape("Walnut tabletop", (0,0,-.135), (15,10,.25), wood, .09)
    wall = material("Dusk blue wall", (.016,.037,.061), roughness=.9)
    shape("Distant wall", (0,3.3,3), (22,.20,8), wall, 0)
    paper = material("Cream paper", (.48,.385,.23), roughness=.85)
    book = shape("Field notebook", (-1.53,.56,.105), (1.25,.84,.14), dark, .037)
    book.rotation_euler.z = -.24
    leaves = shape("Paper edges", (-1.53,.56,.14), (1.19,.79,.105), paper, .015)
    leaves.rotation_euler.z = -.24
    cover = shape("Upper notebook cover", (-1.53,.56,.20), (1.23,.84,.028), dark, .009)
    cover.rotation_euler.z = -.24


def extra_particles(count, mat, subject):
    return [ball(f"{subject} {i+1}", (0,0,0), (.021,.021,.021), mat, 12) for i in range(count)]


def evaporation(scene, camera, palette, compare):
    teal, gold, ivory, _, _, aqua, dark = palette
    felt = felt_material("Felt close-up", (.18,.009,.036), (.64,.085,.145))
    substrate = felt_material("Wet felt cross section", (.088,.008,.031), (.29,.032,.076))
    vapor = material("Evaporating water", (.23,.73,.87), emission=.55)
    humidity = material("Water already in the air", (.083,.21,.32), emission=.11)
    floor = material("Study backdrop", (.021,.045,.061), roughness=.91)
    shape("Study backdrop", (0,2,2), (16,.15,9), floor, 0)
    origins = (-1.35,1.35) if compare else (0,)
    sets = []
    for x in origins:
        ball("Wet felt in cross section", (x,.06,1.05), (1.01,.34,.46), substrate, 40)
        rng = Random(11)
        for i in range(38):
            fx = (rng.random()-.5)*1.8
            top = 1.095+.40*sqrt(max(0,1-fx**2))
            tip = (x+fx+rng.uniform(-.09,.09),-.13,top+.15+rng.uniform(0,.12))
            line("Absorbent felt fiber", [(x+fx,-.09,top-.055),tip], .018, felt)
        for i in range(7):
            fx = (i-3)*.235
            ball("Water on felt", (x+fx,-.27,1.53-.31*fx**2), (.054,.049,.045), aqua)
        sets.append(extra_particles(7 if compare and x > 0 else 14, vapor, "Water vapor motion"))
    if compare:
        for i in range(20):
            x = 1.35+((i*13)%23-11)*.083
            z = 1.68+((i*17)%29)*.041
            ball("Water already in humid air", (x,.03,z), (.021,)*3, humidity,12)
        letter(scene,"Drier side", "DRY", (-1.35,-.4,.76),.17,ivory)
        letter(scene,"More humid side", "HUMID", (1.35,-.4,.76),.17,ivory)
        line("Divider",[(0,.11,.77),(0,.11,2.72)],.009,teal)
    else:
        for i in range(3):
            arrow("Heat transferred at wet felt", (-1.03+i*.24,.03,1.41),
                  (-1.25+i*.24,.03,2.03), gold)
    aim(camera,(.04,-9,2.26),(0,0,1.72),5.5 if compare else 4.24)

    def pose(t):
        for j, (x, particles) in enumerate(zip(origins,sets,strict=True)):
            speed = .61 if j == 0 else .22
            for i, dot in enumerate(particles):
                f = (t*speed+i*.133) % 1
                dot.location = (x+((i*11)%17-8)*.098+.22*f*f, -.37+i%3*.09,
                                1.47+1.17*f+i%4*.045)
                s = (.015+.018*sin(pi*f)) * smooth((1-f)*10)
                dot.scale = (s,s,s)
    return pose


def mist_material():
    mat = bpy.data.materials.new("Billowing condensed droplets")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes.get("Principled BSDF"))

    def math_node(operation, *values):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, values):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]

    coords = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords, separate.inputs["Vector"])
    x, y, z = separate.outputs
    bend = math_node("MULTIPLY_ADD", math_node("MULTIPLY", z, z), .42, .30)
    dx = math_node("SUBTRACT", x, bend)
    dy = math_node("SUBTRACT", y, .5)
    radial = math_node("ADD", math_node("MULTIPLY", dx, dx), math_node("MULTIPLY", dy, dy))
    radius = math_node("MULTIPLY_ADD", z, .18, .13)
    radial = math_node("DIVIDE", radial, math_node("MULTIPLY", radius, radius))
    taper = math_node("MAXIMUM", 0, math_node("SUBTRACT", 1, radial))
    fade = math_node("MINIMUM", math_node("MULTIPLY", z, 22),
                     math_node("MULTIPLY", math_node("SUBTRACT", 1, z), 1.85))
    noise = nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 3
    links.new(coords, noise.inputs["Vector"])
    density = math_node("MULTIPLY", math_node("SUBTRACT", noise.outputs["Fac"], .39), 4.2)
    density = math_node("MULTIPLY", density, math_node("MULTIPLY", taper, fade))
    volume = nodes.new("ShaderNodeVolumeScatter")
    volume.inputs["Color"].default_value = (.86,.91,1,1)
    volume.inputs["Anisotropy"].default_value = .17
    links.new(density, volume.inputs["Density"])
    links.new(volume.outputs["Volume"], nodes.get("Material Output").inputs["Volume"])
    return mat, noise


def cooling_towers(scene, camera, palette):
    _, gold, ivory, _, _, _, dark = palette
    concrete = surface("Weathered concrete", (.28,.29,.28), 0, .82, grain=(52,52,18),
                       grain_colors=((.14,.15,.15),(.35,.32,.28)), bump=.012)
    rim = material("Tower wind rings", (.30,.30,.28), roughness=.66)
    ground = material("Dusk landscape", (.035,.088,.11), roughness=.88)
    shape("Plant grounds", (0,0,-.19),(100,160,.35),ground,0)
    area(scene,"Light through the mist", (-3,4,7), (-.5,0,3.1), 2300, 4.5, (.84,.89,1))
    mist, noise = mist_material()
    for x,y,h in [(-1.38,0,2.48),(1.25,1.72,2.15)]:
        profile = [(h*i/30,.66+.88*(i/30-.69)**2) for i in range(31)]
        tower = lathe("Natural-draft cooling tower", profile, concrete)
        tower.location = (x,y,0)
        for fraction in (.03,.19,.94,.99):
            z = h*fraction
            radius = .673+.88*(fraction-.69)**2
            line("Concrete ring", [(x+radius*cos(tau*i/N),y+radius*sin(tau*i/N),z)
                                   for i in range(N+1)], .017, rim)
        lip = profile[-1][1]
        opening = lathe("Recessed tower throat", [(h-.35,lip*.86),(h-.06,lip*.94),(h,lip*.97)], dark)
        opening.location = (x,y,0)
        tube("Recessed tower interior",(x,y,h-.39),(x,y,h-.38),lip*.90,dark,64)
        shape("Condensing plume", (x+.39,y+.035,h+.92),(1.92,1.73,1.85),mist,0)
    shape("Plant service building", (1.5,.65,.38),(2.9,.87,.76),dark,.021)
    for i in range(12):
        shape("Distant plant lights", (.24+i*.23,.201,.49),(.067,.018,.033),gold,.006)
    def pose(t):
        aim(camera,(4.8-.13*t,-10.3,3.65),(.13,.4,2.13),8.75)
        noise.inputs["W"].default_value = t*.26
    return pose


SHOTS = ("dusk", "belly", "cup", "section", "evaporation", "pressure",
         "climb", "swing", "mouth", "return", "air", "tower", "epilogue")


def build(index, count):
    kind = SHOTS[index]
    scene, camera = setup("The drinking bird", (.25,.39,.53), .42, background=False)
    scene.render.image_settings.quality = 97
    palette = (material("Dark jade enamel", (.016,.21,.17), .34,.26),
               material("Ochre and brass", (.69,.34,.078), .37,.33),
               material("Warm ivory", (.91,.93,.86), emission=.18),
               material("Ruby working liquid", (.64,.018,.060), .14,.22,.24),
               material("Warm pressure", (1,.37,.09), emission=.69),
               material("Aqua glass edge", (.15,.58,.69), .19,.28,.32),
               material("Deep indigo", (.019,.038,.067), .11,.43))
    key = area(scene,"Warm vertical softbox", (-3.4,-4.7,5.4), (0,0,2), 590, 2.5, (1,.83,.66))
    key.data.size_y = 4.2
    rim = area(scene,"Cool glass rim light", (2.6,1.8,4.4), (0,0,1.8), 710, 1.5, (.65,.82,1))
    rim.data.size_y = 4.0
    area(scene,"Soft frontal bounce", (1,-5,2.9), (0,0,1.8), 136, 4.1, (.91,.96,1))
    if kind in {"evaporation","air","tower"}:
        effect = cooling_towers(scene,camera,palette) if kind == "tower" else evaporation(scene,camera,palette,kind=="air")
        def pose(t):
            scene["progress"] = t
            effect(t)
        return scene, pose

    section = kind in {"section","pressure","climb","swing","mouth","return"}
    if section:
        wall = material("Section background", (.021,.058,.093), roughness=.96)
        shape("Section backdrop", (0,1.6,3), (18,.14,10), wall, 0)
        shape("Section floor", (0,0,-.115), (18,8,.20), wall, .04)
    else:
        tabletop(palette)
        area(scene,"Backdrop pool of blue", (.8,.65,3.35), (.8,3.2,3.35), 173, 4.1, (.49,.70,1))
    pivot, liquid, meniscus, column, head_liquid = bird_model(scene,section,palette)
    ripples = cup(palette) if kind in {"dusk","cup","swing","return","epilogue"} else []
    warm, cool = palette[4:6]
    accents = []
    if kind == "pressure":
        for y, z, direction, color in [(-.53,1.33,1,warm),(-.40,3.41,-1,cool)]:
            for i in range(4):
                x = -.24+i*.16
                accents.append(arrow("Relative pressure", (x,y,z-.134*direction),
                                     (x,y,z+.14*direction), color, .010))
    bubbles = extra_particles(5, cool, "Vapor through exposed tube") if kind == "mouth" else []
    seconds = count/30
    cameras = {
        "dusk": ((2.55,-10.2,3.65), (.35,0,1.85),7.33),
        "belly": ((4.0,-7.9,2.60), (.02,0,1.56),2.60),
        "cup": ((3.1,-8.5,3.45), (.88,0,2.02),3.28),
        "section": ((.03,-9,3.18), (.2,0,2.32),5.02),
        "pressure": ((.03,-9,3.48), (.19,0,2.43),4.58),
        "climb": ((.03,-9,2.87), (.13,0,2.33),3.54),
        "swing": ((.03,-9,2.93), (.15,0,2.01),4.5),
        "mouth": ((.0,-9,2.22), (-.7,0,1.96),2.28),
        "return": ((.15,-9,2.96), (.19,0,1.99),4.5),
        "epilogue": ((3.5,-10,3.7), (.32,0,1.93),5.18),
    }
    eye, target, width = cameras[kind]
    aim(camera,eye,target,width)

    def cycle(t):
        if kind == "dusk":
            return (ramp(t,.20,1.39)-ramp(t,1.66,2.63),
                    .88*(1-ramp(t,1.58,2.43)),1.39)
        if kind == "cup":
            return (.99-.33*ramp(t,.78,2.55)-.66*ramp(t,2.55,4.15), 0,.08)
        if kind == "pressure":
            return (0,.43*ramp(t,seconds*.44,seconds),99)
        if kind == "climb":
            return (0,.43+.52*ramp(t,.15,seconds*.84),99)
        if kind == "swing":
            return (.69*ramp(t,.62,seconds*.96),.95,99)
        if kind == "mouth":
            return (.69+.31*ramp(t,.13,1.66),.95-.24*ramp(t,2.26,seconds),99)
        if kind == "return":
            return (1-ramp(t,.98,3.73),.71*(1-ramp(t,.13,2.70)),0)
        if kind == "epilogue":
            return (ramp(t,seconds-4.25,seconds-2.45)-ramp(t,seconds-2.07,seconds-.69),
                    .96*ramp(t,1.3,seconds-3.95)*(1-ramp(t,seconds-2.25,seconds-.99)),
                    seconds-2.45)
        return (0,0,99)

    def pose(t):
        lean, rise, touch = cycle(t)
        angle = 1.34*lean
        rotation = Matrix.Rotation(angle,3,"Y")
        center = Vector((0,0,PIVOT))+rotation@Vector((0,0,BELLY))
        depth = -.088-.102*rise
        pivot.rotation_euler.y = angle
        meniscus.location = (center.x,center.y,center.z+depth)
        for vertex, xyz in zip(liquid.data.vertices, fill_vertices(center,depth), strict=True):
            vertex.co = xyz
        liquid.data.update()
        lower = max(MOUTH,BELLY+depth/max(.215,cos(angle)))
        length = max(.003,(HEAD-.23-lower)*rise)
        column.location.z = lower + length/2
        column.scale.z = length
        column.hide_render = rise <= .01
        head_liquid.scale = (.22*rise**3,.14*rise**3,.11*rise**3)
        head_liquid.hide_render = rise < .55
        for i, ripple in enumerate(ripples):
            age = t-touch-i*.19
            r = max(.025,min(.33,.06+.22*age))
            ripple.scale = (r,r,r)
            ripple.location = (CUP_X,0,WATER+.006+.001*i)
            ripple.hide_render = not 0 <= age < 1.02
        for i, accent in enumerate(accents):
            accent.hide_render = t < .17+.13*(i%4)
        for i, dot in enumerate(bubbles):
            f = (t-1.09-i*.16)*.66
            dot.hide_render = not 0 <= f < 1
            dot.location = Vector((0,0,PIVOT))+rotation@Vector((-.019,-.095,MOUTH+.66*max(f,0)))
        if kind == "belly":
            aim(camera,eye,target,width-.23*ramp(t,0,seconds))
        elif kind == "mouth":
            mouth_x = MOUTH*sin(angle)
            aim(camera,eye,(mouth_x+.25,0,2.0),width)
        scene["progress"] = t

    return scene, pose


if __name__ == "__main__":
    render(build)
