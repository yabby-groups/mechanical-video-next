"""Animated K head, angled valve and domestic radiator. Native Producer scene."""
from pathlib import Path
from math import pi
import argparse
import json
import sys
import bpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from product import assembly, articulate, palette, MAX_GAP, THROTTLED, S
from studio import init, setup, quality, point, ease, lerp, fluid, clamp
from story import IDS, CUT, ROOM, DIAL
from graphics import annotations


def interpolate(a,b,t):
    return tuple(lerp(x,y,t) for x,y in zip(a,b))


def controls(key,f):
    """Setting is independent of stem travel at the fully-open end stop."""
    top=MAX_GAP
    near=THROTTLED
    dial=3.
    g=top
    cover=0
    heat=0
    if key=='turn':dial+=2*ease(f,9,31)
    if key=='open':dial=5.
    if key=='limit':dial+=2*ease(f,125,147)
    if key=='numbers':dial=5-2*ease(f,40,62)
    if key=='expand':
        g=lerp(top,2.8,ease(f,39,164))
        heat=ease(f,23,89)
    if key=='pin':
        g=lerp(2.8,near,ease(f,86,149))
        heat=1
    if key=='reduce':
        g=near
        heat=1
    if key=='spring':
        g=lerp(near,top,ease(f,66,121))
        heat=1-ease(f,7,61)
    if key=='target':dial+=2*ease(f,122,144)
    if key=='roomwarm':
        heat=ease(f,4,81)
        g=lerp(top,near,ease(f,16,92))
    if key=='reserve':
        dial+=2*ease(f,18,40)
        heat=1
        g=lerp(near,top,ease(f,30,78))
    if key=='draw':cover=ease(f,84,120)
    if key=='pocket':cover=1
    if key=='early':
        heat=ease(f,0,39)
        g=lerp(top,near,ease(f,40,97))
    if key=='uncover':cover=1-ease(f,21,57)
    return g,dial,heat,cover


def photograph(cam,key,f,count):
    u=clamp(f/max(1,count-1))
    t=ease(u)
    def shot(a,b,c,d,w0,w1,*,room=False,lens=71,p=t):
        point(cam,interpolate(a,b,p),interpolate(c,d,p),lerp(w0,w1,p),
              up=(0,0,1) if room else (0,1,0),lens=lens)
    if key=='turn':
        # The arrow and dial are on the top of the horizontal head.
        shot((.41,-.58,1),(.22,-.47,1),(39,4,4),(38,.7,10),166,148)
    elif key=='open':
        shot((.165,-.15,1),(.01,-.045,1),(21,2.6,0),(2.9,2.1,0),125,71,p=ease(f,19,143))
    elif key=='passage':
        shot((-.075,-.12,1),(.03,-.025,1),(-1,4,1),(-5,6,0),46,37)
    elif key=='elbow':
        shot((.03,-.025,1),(.15,-.145,1),(-5,6,0),(1,25,0),43,125,lens=75)
    elif key in {'limit','roomwarm','reserve'}:
        # The control experiment keeps one camera, focal length and seat position.
        point(cam,(.093,-.091,1),(18.5,2.3,0),117,lens=80)
    elif key=='numbers':
        shot((.27,-.68,1),(.05,-.18,1),(40,-1,19),(48,0,17),96,117)
    elif key=='slots':
        shot((.06,-.19,1),(.49,-.58,1),(46,1,16),(68,-.7,22),115,69)
    elif key=='capsule':
        shot((.43,-.41,1),(.06,-.11,1),(70,1,7),(73,.65,3),81,101)
    elif key=='expand':
        k=ease(f,72,170)
        shot((.06,-.11,1),(.048,-.18,1),(73,.65,3),(46,.8,0),101,92,p=k)
    elif key=='pin':
        shot((.048,-.18,1),(-.02,-.025,1),(46,.8,0),(3,1,1),92,54,p=ease(f,0,91))
    elif key=='reduce':
        shot((-.10,.056,1),(-.02,-.014,1),(-1.8,2,0),(-4.1,6.2,0),39,31)
    elif key=='spring':
        shot((.03,-.12,1),(.13,-.22,1),(12,1,1),(9,.6,2),70,62)
    elif key=='passive':
        shot((.08,-.155,1),(.195,-.31,1),(39,3,0),(41,5,0),168,188,lens=76)
    elif key=='target':
        shot((.16,-.15,1),(.022,-.09,1),(51,1,8),(51,2,8),134,127)
    elif key=='draw':
        shot((1.27,-.74,.48),(1.09,-.51,.36),(86,78,-26),(73,138,-62),524,754,room=True,lens=57)
    elif key=='pocket':
        k=ease(f,55,177)
        shot((.115,-1,.115),(.10,-1,.235),(469,75,-96),(64,18,0),1398,354,room=True,lens=54,p=k)
    elif key=='early':
        shot((-.06,-.2,1),(.014,-.071,1),(16,1,1),(-1,2,1),96,71)
    elif key=='uncover':
        shot((1.09,-.51,.36),(.69,-.86,.50),(73,138,-62),(25,8,-7),754,349,room=True,lens=57,p=ease(f,24,146))
    elif key=='local':
        shot((.69,-.86,.50),(.41,-.79,.81),(25,8,-7),(52,2,4),349,203,room=True,lens=57,p=ease(f,0,134))
    else:raise KeyError(key)


