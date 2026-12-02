"""Original teaching geometry for the forward tape path of the Sony TC-WE475."""

import argparse
import json
import importlib.util
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HELPERS = Path(__file__).resolve().parents[1] / "quarter-turn-faucet" / "scene.py"
spec = importlib.util.spec_from_file_location("studio", HELPERS)
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)
box, group, cylinder = studio.block, studio.group, studio.cylinder
ease = studio.ease
TRAVEL_RATE = .85
CAPSTAN_RADIUS = .19
ROLLER_RADIUS = .40
TAPE_Y = -.81
REELS = (-1.33, 1.33)
HUB_Y = .53
HUB_RADIUS = .38


def camera(cam, target, direction, scale):
    backward = Vector(direction).normalized()
    right = Vector((0, 1, 0)).cross(backward).normalized()
    up = backward.cross(right)
    cam.location = Vector(target) + backward * 18
    cam.rotation_euler = Matrix((right, up, backward)).transposed().to_euler()
    cam.data.ortho_scale = scale


def finishes():
    return {
        key: studio.material(key, color, metal, roughness, glow)
        for key, color, metal, roughness, glow in (
            ("cabinet", (.052,.059,.068), .35,.34,0),
            ("plate", (.12,.15,.17), .52,.33,0),
            ("steel", (.53,.60,.64), .78,.25,0),
            ("rubber", (.060,.084,.091), 0,.70,0),
            ("blue", (.10,.57,.73), .28,.32,0),
            ("shell", (.77,.75,.66), .16,.43,0),
            ("tape", (.34,.125,.048), .18,.40,0),
            ("edge", (.92,.51,.20), .18,.40,.16),
            ("white", (.85,.90,.94), .18,.45,.15),
            ("orange", (.90,.34,.09), .25,.38,.05),
            ("light", (.09,.76,.57), 0,.32,.9),
        )
    }


def slab(name, xyz, size, finish, parent=None, edge=.04):
    return box(name, xyz, size, finish, parent, edge=edge)


def disc(name, xy, radius, depth, z, finish, parent=None, sides=56):
    obj = cylinder(name, radius, depth, z, finish, parent, sides=sides, edge=.018)
    obj.location.x, obj.location.y = xy
    return obj


def letter(name, body, xyz, size, finish, parent=None):
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.size, data.align_x, data.align_y = body, size, "CENTER", "CENTER"
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = xyz
    data.materials.append(finish)
    return obj


def stroke(name, points, radius, finish, parent=None):
    return studio.pipe(name, points, radius, finish, parent)


def belt_outline(a, b, r1, r2, z):
    heading = math.atan2(b[1]-a[1], b[0]-a[0])
    half = math.acos((r1-r2) / math.dist(a,b))
    first = [(a[0]+r1*math.cos(heading+half+i*(math.tau-2*half)/32),
              a[1]+r1*math.sin(heading+half+i*(math.tau-2*half)/32),z) for i in range(33)]
    second = [(b[0]+r2*math.cos(heading-half+i*2*half/32),
               b[1]+r2*math.sin(heading-half+i*2*half/32),z) for i in range(33)]
    return [*first,*second,first[0]]


def deck(f):
    slab("Cabinet", (0,.45,-1.05), (13.5,4.1,2.0), f["cabinet"], edge=.14)
    slab("Brushed fascia", (0,.45,.0), (13.5,4.0,.2), f["plate"], edge=.08)
    for x, label in ((-3.35,"A"),(3.35,"B")):
        slab("Recess " + label, (x,.62,.15), (5.76,2.31,.1), f["cabinet"])
        for side in (-1,1):
            slab("Window upright", (x+side*2.81,.62,.31), (.13,2.31,.2), f["steel"])
        for edge in (-1,1):
            slab("Window horizontal", (x,.62+edge*1.15,.31), (5.68,.13,.2), f["steel"])
        letter("Deck bay", label, (x-2.42,1.47,.33), .40, f["white"])
        for i, symbol in enumerate(("<<","<","PLAY","STOP",">>")):
            cx=x-1.67+i*.84
            slab("Transport key", (cx,-.95,.21), (.71,.45,.22), f["cabinet"])
            letter("Key legend", symbol, (cx,-.95,.34), .14, f["white"])
    letter("Model marking", "SONY  /  TC-WE475", (0,2.02,.13), .30, f["white"])
    slab("Status display", (0,-1.28,.13), (2.25,.32,.06), f["cabinet"])
    letter("Playback indicator", "B    PLAY", (0,-1.28,.17), .19, f["light"])


