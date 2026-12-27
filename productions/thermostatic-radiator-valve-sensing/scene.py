"""Re-stage the original radiator and IMI K mechanism around the sensor's location."""
import argparse
import json
from math import sin
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'thermostatic-radiator-valve')]
from product import assembly, articulate, box, edge, palette, pig, MAX_GAP, THROTTLED
from studio import clamp, ease, fluid, init, lerp, point, quality, setup, tube_points
from graphics import gap_mark, note
from room import curtain, draft, install
from story import CUT, IDS, ROOM


CLOTH = {'reveal', 'pocket', 'partition', 'uncover'}
WIDE = {'reveal', 'partition'}
REMOTE = {'remote', 'remote-detail'}


def controls(key, f):
    gap, cover = MAX_GAP, 0.
    if key == 'reveal':
        cover = lerp(.81,1,ease(f,-4,49))
    elif key in {'pocket','partition'}:
        cover = 1.
    elif key == 'uncover':
        cover = 1-ease(f,49,93)
    if key == 'thrust':
        gap = lerp(MAX_GAP,2.5,ease(f,38,107))
    elif key == 'throat':
        gap = lerp(2.5,THROTTLED,ease(f,16,64))
    elif key == 'return':
        gap = lerp(THROTTLED,MAX_GAP,ease(f,138,195))
    return gap, cover


def vlerp(a, b, p):
    return tuple(lerp(x,y,p) for x,y in zip(a,b))


def photograph(cam, key, f, count):
    p = ease(f,0,count-1)
    def shot(axis0,axis1,aim0,aim1,w0,w1,lens=66):
        point(cam,vlerp(axis0,axis1,p),vlerp(aim0,aim1,p),lerp(w0,w1,p),
              up=(0,0,1) if key in ROOM else (0,1,0),lens=lens)
    if key == 'reveal':
        shot((.10,-1,.14),(.05,-1,.125),(375,94,-74),(339,80,-43),1160,1030,56)
    elif key == 'pocket':
        shot((.08,-1,.26),(.13,-1,.30),(79,18,22),(59,10,6),452,308,62)
    elif key == 'slots':
        shot((.31,-.91,.92),(.45,-.85,.88),(56,6,13),(72,5,11),153,127,67)
    elif key == 'partition':
        shot((.12,-1,.19),(.115,-1,.19),(475,67,-57),(444,70,-71),1405,1343,62)
    elif key == 'uncover':
        shot((1.10,-.50,.39),(.77,-.78,.53),(94,141,-63),(63,53,-15),784,399,60)
    elif key == 'liquid':
        shot((.11,-.18,1),(.04,-.10,1),(72,1.2,5),(68,2,2),69,70,76)
    elif key == 'thrust':
        shot((.04,-.10,1),(.10,-.15,1),(68,2,2),(37,1.6,2),70,91,76)
    elif key in {'throat','return'}:
        point(cam,(.031,-.066,1),(-1,3.2,0),53,lens=78)
    elif key == 'draft':
        shot((.89,-.72,.5),(.64,-.75,.52),(65,24,97),(52,22,22),467,295,64)
    elif key == 'horizontal':
        shot((.045,-1,.155),(.09,-1,.18),(38,7,10),(45,6,24),286,265,69)
    elif key == 'remote':
        shot((1.05,-.42,.39),(.92,-.41,.36),(17,42,77),(9,3,103),955,883,58)
    elif key == 'remote-detail':
        shot((.97,-.40,.36),(1.07,-.39,.28),(12,11,100),(-42,-104,138),883,725,59)
    else:
        raise KeyError(key)


def warm_rise(root, m, *, broad=False):
    marks = [tube_points('Rising warm air',lambda t:(0,0,t),.55,m.airwarm,root,10)
             for i in range(12 if broad else 7)]
    def pose(t, power=1):
        for i, mark in enumerate(marks):
            q = (t*(.44+(i%4)*.043)+i*.219)%1
            mark.data.bevel_depth = max(.001,power*min(q,1-q,.22)*(7 if broad else 4))
            mark.hide_render = mark.data.bevel_depth < .06
            for j, v in enumerate(mark.data.splines[0].points):
                k = clamp(q-j*.014)
                if broad:
                    xyz = (58+i*9+16*sin(k*4+i),40+i*13-61*ease(k,.12,.72),-159+k*339)
                else:
                    xyz = (-12+(i%4)*7+9*sin(k*3+i),-7+i*2.6,-41+k*171)
                v.co = (*xyz,1)
    return pose


def window_draft(root, m):
    marks = [tube_points('Qualitative cold air',lambda t:(0,0,t),.62,m.air,root,12) for i in range(10)]
    def pose(t, power):
        for i, mark in enumerate(marks):
            q = (t*.63+i*.171)%1
            fade = min(q,1-q,.19)*power
            mark.data.bevel_depth = max(.001,fade*5)
            mark.hide_render = fade<.026
            for j, v in enumerate(mark.data.splines[0].points):
                k = clamp(q-j*.015)
                v.co = (lerp(-49,152,k),lerp(-124+i*14,-17+i*4,k),
                        lerp(173+i*8,12+i*2,k*k)+5*sin(k*12+i),1)
    return pose


