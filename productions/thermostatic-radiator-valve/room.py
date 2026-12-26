"""A radiator installed under a window. The descending edge of the curtain passes in front of the sensor."""
from math import sin, cos, pi, tau
from types import SimpleNamespace
from mathutils import Vector
import bpy
from product import S, obj, solid, box, pig, ring, emit, edge, revolve
from studio import clamp, lerp, ease, tube_points


def install(root, m, *, wide=False,overhead=False):
    white = pig('Powder coated radiator', 'coated_metal', (.75, .79, .79), .38, (.37,.37,.37), .004)
    wall = pig('Blue limewash', 'abs', (.148,.24,.29), .86, (1.7,1.8,1.85), .035)
    frame = pig('Painted timber', 'abs', (.78,.77,.69), .48)
    window = emit('Overcast morning', (.59,.79,1), 2.11)
    shade = pig('Painted reveal','abs',(.068,.112,.143),.54)
    oak = pig('Oak floor', 'abs', (.29,.148,.078), .46,(.82,6,1.7),.015)
    box('Wall', (-165, 440, 100), (65, 2900, 2650), wall, root)
    box('Skirting', (-124, 420, -597), (17, 2700, 79), frame, root, 4)
    box('Floor', (1000, 200, -650), (3000, 3340, 32), oak, root)
    for j in range(12):
        box('Floorboard joint', (j*160-60, 260, -633.82), (1.54,2800,.7), shade, root)
    # The overhead macro camera looks through the sill in the full installation.
    # Remove only that foreground overhang, leaving the radiator and tapping intact.
    if not overhead:
        box('Window apron',(-85, 475, 175),(96,1425,63),frame,root,7)
        box('Sill',(-38, 475, 209),(195,1460,29),frame,root,4)
    box('Outside light',(-123,476,820),(12,1380,1200),window,root)
    for y in (-220,480,1178):
        box('Window stile',(-97,y,819),(63,47,1244),frame,root,3)
    for z in (254,610,1120):
        box('Window rail',(-97,475,z),(63,1380,47),frame,root,4)
    ring('Wall escutcheon',-132.4,-125,29.65,11.84,m.nickel,root,bevel=1.95)
    ring('Rubber inner seal',-125.1,-123.1,15,11.85,m.gasket,root,bevel=.75)
    # The R 1/2 male tail is received by a threaded radiator tapping, coaxial with +Y.
    ring('Tapping',42.73,68,20.83,12.65,white,root,axis='Y',n=6,bevel=1.45)
    ring('Tapping rim',48.43,62,23.46,12.04,white,root,axis='Y',bevel=1.2)
    box('Radiator water panel',(0,506,-229),(76,896,571),white,root,9)
    box('Radiator side seam',(0,59,-227),(72,2.55,558),m.collar,root,1.15)
    box('Shadow below grille',(0,506,56),(69,866,4.6),m.dark,root,1.22)
    for y in range(85,944,41):
        box('Pressed water channel',(36.5,y,-230),(19.35,29.7,520),white,root,8.6)
        box('Rear emboss',(-36.5,y,-230),(14,28.8,520),white,root,6.6)
    for y in range(70,956,12):
        box('Grille bar',(0,y,60),(81,6.81,5.6),white,root,1.45)
    for x in (-39.,39.):
        box('Grille edge',(x,506,58),(7.8,894,13),white,root,3.72)
    if wide:
        box('Rear return wall',(654,1395,510),(1580,65,2575),shade,root)
        box('Rear skirting',(652,1355,-590),(1576,29,83),frame,root,5)
        # Sofa on the room side. Its dark welt and piping stay separate from the blue air streaks.
        upholstery=pig('Petrol weave','abs',(.048,.11,.146),.87,(1.94,2.2,2.74),.082)
        pillow=pig('Stone upholstery','abs',(.33,.43,.463),.78,(1.66,2.3,2.19),.08)
        cotton=pig('Terracotta cushion','abs',(.66,.178,.065),.75,(1.3,1.5,1.3),.067)
        for x in (607,1095):
            for y in (75,892):
                box('Oak foot',(x,y,-595),(59,59,105),oak,root,9)
        box('Sofa rail',(847,469,-459),(630,915,215),upholstery,root,54)
        box('Outer back',(1120,456,-185),(170,933,717),upholstery,root,63)
        box('Seat cushion',(785,476,-322),(457,802,158),pillow,root,60)
        box('Low upholstered arm',(850,37,-313),(623,144,507),upholstery,root,61)
        box('Low rear arm',(850,910,-313),(627,110,489),upholstery,root,40)
        back=box('Back cushion',(958,453,-56),(172,700,494),pillow,root,72)
        back.rotation_euler.y=.194
        throw=box('Throw cushion',(785,245,-63),(142,365,370),cotton,root,67)
        throw.rotation_euler=(.12,.36,-.09)
        for height in (-85,-531):
            edge('Piping',[(582, -35, height-41),(613,-35,height),
                   (1082,-35,height),(1124,-35,height-41)],3.18,upholstery,root)


