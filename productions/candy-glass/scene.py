"""Original three-dimensional food photography and qualitative material models."""
import argparse
import json
from math import cos, pi, sin, sqrt
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, render_settings, studio_world, surface


def ease(value):
    value = min(1, max(0, value))
    return value * value * (3 - 2 * value)


def mesh(name, points, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def ball(name, position, radius, material, detail=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=radius, location=position)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = detail > 2
    return obj


def block(name, position, size, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Rounded edges", "BEVEL")
    bevel.width, bevel.segments = .05, 3
    obj.modifiers.new("Corner normals", "WEIGHTED_NORMAL")
    return obj


def cylinder(name, start, end, radius, material, vertices=40):
    start, end = Vector(start), Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=(end-start).length,
                                       location=(start+end)/2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = (end-start).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def ribbon(name, points, radius, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", radius, 3
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, position in zip(spline.points, points):
        point.co = (*position, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def parent(name, objects, position):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    for child in objects:
        child.parent = obj
    obj.location = position
    return obj


def crystal_grains(name, center, radius, material, seed):
    rng = random.Random(seed)
    points, kernels, faces = [], [], []
    for i in range(720):
        z = 2 * (i + .5) / 720 - 1
        phi = i * 2.39996
        direction = Vector((sqrt(1-z*z)*cos(phi), sqrt(1-z*z)*sin(phi), z))
        location = Vector(center) + direction * (radius - .005 + rng.uniform(-.006,.012))
        unit = rng.uniform(.013, .048)
        axes = direction.to_track_quat("Z", "Y").to_matrix()
        offset = len(points)
        shape = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,.82),(0,0,-.68))
        points.extend(location + axes @ Vector(point) * unit for point in shape)
        kernels.extend([location] * len(shape))
        faces.extend(tuple(offset+j for j in face) for face in
                     ((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)))
    obj = mesh(name, points, faces, material)
    obj.shape_key_add(name="Grown")
    collapsed = obj.shape_key_add(name="Nuclei")
    for vertex, kernel in zip(collapsed.data, kernels):
        vertex.co = kernel
    return obj


def fruit(name, center, radius, material, seed):
    obj = ball(name, center, radius, material, 5)
    for vertex in obj.data.vertices:
        x, y, z = vertex.co / radius
        ripple = 1 + .018 * sin(8*x+seed) * cos(6*y+5*z)
        vertex.co *= ripple
        vertex.co.z *= .94
    return obj


def skewer(name, pos, coating, mats, *, vertical=False):
    objects = [cylinder(name + " bamboo", (-2.34,0,0), (1.65,0,0), .060, mats["wood"])]
    for i, x in enumerate((-.94,0,.94)):
        r = (.49,.46,.48)[i]
        center = (x,0,0)
        objects.append(fruit(name + " fruit", center, r, mats[coating], i * 1.7))
        if coating == "snow":
            objects.append(crystal_grains(name + " sugar crystals", center, r, mats["grain"], i))
        if coating in ("raw", "glaze"):
            dimple = ball(name + " calyx", (x+.04,-r+.012,.054), .059, mats["calyx"], 2)
            dimple.scale = (1, .26, .76)
            objects.append(dimple)
    obj = parent(name, objects, pos)
    if vertical:
        obj.rotation_euler.y = -.56
        obj.rotation_euler.z = -.09
    return obj


def table(mats):
    block("Blue-green ceramic counter", (0,0,-.22), (200,200,.42), mats["table"])


def plate(name, x, y, radius, mats):
    cylinder(name, (x,y,0), (x,y,.10), radius, mats["plate"], 72)
    return ribbon(name + " rim", [(x+radius*.963*cos(i*pi/48), y+radius*.963*sin(i*pi/48), .10)
                                  for i in range(97)], .033, mats["rim"])


def pair(mats, closing=False):
    table(mats)
    plate("Matte blue ceramic plate", 0, .1, 2.98, mats)
    a = skewer("Tanghulu", (.17,-.59,.65), "glaze", mats)
    b = skewer("Snow hawthorn", (-.12,.67,.65), "snow", mats)
    a.rotation_euler.z = -.13
    b.rotation_euler.z = .11
    if closing:
        return lambda p: None
    # The small sugar patch sits beyond the glossy fruit silhouette.
    center = Vector((1.34,-.84,1.018))
    hammer = cylinder("Tasting probe", (0,0,0), (0,0,.75), .043, mats["steel"])
    shards = []
    pieces = (
        ((-.11,-.03,0),(.05,-.07,0),(-.015,.11,.01)),
        ((.05,-.07,0),(.11,.085,.02),(-.015,.11,.01)),
        ((-.11,-.03,0),(-.015,.11,.01),(-.13,.10,.022)),
    )
    for i, points in enumerate(pieces):
        obj = mesh(f"Amber shard {i}", points, [(0,1,2)], mats["amber"])
        obj.modifiers.new("Thin shell thickness", "SOLIDIFY").thickness = .024
        shards.append(obj)

    def pose(p):
        contact = ease((p - .022) / .098)
        flight = ease((p - .12) / .13)
        hammer["released"] = float(p >= .12)
        probe = center + Vector((0,0,.42*(1-contact)+.75*flight))
        hammer.location = probe + Vector((0,0,.375))
        for i, obj in enumerate(shards):
            direction = Vector(((i-1)*.28,-.31-i*.055,-.66))
            obj.location = center + direction * flight + Vector((0,0,.16*sin(pi*flight)))
            obj.rotation_euler = (flight*(2+i),flight*(i-.65),flight*i)
    return pose


def dip(mats):
    table(mats)
    cylinder("Copper pan body", (0,0,.08), (0,0,.86), 1.77, mats["copper"], 72)
    cylinder("Syrup surface", (0,0,.80), (0,0,.90), 1.68, mats["amber"], 72)
    ribbon("Pan lip", [(1.75*cos(i*pi/48),1.75*sin(i*pi/48),.98) for i in range(97)],
           .073,mats["steel"])
    cylinder("Pan handle", (1.65,0,.75), (3.55,0,.86), .115, mats["wood"])
    tray = block("Stone cooling slab", (0,2.58,.08), (3.4,1.1,.20), mats["plate"])
    tray.rotation_euler.z = -.07
    raw = skewer("Fruit entering syrup", (0,0,0), "raw", mats)
    coated = skewer("Fruit carrying a thin coat", (0,0,0), "glaze", mats)
    drops = [ball("Drip from coating", (0,0,0), .065, mats["amber"], 3) for _ in range(3)]
    ripples = []
    for i in range(3):
        ring = ribbon("Syrup ripple", [(cos(j*pi/32),sin(j*pi/32),0) for j in range(65)],
                      .020,mats["amber"])
        ripples.append(ring)

    def pose(p):
        into = ease((p-.13)/.17)
        roll = ease((p-.31)/.16)
        lift = ease((p-.47)/.21)
        location = (0,-1.22+1.63*into+.81*roll, 2.02-1.01*into+1.29*lift)
        for obj in (raw, coated):
            obj.location = location
            obj.rotation_euler.x = 1.5*roll
            for child in obj.children:
                child.hide_render = (roll >= .53) if obj == raw else (roll < .53)
        for i, obj in enumerate(drops):
            fall = ease((p-.53-i*.035)/.10)
            obj.location = ((i-1)*.93, location[1]-.08, location[2]-.46-(location[2]-1.36)*fall)
            obj.scale = (.64,.64,1.7-.65*fall)
            obj.hide_render = fall in (0,1)
        for i, obj in enumerate(ripples):
            expanding = ease((p-.25-i*.065)/.19)
            obj.hide_render = expanding in (0,1)
            obj.scale = (.14+.78*expanding,.08+.30*expanding,1)
            obj.location = (0,location[1],.905)
    return pose


def structure(mats):
    table(mats)
    # Each marker represents one sucrose molecule. Positions are illustrative.
    rng = random.Random(13)
    points = [(x*.53,y*.54,z*.48) for z in range(3) for y in range(-2,3) for x in range(-3,4)]
    cells = []
    for i, (x,y,z) in enumerate(points):
        base = Vector((x,y,z+.49))
        disorder = Vector([rng.uniform(-.20,.20) for _ in range(3)])
        palette = (mats["amber"], mats["honey"], mats["gold"])
        obj = ball("Sucrose marker", base, .154, palette[i%3])
        cells.append((obj, base, disorder, rng.uniform(0,2*pi)))
    block("Inset deck", (0,0,.04),(4.30,3.23,.15), mats["plate"])
    def pose(p):
        settling = ease((p-.11)/.45)
        for obj, base, disorder, angle in cells:
            wiggle = .11*(1-settling)*sin(p*18+angle)
            obj.location = base + disorder
            obj.location.z += wiggle
            obj.rotation_euler.z = angle
    return pose


def grain_optics(mats):
    table(mats)
    block("Inset deck", (0,0,.04),(4.60,3.23,.15), mats["plate"])
    rng = random.Random(36)
    for x, y, z in ((-.65,-.77,.62),(-.23,.05,.69),(-.49,.90,.64),
                    (.43,-.57,.70),(.71,.38,.68),(1.18,-.04,.64)):
        grain = ball("Faceted sugar grain", (x,y,z), rng.uniform(.46,.58), mats["grain"], 1)
        grain.scale = (1.07,.91,1.12)
        grain.rotation_euler = [rng.uniform(-.65,.65) for _ in range(3)]
        for polygon in grain.data.polygons:
            polygon.use_smooth = False
    paths = (
        ((-2.3,-.90,.71),(-1.05,-.90,.71),(-.38,-.68,1.04),(.15,-1.43,1.40)),
        ((-2.3,-.08,.79),(-.65,-.08,.79),(-.04,.03,1.05),(.55,-.24,1.83)),
        ((-2.3,.84,.63),(-.94,.84,.63),(-.31,.83,.93),(1.75,1.25,1.19)),
    )
    rays = [ribbon("Light through grain and air", points, .028, mats["light"]) for points in paths]

    def pose(p):
        for i, ray in enumerate(rays):
            ray.data.bevel_factor_end = ease((p-.11-i*.13)/.37)
    return pose


def humidity(mats):
    table(mats)
    for name, x in (("Dry side", -1.63), ("Humid side", 1.63)):
        block(name + " tray", (x,0,.12),(2.91,2.45,.24),mats["plate"])
        obj = skewer(name + " sample", (x+.12,0,.80),"glaze",mats)
        obj.scale = (.65,.65,.65)
        for dx in (-1.36,1.36):
            for y in (-1.09,1.09):
                cylinder(name + " enclosure upright", (x+dx,y,.24), (x+dx,y,1.88),
                         .022,mats["rim"])
        for y in (-1.09,1.09):
            ribbon(name + " enclosure top", [(x-1.36,y,1.88),(x+1.36,y,1.88)],.021,mats["rim"])
        for dx in (-1.36,1.36):
            ribbon(name + " enclosure side",[(x+dx,-1.09,1.88),(x+dx,1.09,1.88)],.021,mats["rim"])
    rng = random.Random(24)
    droplets = [(ball("Water vapor marker", (0,0,0), .067, mats["water"], 3),
                 Vector((rng.uniform(.62,2.71),rng.uniform(-1,1),rng.uniform(1.28,1.79))),
                 rng.uniform(.24,.62)) for i in range(22)]
    dry = ball("Sparse dry-side vapor", (-1.8,.25,1.47),.053,mats["water"],3)

    def pose(p):
        dry.location.z = 1.47+.06*sin(p*8)
        for obj, begin, onset in droplets:
            drift = ease((p-onset)/.20)
            finish = Vector((1.68+(begin.x-1.68)*.46,begin.y*.3,1.13))
            obj.location = begin.lerp(finish,drift)
            obj.hide_render = p < onset or drift >= 1
    return pose


def response(mats):
    table(mats)
    for x in (-1.49,1.49):
        plate("Sample dish",x,.02,1.15,mats)
        fruit("Coated hawthorn", (x,0,.74),.69,mats["glaze"],x)
    probes = [cylinder(name,(0,0,0),(0,0,.77),.053,mats["steel"])
              for name in ("Dry probe","Damp probe")]
    amber = mats["amber"]
    fragment = mesh("Dry fractured flake", [(-.15,0,0),(.12,0,.025),(.09,.21,.0),(-.05,.17,.09)],
                    [(0,1,2,3)],amber)
    fragment.modifiers.new("Finite shell thickness", "SOLIDIFY").thickness = .035
    strand = ribbon("Sticky sugar filament",[(0,0,0)]*18,.022,amber)

    def pose(p):
        touch = ease((p-.52)/.095)
        release = ease((p-.62)/.215)
        height = 1.42+.52*(1-touch)+.59*release
        for obj, x in zip(probes, (-1.49,1.49)):
            obj.location = (x,-.087,height+.385)
        fragment.location = (-1.49-.33*release,-.08-.56*release,1.405-1.27*release)
        fragment.rotation_euler.y = -2.7*release
        strand.hide_render = p < .62
        for i, point in enumerate(strand.data.splines[0].points):
            fraction = i/17
            point.co = (1.49+.07*sin(fraction*pi)*release,-.087,
                        1.40+(height-1.40)*fraction,1)
            point.radius = (1-.43*sin(fraction*pi)*release)
    return pose


def white_coating(mats):
    table(mats)
    plate("Warm serving dish", 0,0,2.16,mats)
    snow = skewer("Cooling and tumbling snow hawthorn", (.28,0,.83),"snow",mats)
    raw = skewer("Hawthorn under crystal layer", (.28,0,.83),"raw",mats)
    spoon = cylinder("Bamboo paddle handle", (0,0,0),(2.4,0,.14),.055,mats["wood"])
    head = ball("Bamboo paddle blade", (0,0,0),.33,mats["wood"],3)
    head.scale = (1.32,.71,.16)
    paddle = parent("Mixing paddle", [spoon,head], (0,0,0))
    sugar = [obj for obj in snow.children if "crystals" in obj.name]
    for obj in snow.children:
        if "crystals" not in obj.name:
            obj.hide_render = True
    def pose(p):
        turn = ease((p-.07)/.84)
        roll = .56*sin(turn*2*pi)
        paddle.location = (-1.65,.29+.45*sin(turn*2*pi),.40)
        paddle.rotation_euler.z = .58*sin(turn*2*pi)
        for obj in (snow,raw):
            obj.location.z = .70+.12*sin(pi*turn)
            obj.rotation_euler.x = roll
        for i, obj in enumerate(sugar):
            show = ease((p-.16-i*.09)/.39)
            obj.hide_render = show < .035
            obj.data.shape_keys.key_blocks["Nuclei"].value = 1-show
        for obj in raw.children:
            if "calyx" not in obj.name and "bamboo" not in obj.name:
                obj.data.materials[0] = mats["snow" if turn > .80 else "raw"]
    return pose


STAGES = (
    ((-.3,-8.4,6.1),(0,.04,.60),5.48,pair),
    ((.85,-9.1,6.55),(0,.31,1.30),6.62,dip),
    ((4.0,-7.9,5.02),(0,0,.89),5.70,structure),
    ((.6,-8.1,6.8),(0,.02,.60),5.42,white_coating),
    ((2.05,-8.0,5.0),(0,0,1.02),5.60,grain_optics),
    ((.37,-9.3,5.2),(0,0,.92),7.65,humidity),
    ((.0,-9.1,4.7),(0,0,1.04),5.78,response),
    ((-1.24,-8.1,7.25),(0,.10,.66),5.72,lambda mats: pair(mats, closing=True)),
)


def build(index, count):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene["candy_stage"] = index
    scene["candy_frames"] = count
    mats = {name:surface(name,color,metal,rough) for name,color,metal,rough in [
        ("table",(.029,.12,.127),.05,.34),("plate",(.043,.174,.207),.22,.24),
        ("rim",(.29,.56,.59),.53,.22),("wood",(.48,.25,.083),0,.54),
        ("steel",(.47,.60,.66),.79,.22),("copper",(.46,.185,.060),.66,.27),
        ("amber",(.78,.25,.026),.15,.18),("honey",(.80,.39,.055),.07,.33),
        ("gold",(.95,.56,.13),.1,.28),("snow",(.81,.74,.57),0,.79),
        ("grain",(.97,.93,.82),.03,.49),("calyx",(.095,.013,.006),.13,.44),
        ("water",(.069,.51,.97),.25,.20),("light",(.95,.90,.61),0,.17),
    ]}
    colors = ((.24,.018,.008),(.67,.046,.022))
    mats["raw"] = surface("Natural hawthorn",colors[0],0,.43,grain=(24,24,30),grain_colors=colors,bump=.022)
    mats["glaze"] = surface("Red fruit seen under clear glossy sugar",colors[0],0,.20,
                             grain=(12,12,11),grain_colors=colors,bump=.009)
    glaze = mats["glaze"].node_tree.nodes.get("Principled BSDF")
    glaze.inputs["Coat Weight"].default_value = 1
    glaze.inputs["Coat Roughness"].default_value = .098
    light = mats["light"].node_tree.nodes.get("Principled BSDF")
    light.inputs["Emission Color"].default_value = (1,.86,.46,1)
    light.inputs["Emission Strength"].default_value = 1.7
    render_settings(scene,"BLENDER_EEVEE",1920,1080,8)
    studio_world(scene,(.12,.22,.25),.51)
    area(scene,"Warm pastry softbox",(-2.6,-4.3,6.0),(0,0,.5),1100,(4.5,2.4),(1,.81,.61))
    area(scene,"Window strip",(.5,3.8,4.8),(0,0,.67),1650,(5.2,.95),(.73,.91,1))
    area(scene,"Bounce",(5,-.8,2.8),(0,0,.65),390,(2.7,4.4),(.72,.92,1))
    location,target,scale,stage = STAGES[index]
    action = stage(mats)
    lens = bpy.data.cameras.new("Close view")
    lens.type = "ORTHO"
    camera = bpy.data.objects.new("Close view",lens)
    scene.collection.objects.link(camera)
    scene.camera = camera

    def pose(seconds):
        p = seconds*30/max(1,count-1)
        action(p)
        if index == 0:
            close = ease(p/.07) * (1-ease((p-.29)/.24))
            move = ease((p-.15)/.20)
        else:
            close = 0
            move = ease((p-.12)/.73)
        lens.ortho_scale = scale*(1-.085*move-.20*close)
        camera.location = Vector(location) + Vector((.21,-.08,.11))*move
        view_point = Vector(target) + Vector((.50,-.14,.05))*close
        camera.rotation_euler = (view_point-camera.location).to_track_quat("-Z","Y").to_euler()
    return scene, pose


# Moving portions are sampled on the Blender time axis; held portions share frames.
ACTIVE = ((0,.53),(.13,.68),(.09,.85),(.07,.91),(.09,.86),(.12,.85),(.12,.85),(.12,.85))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot, count)
    if checker := globals().get("check_mechanics"):
        if checker(scene, pose, count, lambda _: {}, model=lambda _: None):
            return
    scene.render.resolution_percentage = 45 if args.preview else 100
    scene.eevee.taa_render_samples = 4 if args.preview else 8
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True,exist_ok=True)
    first,last = (round(x*(count-1)) for x in ACTIVE[args.shot])
    rendered = {}
    for frame in range(0,count,4 if args.preview else 1):
        out = directory / f"{frame:05d}.jpg"
        source = min(max(frame,first),last)
        if out.exists():
            rendered[source] = out
            continue
        if source in rendered:
            out.hardlink_to(rendered[source])
        else:
            pose(source/30)
            scene.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)
        rendered[source] = out


if __name__ == "__main__":
    main()