def tape_reel(name, xy, f, parent):
    carrier = group(name, (*xy,.31), parent)
    disc(name+" hub", (0,0), HUB_RADIUS, .42, 0, f["plate"], carrier)
    for i in range(6):
        angle = math.tau*i/6
        radius = HUB_RADIUS*.78
        tab = slab(name+" drive dog", (radius*math.cos(angle),radius*math.sin(angle),.24), (.17,.085,.09), f["steel"],carrier,edge=.012)
        tab.rotation_euler.z=angle
    pack = disc(name+" wound tape", (0,0), 1,.31,-.04, f["tape"], carrier)
    marker = slab(name+" rotation mark", (.26,0,.265), (.15,.046,.025), f["orange"],carrier,edge=.008)
    return carrier, pack


def drive(f, root):
    capstan_xy = (1.62,TAPE_Y+CAPSTAN_RADIUS)
    capstan = group("Forward capstan and flywheel", (*capstan_xy,0), root)
    disc("Steel working surface", (0,0), CAPSTAN_RADIUS,.76,.26,f["steel"],capstan)
    slab("Shaft witness mark", (.082,0,.656), (.14,.038,.014),f["blue"],capstan,edge=.005)
    disc("Forward flywheel", (0,0), .81,.17,-.65,f["steel"],capstan)
    slab("Flywheel witness mark", (.37,0,-.55), (.65,.065,.012),f["blue"],capstan,edge=.007)
    motor_xy = (-.28,-.89)
    motor = group("Capstan motor", (*motor_xy,0),root)
    disc("Motor can", (0,0),.38,.30,-.90,f["plate"],motor)
    disc("Motor pulley", (0,0),.24,.16,-.65,f["steel"],motor)
    stroke("Capstan drive belt",belt_outline(capstan_xy,motor_xy,.81,.24,-.65),.047,f["rubber"],root)
    roller = group("Forward rubber pinch roller",(1.62,TAPE_Y-ROLLER_RADIUS,0),root)
    disc("Rubber face",(0,0),ROLLER_RADIUS,.54,.26,f["rubber"],roller)
    disc("Pinch roller bushing",(0,0),.14,.57,.28,f["steel"],roller)
    slab("Roller witness mark",(.255,0,.535),(.17,.06,.018),f["orange"],roller,edge=.008)
    head = slab("Playback head",(0,TAPE_Y-.23,.24),(.78,.46,.48),f["steel"],root,edge=.11)
    slab("Head gap",(0,TAPE_Y-.017,.50),(.025,.06,.014), f["cabinet"],root,edge=.004)
    return capstan, roller, motor, head


def strip_geometry(name, count, finish, root):
    vertices = [(0,0,0)] * (2 * count)
    faces = [(2*i,2*i+1,2*i+3,2*i+2) for i in range(count-1)]
    model = studio.surface(name,vertices,faces,finish,root)
    return model


def set_strip(strip, points, *, edge=False):
    for i,(x,y) in enumerate(points):
        strip.data.vertices[2*i].co = (x,y-.011,.435) if edge else (x,y,.10)
        strip.data.vertices[2*i+1].co = (x,y+.011,.435) if edge else (x,y,.43)
    strip.data.update()


def tangent(center_x, guide_x, radius, side):
    dx, dy = guide_x-center_x, -.10-HUB_Y
    angle = math.atan2(dy, dx) + side*math.acos(radius/math.hypot(dx,dy))
    return center_x+radius*math.cos(angle), HUB_Y+radius*math.sin(angle)