def remote_sensor(root, m):
    # K remote sensor exterior. This view is an installation diagram, with the
    # near end of the enclosure sectioned so both ends of the capillary can be seen.
    ash = pig('Ash radiator enclosure','abs',(.31,.21,.133),.62,(1.8,1.3,5.1),.027)
    box('Enclosure top',(65,493,133),(266,1020,21),ash,root,5)
    for y in range(105,972,29):
        box('Enclosure slat',(183,y,-220),(21,15,702),ash,root,3.2)
    box('Enclosure end stile',(183,81,-218),(28,21,703),ash,root,3.5)
    box('Remote sensor bracket',(-129,-274,288),(11,37,96),m.white,root,4.2)
    box('Remote sensor shell',(-116,-274,288),(26,22,81),m.white,root,8.6)
    path=[(35,-1,-15),(32,-15,-34),(24,-48,-42),
          (-67,-82,-37),(-110,-122,-12),(-115,-171,28),
          (-114,-232,156),(-114,-268,201),(-116,-274,248)]
    wire=edge('Capillary',path,1.8,m.collar,root)
    highlight=edge('Capillary graphic highlight',path,2.1,m.airwarm,root)
    def pose(f):
        # An illuminated guide to trace the external line. No liquid animation.
        highlight.hide_render = f < 116
        highlight.data.bevel_factor_start = 1-ease(f,116,184)
    return pose


def annotations(cam, key, root, m):
    by_shot = {
        'reveal': [('帘后可能先暖',118,124,m.airwarm),('沙发这边还冷',1256,118,m.aqua)],
        'pocket': [('白色温控头',104,94,m.aqua)],
        'slots': [('感温头周围的空气',101,106,m.aqua)],
        'partition': [('感温头一侧',102,118,m.airwarm),('活动区一侧',1332,111,m.aqua)],
        'uncover': [('让温控头露出来',103,94,m.aqua)],
        'liquid': [('密封感温液',92,112,m.accent)],
        'thrust': [('热胀推动推杆',92,99,m.accent)],
        'throat': [('阀口收窄',100,102,m.accent),('位移放大',1460,108,m.aqua)],
        'return': [('弹簧回推',100,102,m.aqua),('位移放大',1460,108,m.aqua)],
        'draft': [('冷空气经过阀头',106,109,m.aqua)],
        'horizontal': [('感温头横装',104,92,m.aqua)],
        'remote': [('散热器罩内',118,104,m.accent),('阀与感温器分开',1420,100,m.aqua)],
        'remote-detail': [('罩外感温器',111,107,m.aqua),('细管连接',1440,107,m.accent)],
    }
    labels = [note(cam,m,text,x,y,tint=tint,size=41) for text,x,y,tint in by_shot[key]]
    qualitative = note(cam,m,'气流方向',1450,210,size=32,tint=m.aqua) if key in {
        'reveal','partition','draft','horizontal'
    } else None
    gap = gap_mark(root,m) if key in {'throat','return'} else None
    def pose(f, opening):
        for label in labels:
            label(1 if key == 'reveal' else ease(f,5,13))
        if qualitative:
            qualitative(ease(f,5,13))
        if gap:
            gap(opening,ease(f,8,20))
    return pose


def build(key, count, preview, *, labels=True):
    scene, cam = init()
    m = palette()
    setup(scene,room=key in ROOM)
    quality(scene,preview)
    model = assembly(m,cut=key in CUT,head=True)
    root = model.root
    pleats = warm = cool = outside = remote = None
    if key in ROOM:
        install(root,m,wide=key in WIDE,overhead=key=='slots')
        if key in CLOTH:
            pleats = curtain(root)
        if key in {'reveal','pocket','partition','horizontal'}:
            warm = warm_rise(root,m,broad=key != 'horizontal')
        if key in WIDE:
            cool = draft(root,m,wide=True)
        elif key in {'slots','uncover'}:
            cool = draft(root,m)
        if key == 'draft':
            outside = window_draft(root,m)
        if key in REMOTE:
            remote = remote_sensor(root,m)
    water = fluid(root,m) if key in CUT else None
    decorate = annotations(cam,key,root,m) if labels else None
    clock = [0.]
    for f in range(count+2):
        clock.append(clock[-1]+(.10+.38*controls(key,f)[0]/MAX_GAP)/30)

    def pose(seconds):
        f = seconds*30
        gap, covered = controls(key,f)
        articulate(model,gap,3.)
        if pleats is not None:
            pleats.value = covered
        if warm:
            warm(seconds+.53)
        if cool:
            cool(seconds+.37,ease(f,78,114) if key=='uncover' else 1.)
        if outside:
            outside(seconds+.32,ease(f,4,25))
        if remote:
            remote(f if key=='remote-detail' else 0)
        if water:
            i = min(count,int(f))
            water(lerp(clock[i],clock[i+1],f-i),gap)
        photograph(cam,key,f,count)
        if decorate:
            decorate(f,gap)
    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timing',required=True,type=Path)
    parser.add_argument('--directory',required=True,type=Path)
    parser.add_argument('--shot',required=True,type=int)
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--sample-frame',type=int)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(IDS[args.shot],count,args.preview)
    def measure(graph):
        camera = scene.camera.evaluated_get(graph)
        return dict(camera_x=camera.location.x,camera_y=camera.location.y,camera_z=camera.location.z)
    if 'check_mechanics' in globals() and check_mechanics(scene,pose,count,measure,model=lambda graph:None):
        return
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(parents=True,exist_ok=True)
    frames = [args.sample_frame] if args.sample_frame is not None else range(0,count,3 if args.preview else 1)
    for frame in frames:
        path = folder / f'{frame:05d}.jpg'
        if path.exists():
            continue
        pose(frame/30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
