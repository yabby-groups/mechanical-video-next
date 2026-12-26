"""Annotations attached to camera and moving parts. All positions are before subtitle composition."""
from math import sin, pi, cos, radians
from types import SimpleNamespace
from mathutils import Vector
from product import S, obj, solid, box, edge, text_object, CHINESE, FONT, emit
from studio import lerp, ease, clamp


def arrow(root,mat,length,thickness=.6):
    """In-plane force arrow, with its origin on the tail."""
    r=thickness
    l=length
    xy=[(0,-r),(l-3.85*r,-r),(l-3.85*r,-2.64*r),(l,0),
        (l-3.85*r,2.64*r),(l-3.85*r,r),(0,r)]
    return solid('Vector',[(x,y,0) for x,y in xy],[(0,1,5,6),(2,3,4)],mat,root)


def gap_mark(parent,m):
    # Two ticks and a luminous line bridge the actual moving and fixed planes.
    left=box('Fixed tick',(-4,8.19,1.86),(.32,3.45,.16),m.aqua,parent,.032)
    right=box('Stem tick',(0,8.19,1.86),(.32,3.45,.16),m.aqua,parent,.032)
    center=box('Indicated gap',(-2.2,8.19,1.86),(1,.34,.16),m.aqua,parent,.032)
    # Dark keyline keeps the indicator distinct from the bright water glints.
    outlines=[box('Tick keyline',a,(w,h,.08),m.back,parent,.03) for a,w,h in [
        ((-4,8.19,1.73),.57,3.77), ((0,8.19,1.73),.57,3.77), ((-2.2,8.19,1.73),1,.63)]]
    def draw(gap,amount):
        right.location.x=-4+gap
        center.location.x=-4+gap*.5
        center.scale.x=gap
        outlines[1].location.x=right.location.x
        outlines[2].location.x=center.location.x
        outlines[2].scale.x=gap
        for member in [left,right,center,*outlines]:
            member.hide_render=amount<.02
            member.scale.y=max(.0001,amount)
    return draw


def note(camera,m,label,x,y,size=43,*,tint=None,sub='',font=CHINESE):
    """One short line on a constant visual plane. All lettering is generated locally."""
    unit=obj('Legend '+label,parent=camera)
    swatch=tint or m.accent
    letters=text_object('Caption '+label,label,m.text,unit,size,font=font,depth=.01,align='LEFT')
    letters.location=(.6*size,1.5,.3)
    w=(sum(1 if ord(c)>255 else .58 for c in label)+1.06)*size
    box('Legend ink',(w*.5,0,0),(w,size*1.46,.08),m.back,unit)
    box('Legend rule',(.05*size,0,.17),(.103*size,size*1.46,.06),swatch,unit)
    def show(u=1,*,xx=x,yy=y):
        # A minimal pull-on. Legibility is independent from zoom and magnification.
        z=.21
        scale=z*36/camera.data.lens/1920
        unit.location=(scale*(xx-960+16*(1-u)),scale*(540-yy),-z)
        unit.scale=(scale,scale*max(.0001,u),scale)
        for o in unit.children:o.hide_render=u<.03
    return show


def annotations(key,cam,root,m):
    notes=[]
    def caption(a,b,txt,x=82,y=112,sz=44,tint=None):
        notes.append((a,b,note(cam,m,txt,x,y,sz,tint=tint)))
    gap=None
    action=None
    if key in {'open','passage','limit','roomwarm','reserve','reduce','early'}:
        gap=gap_mark(root,m)
    if key=='open':
        caption(14,154,'阀口已全开')
        caption(28,154,'剖面动作放大',1475,110,36,m.muted)
    elif key=='passage':
        caption(2,92,'热水入口')
        caption(5,92,'阀口',1112,104,41,m.aqua)
    elif key=='elbow':
        caption(0,58,'流向暖气片',1390,117,46)
    elif key=='limit':
        caption(1,197,'屋里还冷',82,108,43,m.aqua)
        caption(64,205,'已全开',82,187,43)
    elif key=='capsule':
        caption(6,100,'感温液')
    elif key=='expand':
        caption(8,82,'感温液膨胀')
        caption(78,165,'波纹管收短')
        # Axial arrows track the bellows end exposed to the fluid pressure.
        pressure=[arrow(root,m.glint,6.5,.52) for _ in range(2)]
        drive=arrow(root,m.aqua,17,.88)
        wall=box('Bellows end marker',(0,0,10.3),(.35,15.35,.05),m.accent,root,.024)
        def action(f,g):
            wall.location.x=84.74+g
            wall.hide_render=not 29<f<120
            for k,o in enumerate(pressure):
                sign=-1 if k else 1
                o.location=(g+92.21,sign*5.71,10.4)
                o.rotation_euler.z=pi
                o.scale.x=.61+.39*ease(f,35,69)
                o.hide_render=not 30<f<92
            drive.location=(53+g,6.8,10.5)
            drive.rotation_euler.z=pi
            drive.hide_render=not 94<f<166
    elif key=='pin':
        caption(50,154,'橡胶阀瓣',1045,136,43,m.aqua)
        caption(79,157,'阀座',342,136,43)
        drive=arrow(root,m.aqua,11,.67)
        def action(f,g):
            drive.location=(12+g,2.14,7.95)
            drive.rotation_euler.z=pi
            drive.hide_render=not 67<f<148
    elif key=='reduce':
        caption(3,103,'开度变小')
    elif key=='spring':
        caption(40,144,'阀体复位簧',82,102,44,m.aqua)
        driven=arrow(root,m.aqua,12,.62)
        def action(f,g):
            driven.location=(6.9+g,7.83,7.75)
            driven.hide_render=not 57<f<137
    elif key=='passive':
        caption(14,79,'无需接电')
    elif key=='target':
        caption(5,203,'K 型温控头',84,110,40,m.aqua)
        caption(50,120,'目标室温约 20℃',1249,182,55)
        caption(146,234,'目标室温约 28℃',1249,182,55)
    elif key=='roomwarm':
        caption(4,111,'室温接近 20℃')
        caption(54,112,'正在节流',82,193,44,m.aqua)
    elif key=='reserve':
        caption(26,126,'还有余量',82,106,45,m.aqua)
        caption(71,126,'开度增大',82,187,45)
    elif key=='pocket':
        caption(2,105,'沙发旁还冷',1294,142,44,m.aqua)
        caption(39,178,'帘后先热',111,122,44)
    elif key=='early':
        caption(23,135,'提前关小')
    elif key=='local':
        caption(28,153,'别挡住感温头',82,110,46,m.aqua)
    def run(f,g):
        if gap:gap(g,1 if key in {'limit','roomwarm','reserve'} else ease(f,5,14))
        if action:action(f,g)
        for a,b,show in notes:show(ease(f,a,a+5)*(1-ease(f,b-5,b)))
    return run