def build(key,count,preview):
    scene,cam=init()
    m=palette()
    setup(scene,room=key in ROOM)
    quality(scene,preview)
    a=assembly(m,cut=key in CUT,head=True,dial=key in DIAL)
    water=fluid(a.root,m) if key in CUT else None
    cloth=warm=cool=air=None
    if key in ROOM:
        from room import install,curtain,draft
        install(a.root,m,wide=key=='pocket',overhead=key in {'turn','slots'})
        if key in ('draw','pocket','uncover'):cloth=curtain(a.root)
        if key=='pocket':
            warm=draft(a.root,m,heated=True,wide=True)
            cool=draft(a.root,m,wide=True)
        if key in ('slots','local'):air=draft(a.root,m)
    annotate=annotations(key,cam,a.root,m)
    # Integrate the flow clock. It slows while the spring is compressed.
    clock=[.075]
    for f in range(count+2):
        gap=controls(key,f)[0]
        clock.append(clock[-1]+(.096+.385*(gap/MAX_GAP))/30)
    def pose(seconds):
        f=seconds*30
        g,dial,heat,cover=controls(key,f)
        articulate(a,g,dial,heat)
        if key in {'capsule','expand','pin','reduce','spring','passive','early'}:
            # Temperature is qualitative. The sensing charge is a sealed volume.
            bsdf=m.hot.node_tree.nodes.get('Principled BSDF')
            if bsdf:
                bsdf.inputs['Base Color'].default_value=(.98,.34-.19*heat,.019,1)
        if cloth:cloth.value=cover
        if warm:
            warm(seconds,ease(f,24,66))
            cool(seconds,1-ease(f,70,119))
        if air:
            amount=ease(f,41,68) if key=='slots' else ease(f,32,58)*(1-ease(f,128,155))
            air(seconds*1.28,amount)
        if water:
            i=min(count,int(f))
            water(lerp(clock[i],clock[i+1],f-i),g)
        photograph(cam,key,f,count)
        annotate(f,g)
    return scene,pose


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--timing',required=True,type=Path)
    parser.add_argument('--directory',required=True,type=Path)
    parser.add_argument('--shot',required=True,type=int)
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--sample-frame',type=int)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    scene,pose=build(IDS[args.shot],count,args.preview)
    def measure(graph):
        c=scene.camera.evaluated_get(graph)
        return dict(camera_x=c.location.x,camera_y=c.location.y,camera_z=c.location.z)
    if 'check_mechanics' in globals() and check_mechanics(scene,pose,count,measure,model=lambda graph:None):
        return
    folder=args.directory/f'shot-{args.shot}'
    folder.mkdir(parents=True,exist_ok=True)
    frames=[args.sample_frame] if args.sample_frame is not None else range(0,count,3 if args.preview else 1)
    for f in frames:
        path=folder/f'{f:05d}.jpg'
        if path.exists():continue
        pose(f/30)
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':main()
