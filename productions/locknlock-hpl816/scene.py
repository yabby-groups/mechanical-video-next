"""Original sectional reconstruction and studio animation of the HPL816."""
import argparse
import importlib.util
import json
from math import cos, pi, sin
from pathlib import Path
from shutil import copyfile
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

NEIGHBOR = Path(__file__).resolve().parents[1] / "quarter-turn-faucet" / "scene.py"
spec = importlib.util.spec_from_file_location("studio", NEIGHBOR)
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)

FPS = 30
HALF_X, HALF_Y, CORNER = 3.78, 2.44, .44
CLOSED, FREE = 1.475, 1.605
BOX_TOP, FLANGE_BOTTOM = 1.22, 1.04
PIVOT_OUT, PIVOT_Z = .46, .015
TAB = ((-.061,.045),(.057,.045),(.068,-.51),(.015,-.61),
       (-.10,-.59),(-.33,-.495),(-.33,-.450),(-.070,-.450))
# Positive offsets point toward the outside of the box.
RIM = ((-.12,1.02),(.015,1.02),(.04,1.04),(.27,1.04),(.27,1.16),
       (.23,1.20),(.08,1.22),(-.075,1.22),(-.12,1.17))
SEAL = (
    ((-.075,0),(.075,0),(.119,-.043),(.119,-.318),(.083,-.385),
     (-.083,-.385),(-.119,-.318),(-.119,-.043)),
    ((-.066,-.065),(-.066,-.167),(.066,-.167),(.066,-.065)),
    ((-.066,-.204),(-.066,-.315),(.066,-.315),(.066,-.204)),
)


def outline(removed=None):
    """Clockwise from the section through the front, around the visible box."""
    points = [(0, -HALF_Y, 0, -1)]
    for cx, cy, first in ((HALF_X-CORNER,-HALF_Y+CORNER,-pi/2),
                          (HALF_X-CORNER,HALF_Y-CORNER,0),
                          (-HALF_X+CORNER,HALF_Y-CORNER,pi/2),
                          (-HALF_X+CORNER,-HALF_Y+CORNER,pi)):
        for step in range(13):
            a = first + (pi/2)*step/12
            points.append((cx+CORNER*cos(a), cy+CORNER*sin(a), cos(a), sin(a)))
    if removed is not None:
        points.append((removed, -HALF_Y, 0, -1))
    return points


def sweep(name, profile, path, finish, parent=None, *, cut=False, warp=False):
    """Sweep the section and terminate its exposed end with the actual profile."""
    loops = [Vector((r,z,0)) for r,z in profile[0]]
    polygons = [loops] + [[Vector((r,z,0)) for r,z in loop] for loop in profile[1:]]
    flat = [p for loop in polygons for p in loop]
    rows = len(flat)
    vertices, faces = [], []
    for x,y,nx,ny in path:
        vertices.extend((x+r*nx, y+r*ny,z) for r,z,_ in flat)
    edge = 0
    for loop in polygons:
        for col in range(len(path)-int(cut)):
            a = col*rows
            b = ((col+1) % len(path))*rows
            for j in range(len(loop)):
                i, k = edge+j, edge+(j+1)%len(loop)
                faces.append((a+i,b+i,b+k,a+k))
        edge += len(loop)
    boundary = len(faces)
    if cut:
        for triangle in tessellate_polygon(polygons):
            indices = tuple(triangle)
            faces.extend((indices[::-1], tuple((len(path)-1)*rows+i for i in indices)))
    obj = studio.surface(name, vertices, faces, finish, parent)
    for face in obj.data.polygons[:boundary]:
        face.use_smooth = True
    if warp:
        obj.shape_key_add(name="Plane")
        raised = obj.shape_key_add(name="Raised by debris")
        raised.slider_max = 2
        for point in raised.data:
            x,y,_ = point.co
            influence = max(0,1-abs(x)/.82)**1.4 if y < -2.06 else 0
            point.co.z += .26*influence
    return obj