def curtain(root):
    # The hanging hem gathers toward the right. Equal length folds deepen when compressed.
    mat=pig('Muted oxblood velvet','abs',(.328,.061,.043),.82,(.9,1.21,1.92),.041)
    lining=pig('Warm linen lining','abs',(.61,.258,.134),.87,(.9,1.21,1.71),.027)
    node=mat.node_tree.nodes.get('Principled BSDF')
    if node and 'Sheen Weight' in node.inputs:node.inputs['Sheen Weight'].default_value=.28
    n=180
    def cloth(i,j,p):
        u=i/n
        z=(-615,-599,-565,-360,-152,0,165,275,760,1275)[j]
        a=2*pi*10*u+.065*sin(z*.004+6*u)+.047*sin(u*16.+.11)
        hem=1-ease(z,-620,90)
        x=204+(33+6*hem+12*(1-p))*(cos(a)+.11*cos(2*a+.4))+hem*9*sin(6*u)
        y=lerp(362,-252,p)+u*lerp(710,1324,p)+4*hem*sin(a)
        return x,y,z+hem*(sin(1.25+a)*3.5+2*sin(u*13))
    vs=[cloth(i,j,0) for i in range(n+1) for j in range(10)]
    fs=[(10*i+j,10*i+10+j,10*i+11+j,10*i+1+j) for i in range(n) for j in range(9)]
    panel=solid('Heavy curtain',vs,fs,mat,root,smooth=True)
    panel.data.materials.append(lining)
    panel.shape_key_add(name='Gathered')
    pulled=panel.shape_key_add(name='Across window')
    for i,v in enumerate(pulled.data):
        v.co=cloth(i//10,i%10,1)
    soft=panel.modifiers.new('Round folds','SUBSURF')
    soft.levels=soft.render_levels=1
    thick=panel.modifiers.new('Lined hem','SOLIDIFY')
    thick.thickness=3.6
    thick.material_offset=1
    return pulled


def draft(root,m,*,heated=False,wide=False):
    strokes=[]
    lanes=5 if wide else 4
    for i in range(lanes):
        for j in range(3):
            ob=tube_points('Warm air' if heated else 'Room air',
                           lambda t:(1,1,t),.5,m.airwarm if heated else m.air,root,12)
            strokes.append((ob,i,j))
    def run(clock,power=1):
        for ob,i,j in strokes:
            t=(clock*(.43+.045*i)+j/3+.149*i)%1
            fade=clamp(min(t,1-t)*7)*power
            ob.data.bevel_depth=max(.0004,(1.92 if wide else .52)*fade)
            ob.hide_render=fade<.015
            for k,v in enumerate(ob.data.splines[0].points):
                a=clamp(t-(.12+.021*i)*k/11)
                if heated and wide:
                    xyz=(54+17*i+8*sin(a*6+i),54+i*16-78*ease(a,.18,.7),
                         -257+a*457+8*sin(9*a+i))
                elif wide:
                    xyz=(381+53*i+22*sin(a*5+i),-55+16*i,175-365*a)
                else:
                    # Outer air curls down to the slotted cap. No forced circulation inside it.
                    theta=pi/2+(i-1.5)*tau/26
                    # The last portion enters the middle of each slot. Bypass the hoop.
                    outside=1-ease(a,.09,.65)
                    r=lerp(47.5,19.45,a)
                    xyz=((64,67,73.2,78.6)[i]+5*sin(3*a+i*.43)*outside,
                         r*cos(theta)+13*outside,r*sin(theta))
                v.co=(*xyz,1)
    return run