def forwards_path(r0, r1):
    left_x,right_x=REELS
    return [
        tangent(left_x, -2.42, r0, -1), (-2.42,-.10), (-2.42,TAPE_Y), (-1.62,TAPE_Y),
        (0,TAPE_Y), (1.62,TAPE_Y), (2.42,TAPE_Y), (2.42,-.10), tangent(right_x, 2.42, r1, 1),
    ]


def strip_marker(name, xy, finish, root):
    return slab(name, (*xy,.435), (.094,.036,.022),finish,root,edge=.006)


def cassette(f, x, shot):
    root=group("Deck B tape path",(x,.56 if shot==0 else 0,.45 if shot==0 else 0))
    if shot not in (3,4,5):
        for y in (-1.68,1.65):
            slab("Cassette edge",(0,y,-.15),(5.48,.19,.30),f["shell"],root,edge=.06)
        for side in (-1,1):
            slab("Cassette side",(side*2.68,0,-.15),(.18,3.13,.30),f["shell"],root)
        slab("Cassette spine",(0,1.29,.13),(5.45,.31,.16),f["shell"],root)
        letter("C-60 shell label","C-60     /     COMPACT CASSETTE",(0,1.29,.23),.17,f["cabinet"],root)
    for side in (-1,1):
        disc("Shell lower guide",(side*2.42,TAPE_Y+.10),.10,.43,.23,f["steel"],root)
    if shot==4:
        for x_plate in (-2.45,2.46):
            slab("Transport chassis edge",(x_plate,-.30,-.65),(.14,2.81,.45),f["plate"],root)
    left,payoff=tape_reel("Supply reel",(REELS[0],HUB_Y),f,root)
    right,takeup=tape_reel("Take-up reel",(REELS[1],HUB_Y),f,root)
    capstan,roller,motor,head=drive(f,root)
    strip=strip_geometry("Moving magnetic tape",9,f["tape"],root)
    edge=strip_geometry("Tape edge through the entire path",9,f["edge"],root)
    markers=[strip_marker(f"Tape witness mark {i}",(0,TAPE_Y),f["white"],root) for i in range(6)]
    if shot==4:
        for obj in (left,right,strip,edge,*markers):
            obj.hide_render = True
            studio.show_tree(obj,False)
    elif shot != 4:
        for name in ("Forward flywheel", "Flywheel witness mark", "Capstan drive belt", "Capstan motor"):
            obj = bpy.data.objects[name]
            obj.hide_render = True
            studio.show_tree(obj, False)

    def pose(travel,progress,release=0):
        r0=math.sqrt(.98**2-(.98**2-.49**2)*progress)
        r1=math.sqrt(.49**2+(.98**2-.49**2)*progress)
        payoff.scale.x=payoff.scale.y=r0
        takeup.scale.x=takeup.scale.y=r1
        # The growth is accelerated only in the comparison shot. Integrate its changing radius.
        if shot==0:
            slope=(.98**2-.49**2)/27
            left.rotation_euler.z=2*(.98-r0)/slope
            right.rotation_euler.z=2*(r1-.49)/slope
        else:
            left.rotation_euler.z=travel/r0
            right.rotation_euler.z=travel/r1
        capstan_travel = travel if shot != 6 else TRAVEL_RATE * bpy.context.scene.frame_current / 30
        capstan.rotation_euler.z=capstan_travel/CAPSTAN_RADIUS
        motor.rotation_euler.z=capstan.rotation_euler.z*.81/.24
        roller.rotation_euler.z=-capstan_travel/ROLLER_RADIUS
        roller.location.y=TAPE_Y-ROLLER_RADIUS-.48*release
        head.location.y=TAPE_Y-.23-.26*release
        path = forwards_path(r0, r1)
        set_strip(strip, path)
        set_strip(edge, path, edge=True)
        for i,mark in enumerate(markers):
            mark.location.x=-1.55+(i*.50+travel)%3.0
    return pose