def slab(name, path, offset, bottom, top, finish, parent=None):
    vertices = [(x+nx*offset,y+ny*offset,z) for z in (bottom,top) for x,y,nx,ny in path]
    n = len(path)
    faces = [tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return studio.bevel(studio.surface(name,vertices,faces,finish,parent), .033)


def tab(name, low, high, finish, parent, profile=TAB):
    vertices = [(x,-r,z) for x in (low,high) for r,z in profile]
    n = len(profile)
    faces = [tuple(range(n)), tuple(range(2*n-1,n-1,-1))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return studio.bevel(studio.surface(name,vertices,faces,finish,parent), .009)


def pp(name, color, transparent):
    finish = studio.material(name, color, roughness=.26)
    nt = finish.node_tree
    shader = nt.nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = .23
    if transparent:
        blend = nt.nodes.new("ShaderNodeMixShader")
        blend.inputs[0].default_value = transparent
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(shader.outputs[0],blend.inputs[1])
        nt.links.new(clear.outputs[0],blend.inputs[2])
        nt.links.new(blend.outputs[0],nt.nodes.get("Material Output").inputs[0])
    return finish


def finishes(section):
    return {
        "body": pp("Molded PP box", (.34,.47,.56), 0 if section else .54),
        "lid": pp("Molded PP lid", (.55,.73,.79), 0 if section else .31),
        "rim": pp("Upper edge of box", (.71,.79,.79) if section else (.46,.65,.74), 0),
        "tab": pp("Latch flap", (.92,.34,.095) if section else (.61,.75,.78), 0),
        "seal": studio.material("Blue silicone", (.015,.27,.87), roughness=.33),
        "highlight": studio.material("Contact line", (.04,.89,1), glow=.55),
        "force": studio.material("Force vectors", (1,.55,.105), glow=.75),
        "crumb": studio.material("Hard crumb", (.82,.21,.044), roughness=.62),
        "water": studio.material("Water path", (.075,.69,.96), roughness=.17, glow=.5),
    }


def box(section, f, *, debris=False, material_detail=False):
    path = outline(-2.90 if section else None)
    if debris:
        path = [(i*.04,-HALF_Y,0,-1) for i in range(67)]
    if material_detail:
        path = [(0,-HALF_Y,0,-1),(2,-HALF_Y,0,-1)]
    floor = outline()
    if not (debris or material_detail):
        slab("Box floor",floor,-.30,.02,.135,f["body"])
    body = sweep("Box wall", (((-.04,1.14),(-.23,.15),(-.34,.10),
                               (-.39,.15),(-.19,1.17)),), path,f["body"],cut=section)
    rim = sweep("Box flange",(RIM,),path,f["rim"],cut=section)

    lid = studio.group("Lid")
    channel = (((-.21,.025),(-.12,.025),(-.12,-.13),(-.21,-.13)),)
    sweep("Inside groove wall",channel,path,f["lid"],lid,cut=section,warp=debris)
    outside = (((.120,.025),(.355,.025),(.39,-.04),(.32,-.135),(.12,-.135)),)
    sweep("Outside groove wall",outside,path,f["lid"],lid,cut=section,warp=debris)
    if debris or material_detail:
        sweep("Groove roof", (((-.50,0),(.365,0),(.365,.07),(-.5,.07)),),
              path,f["lid"],lid,cut=True,warp=debris)
    else:
        slab("Lid plate",path,.31,0,.119,f["lid"],lid)
        slab("Inset lid panel",path,-.22,.11,.147,f["lid"],lid)

    mount = studio.group("Seal mount",parent=lid)
    gasket = sweep("Gasket",SEAL,path,f["seal"],mount,cut=section,warp=debris)
    pivots = []
    if not (debris or material_detail):
        sides = ((0,-HALF_Y,0,1.10), (HALF_X,0,pi/2,.82),
                 (0,HALF_Y,pi,1.10), (-HALF_X,0,-pi/2,.82))
        for i,(x,y,angle,width) in enumerate(sides):
            axis = studio.group(f"Side {i+1}", (x,y,0),lid)
            axis.rotation_euler.z = angle
            pivot = studio.group(f"Hinge {i+1}",(0,-PIVOT_OUT,PIVOT_Z),axis)
            pivots.append(pivot)
            low = 0 if i == 0 and section else -width
            studio.block(f"Hinge web {i+1}",((low+width)/2,-.38,.038),
                         (width-low,.15,.095),f["lid"],axis,edge=.037)
            if section:
                tab(f"Latch {i+1}",low,width,f["tab"],pivot)
            else:
                shell = (*TAB[:4],(-.070,-.59),TAB[-1])
                tab(f"Latch face {i+1}",low,width,f["tab"],pivot,shell)
                ear = ((-.066,-.440),(-.066,-.60),*TAB[4:7],(-.066,-.450))
                for j, center in enumerate((-width*.50,width*.50)):
                    tab(f"Latch {i+1}.{j+1}",center-.17,center+.17,f["tab"],pivot,ear)
            if not section:
                for grip in (-.31,-.12,.12,.31):
                    studio.block("Grip rib",(grip,-.069,-.36),(.075,.026,.16),
                                 f["tab"],pivot,edge=.012)
    return lid,mount,gasket,pivots


def set_state(parts, height, angles, *, gap=None):
    lid,mount,_,pivots = parts
    lid.location.z = height
    mount.scale.z = min(1,(height-BOX_TOP)/.385) if gap is None else gap
    for pivot, angle in zip(pivots, angles):
        pivot.rotation_euler.x = -angle


def latch_state(close, release, start_angle=.76):
    angle = start_angle*(1-close+release)
    # The lid settles while the claw is still outside the flange.
    clearance = studio.ease(angle, .38, .72)
    return CLOSED + (FREE-CLOSED)*clearance, angle


def arrow(name, start, end, finish):
    start,end = Vector(start),Vector(end)
    shoulder = end.lerp(start,.31)
    shaft = studio.pipe(name+" shaft",[start,shoulder],.022,finish)
    bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=.055,radius2=0,
                                  depth=(end-shoulder).length,location=(end+shoulder)/2)
    head = bpy.context.object
    head.name = name+" arrow"
    head.rotation_euler = (end-shoulder).to_track_quat("Z","Y").to_euler()
    head.data.materials.append(finish)
    return [shaft,head]


def visible(objects, enabled):
    for obj in objects:
        obj.hide_render = not enabled


def picture_state(scene):
    # The poses change transforms, visibility, shape weights and the camera scale.
    objects = []
    for obj in scene.objects:
        shapes = obj.data.shape_keys if obj.type == "MESH" else None
        weights = tuple(key.value for key in shapes.key_blocks) if shapes else ()
        objects.append((tuple(obj.location), tuple(obj.rotation_euler), tuple(obj.scale),
                        obj.hide_render, weights))
    return tuple(objects), scene.camera.data.ortho_scale


def view(shot, total):
    scene,cam = studio.setup(shot)
    scene.eevee.taa_render_samples = 12
    scene.view_settings.exposure = -.42
    f = finishes(shot not in (2,9,10))
    section = shot not in (2,9,10)
    debris = shot in (11,12,15)
    parts = box(section,f,debris=debris,material_detail=shot in (8,14))
    lid,mount,gasket,pivots = parts
    if shot != 8:
        studio.block("Studio plinth",(0,0,-.17),(200,200,.26),
                     studio.material("Midnight backdrop",(.022,.047,.065),roughness=.58))
    if shot == 6:
        vectors = [
            arrow("Box pushes seal upward",(-.07,-2.43,1.01),(-.07,-2.43,1.36),f["force"]),
            arrow("Seal pushes lid upward",(-.08,-2.40,1.48),(-.08,-2.40,1.81),f["force"]),
            arrow("Lid pulls latch",(-.12,-2.91,1.05),(-.12,-2.91,1.38),f["force"]),
            arrow("Rim restrains hook",(-.12,-2.68,1.13),(-.12,-2.68,.80),f["force"]),
        ]
    if shot == 10:
        band = studio.material("Displayed sealing band", (.008,.105,.78), roughness=.48, glow=.22)
        closed_line = outline()
        contact = studio.pipe("Continuous sealing band",[(x,y,BOX_TOP+.019) for x,y,nx,ny in
                                   [*closed_line,closed_line[0]]],.075,band)
        # Expose the mating plane while retaining the rim and the four latch points.
        lid_skin = [scene.objects[name] for name in (
            "Lid plate", "Inset lid panel", "Inside groove wall", "Outside groove wall", "Gasket",
        )]
    if shot in (9,10):
        for i in range(1,5):
            scene.objects[f"Latch face {i}"].data.materials[0] = pp(f"Flap {i}",(.68,.25,.065),0)
    if debris:
        crumb = studio.bead("Debris",(.015,-2.47,1.35),.078,f["crumb"])
        crumb.scale = (1.43,.83,1.67)
        route = studio.pipe("Possible route",[(.31,-2.13,1.267),(.295,-2.35,1.267),
                             (.29,-2.55,1.267),(.28,-2.70,1.267),(.28,-2.81,1.15)],
                            .016,f["water"])
        droplet = studio.bead("Path marker",(.31,-2.13,1.267),.039,f["water"])
    if shot in (0,1):
        gauge = [
            studio.pipe("Fixed rim datum",[(-.08,-2.60,BOX_TOP),(-.08,-2.29,BOX_TOP)],.011,f["highlight"]),
            studio.pipe("Lid datum",[(-.08,-2.60,0),(-.08,-2.29,0)],.011,f["highlight"],lid),
        ]

    def pose(t):
        u = t / total
        close = studio.ease(t,.18,1.17) if shot == 0 else 1
        release = 0
        cam_target, direction, scale = (.35,-.41,1.03),(-.67,-1,.34),8.95
        if shot in (0,13):
            push = studio.ease(t,.12,1.55) if shot == 0 else studio.ease(u,.37,.89)
            cam_target = Vector((.33,-.32,1.07)).lerp(Vector((.25,-2.27,1.17)),push)
            direction = Vector((-.67,-1,.34)).lerp(Vector((-1,-.56,.15)),push)
            scale = 10.45-6.84*push
            if shot == 13:
                close = studio.ease(u,.31,.69)
        elif shot == 1:
            release = studio.ease(u,.65,.91)
            cam_target,direction,scale = (.24,-2.21,1.16),(-1,-.53,.14),3.12
        elif shot == 2:
            close = 0
            cam_target,direction,scale = (.10,-.09,1.42+.56*u),(-.64,-1,.59),11.5+.4*u
        elif shot == 3:
            close = 0
            cam_target,direction,scale = (.43,-1.49,1.07),(-1,-.78,.69),5.4-.7*u
        elif shot == 4:
            close = .59*studio.ease(u,.14,.66)
            cam_target,direction,scale = (.30,-2.36,1.16),(-1,-.34,.09),2.68
        elif shot == 5:
            close = .59+.41*studio.ease(u,.10,.49)
            cam_target,direction,scale = (.30,-2.36,1.15),(-1,-.34,.09),2.68
        elif shot == 6:
            cam_target,direction,scale = (.22,-2.34,1.22),(-1,-.22,.055),2.62
            for i, items in enumerate(vectors):
                visible(items,u >= (.09,.26,.58,.78)[i])
        elif shot == 7:
            release = studio.ease(u,.10,.59)
            cam_target,direction,scale = (.33,-2.30,1.22),(-1,-.37,.18),2.85
        elif shot == 8:
            close = studio.ease(u,.20,.58)
            cam_target,direction,scale = (.20,-2.43,1.44),(-1,-.24,.06),1.60
        elif shot == 14:
            close = 0
            cam_target,direction,scale = (.17,-2.43,1.44),(-1,-.26+.16*u,.06),1.79-.19*u
        elif shot == 9:
            close = studio.ease(u,.09,.25)
            cam_target,direction,scale = (.0,0,.92),(-.6+.52*u,-1,.99),10.5
        elif shot == 10:
            cam_target,direction,scale = (.0,-.05,1.03),(.15,-.67,1.57),12.05
            show_contact = u > .53
            visible(lid_skin, not show_contact)
            visible([contact],show_contact)
        elif debris:
            close = 1
            cam_target,direction,scale = (.26,-2.34,1.34),(-.80,-.66,.28),2.88
        height,angle = latch_state(close,release)
        angles = [angle]*4
        if shot == 2:
            height = FREE + 1.94*studio.ease(u,.04,.59)
            lid.rotation_euler.x = -.83*studio.ease(u,.33,.90)
        if shot == 3:
            height += .56*(1-studio.ease(u,.07,.90))
        if shot == 7:
            height += .55*studio.ease(u,.65,.91)
        if shot == 9:
            angles = [angle,.76,.76,.76]
        if shot == 10:
            angles = [.0] + [.76*(1-studio.ease(u,a,a+.14)) for a in (.04,.20,.36)]
        if debris:
            raised = studio.ease(u,.09,.68) if shot == 11 else 1
            if shot == 15:
                raised -= studio.ease(u,.55,.85)
            for obj in (gasket,scene.objects["Inside groove wall"],
                        scene.objects["Outside groove wall"],scene.objects["Groove roof"]):
                obj.data.shape_keys.key_blocks["Raised by debris"].value = raised
            # Gasket shapekey displacement is subsequently scaled with the profile.
            gasket.data.shape_keys.key_blocks["Raised by debris"].value = raised*.385/(CLOSED-BOX_TOP)
            crumb.location.z = 1.35
            if shot == 11:
                crumb.location.x = -.56*(1-studio.ease(u,.17,.66))
            if shot == 15:
                removed = studio.ease(u,.26,.60)
                crumb.location.x = -.64*removed
                crumb.location.y = -2.47-.22*removed
            visible([route,droplet],shot == 12 and .52 < u < .96)
            slide = studio.ease(u,.53,.90)
            droplet.location.y = -2.13-.68*slide
            droplet.location.x = .31-.03*slide
            droplet.location.z = 1.267-.117*studio.ease(slide,.84,1)
        set_state(parts,height,angles)
        camera_target = (cam_target[0],cam_target[1],cam_target[2]-.08)
        studio.camera(cam,camera_target,direction,scale)

    return scene, pose, parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--preview",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene,pose,parts = view(args.shot,count/FPS)
    if "check_mechanics" in globals():
        _,mount,_,pivots = parts

        def inspect(graph):
            assert mount.evaluated_get(graph).parent is not None

        def measure(graph):
            return {"seal_scale": mount.evaluated_get(graph).scale.z,
                    "flap_angle": -pivots[0].evaluated_get(graph).rotation_euler.x if pivots else 0}

        if check_mechanics(scene,pose,count,measure,model=inspect,substeps=2):
            return
    folder = args.directory/f"shot-{args.shot}"
    folder.mkdir(parents=True,exist_ok=True)
    scene.render.resolution_percentage = 32 if args.preview else 100
    if args.preview:
        scene.eevee.taa_render_samples = 4
    previous_state = previous_path = None
    for frame in range(0,count,5 if args.preview else 1):
        path = folder/f"{frame:05}.jpg"
        pose(frame/FPS)
        state = picture_state(scene)
        if not path.is_file():
            if state == previous_state:
                copyfile(previous_path, path)
            else:
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        previous_state, previous_path = state, path


if __name__ == "__main__":
    main()