def speed_comparison(f):
    rows=[]
    for index,(y,radius) in enumerate(((.94,.55),(-.96,1.02))):
        root=group("Equal angular travel illustration",(-2.25,y,0))
        wheel=group("Reel with fixed illustrative radius",parent=root)
        disc("Reel winding",(0,0),radius,.29,.12,f["tape"],wheel)
        disc("Central hub",(0,0),.26,.35,.15,f["steel"],wheel)
        slab("Angle witness",(radius*.53,0,.31),(radius*.74,.055,.035),f["white"],wheel,edge=.01)
        band=slab("Length of tape advanced",(0,-radius,.15),(1,.075,.06),f["orange"],root,edge=.012)
        slab("Length origin",(0,-radius,.10),(.027,.23,.09),f["steel"],root,edge=.008)
        for tick in range(1,7):
            slab("Length division",(tick*.54,-radius-.17,.04),(.027,.11,.05),f["plate"],root,edge=.003)
        rows.append((wheel,band,radius))
    def pose(t):
        angle=math.tau*.51*ease(t,1.3,8.4)
        for wheel,band,radius in rows:
            wheel.rotation_euler.z=angle
            length=max(.015,radius*angle)
            band.scale.x=length
            band.location.x=length/2
    return pose


def build(shot):
    scene,cam=studio.setup(shot)
    scene.eevee.taa_render_samples=8
    scene.eevee.shadow_ray_count=1
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.105, .17, .22, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .32
    f=finishes()
    if shot==0:
        deck(f)
    model=cassette(f,3.35 if shot==0 else 0,shot) if shot!=2 else speed_comparison(f)
    views=(
        ((0,.60,-.15), (1.15,1.4,9), 15.7),
        ((0,-.06,.0), (0,1.8,9), 7.60),
        ((-.45,-.40,0), (0,0,9), 8.6),
        ((1.18,-.94,.15), (1.55,2.0,9), 4.05),
        ((.81,-.69,-.31), (2.0,-3.5,8), 5.05),
        ((1.04,-.06,.03), (0,.55,9), 6.75),
        ((.42,-.30,.03), (.25,.96,9), 7.55),
    )

    def pose(t):
        target,direction,scale=views[shot]
        travel=TRAVEL_RATE*t
        if shot==0:
            sweep=ease(t,1.0,9.10)
            target=Vector(target).lerp(Vector((3.35,.56,.25)),sweep)
            scale-=8.3*sweep
            model(27*ease(t,1.1,9.0),ease(t,1.1,9.0))
        elif shot==2:
            model(t)
        elif shot==6:
            release=ease(t,.6,1.4)*(1-ease(t,5.2,5.9))
            extra=max(0,min(4.0,t-1.4))
            model(travel+extra*2.4,.68,release)
        else:
            model(travel,{1:.37,3:.51,4:.60,5:.78}[shot])
            if shot==3:
                close=ease(t,3.8,9.8)
                target=Vector(target).lerp(Vector((1.52,-.89,.25)),close)
                scale-=1.28*close
            if shot==4:
                turn=ease(t,1.2,7.7)
                direction=(2.0,-3.5-4.0*turn,8-3.5*turn)
            if shot==5:
                push=ease(t,3.5,8.9)
                target=Vector(target).lerp(Vector((1.33,.06,.04)),push)
                scale-=.60*push
        camera(cam,target,direction,scale)
    return scene,pose


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--shot",type=int,required=True)
    parser.add_argument("--timing",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    directory=args.directory/f"shot-{args.shot}"
    directory.mkdir(parents=True,exist_ok=True)
    scene,pose=build(args.shot)
    if "check_mechanics" in globals() and check_mechanics(
            scene, pose, count, lambda _graph: {}, model=lambda _graph: None, substeps=2):
        return
    scene.render.resolution_percentage=29 if args.preview else 100
    scene.eevee.taa_render_samples=3 if args.preview else 5
    for frame in range(0,count,5 if args.preview else 1):
        target=directory/f"{frame:05d}.jpg"
        if target.is_file():
            continue
        scene.frame_set(frame)
        pose(frame/30)
        scene.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
