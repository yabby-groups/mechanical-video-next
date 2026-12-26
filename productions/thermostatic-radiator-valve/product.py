"""Original, millimetre-scale teaching assembly from the two IMI product drawings.

Local X points from the inlet toward the sensing head. The union exits along +Y.
The section is taken through both axes. Travel is enlarged for legibility.
"""
from math import cos, sin, pi, tau, radians
from pathlib import Path
from types import SimpleNamespace
import sys
import bpy
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1] / "blender"))
from cinematic import finish, surface

S = .045
SEAT = -4.0
MAX_GAP = 3.8
THROTTLED = .62
STEP = radians(53)
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
CHINESE = "/System/Library/Fonts/STHeiti Medium.ttc"


def obj(name,data=None,parent=None):
    o=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent=parent
    return o


def solid(name,verts,faces,mat,parent,bevel=0,segments=3,smooth=False):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.update()
    o=obj(name,me,parent)
    if mat: me.materials.append(mat)
    if smooth:
        for f in me.polygons: f.use_smooth=True
        me.set_sharp_from_angle(angle=radians(37))
    if bevel:
        mod=o.modifiers.new('Milled edge','BEVEL')
        mod.width=bevel
        mod.segments=segments
        mod.limit_method='ANGLE'
        mod.angle_limit=radians(28)
        mod.harden_normals=True
        if len(faces)<400: o.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return o


def emit(name,color,power=1.0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nt=m.node_tree
    n=nt.nodes.new('ShaderNodeEmission')
    n.inputs[0].default_value=(*color,1.0)
    n.inputs[1].default_value=power
    nt.links.new(n.outputs[0],nt.nodes.get('Material Output').inputs['Surface'])
    return m


def pig(name,family,col,rough,grain=None,bump=0):
    return finish(name,family,color=col,roughness=rough,grain_mm=grain,bump_mm=bump,mm_per_unit=1)


def palette():
    m=SimpleNamespace()
    m.white=pig('Warm white ABS · RAL 9016','abs',(.825,.855,.84),.29,(.38,.42,.42),.006)
    m.collar=pig('Textured lower cap','abs',(.53,.58,.60),.365)
    m.dark=pig('POM core','pom',(.026,.036,.047),.285)
    m.gasket=pig('EPDM sealing rubber','hard_rubber',(.020,.024,.031),.5,(.25,.25,.25),.009)
    m.red=pig('Warm stop','abs',(.63,.033,.012),.29)
    m.blue=pig('Cold stop','abs',(.012,.19,.46),.29)
    m.print=pig('Printed scale','abs',(.009,.016,.027),.44)
    m.nickel=pig('Satin nickel','aluminium',(.63,.68,.72),.26,(.14,.65,.65),.003)
    m.steel=pig('Bright stainless','aluminium',(.65,.70,.76),.185)
    m.cast=pig('Nickel on cast gunmetal','aluminium',(.49,.54,.57),.32,(.31,.31,.31),.019)
    m.brass=pig('Machined copper alloy','brass',(.83,.45,.145),.245,(.33,1.0,.33),.003)
    m.face=pig('Section · warm satin brass','brass',(.59,.301,.106),.405,(.16,.85,.26),.0017)
    m.bronze=pig('Valve insert','brass',(.52,.258,.075),.285)
    m.hot=pig('Sensing fill · amber','coated_metal',(.98,.315,.021),.28)
    m.lining=pig('Warm nickel return','brass',(.61,.355,.175),.26)
    m.pipe=emit('Hot water · cut surface',(.48,.047,.019),.91)
    # Reflect light softly on the visible fluid surface, retaining a deep red centre.
    nt=m.pipe.node_tree
    water=nt.nodes.new('ShaderNodeBsdfPrincipled')
    water.inputs['Base Color'].default_value=(.42,.029,.004,1)
    water.inputs['Roughness'].default_value=.285
    blend=nt.nodes.new('ShaderNodeMixShader')
    blend.inputs[0].default_value=.34
    nt.links.new(nt.nodes.get('Emission').outputs[0],blend.inputs[1])
    nt.links.new(water.outputs[0],blend.inputs[2])
    nt.links.new(blend.outputs[0],nt.nodes.get('Material Output').inputs[0])
    m.current=emit('Warm current',(1,.335,.035),2.35)
    m.glint=emit('Current highlights',(1,.73,.28),4.6)
    m.air=emit('Room air',(.012,.402,.91),1.22)
    m.airwarm=emit('Rising heated air',(1,.29,.08),2.4)
    m.text=emit('Porcelain type',(.895,.943,1),1.8)
    m.muted=emit('Quiet blue type',(.42,.65,.79),1.35)
    m.accent=emit('Amber annotation',(1,.51,.085),2.3)
    m.aqua=emit('Blue annotation',(.12,.81,1),2.3)
    m.back=emit('Dark printing',(.009,.024,.046),1)
    m.line=emit('Line',(.51,.73,.82),1.42)
    return m


def box(name,loc,dims,mat,parent,bevel=0):
    x,y,z=(v*.5 for v in dims)
    verts=[(a*x,b*y,c*z) for c in (-1,1) for b in (-1,1) for a in (-1,1)]
    faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    o=solid(name,verts,faces,mat,parent,bevel,4)
    o.location=loc
    return o


def edge(name,points,r,mat,parent,*,poly=False):
    cv=bpy.data.curves.new(name,'CURVE')
    cv.dimensions='3D';cv.resolution_u=8
    cv.bevel_depth=r;cv.bevel_resolution=3;cv.use_fill_caps=True
    sp=cv.splines.new('POLY' if poly else 'BEZIER')
    if poly:
        sp.points.add(len(points)-1)
        for v,p in zip(sp.points,points):v.co=(*p,1)
    else:
        sp.bezier_points.add(len(points)-1)
        for v,p in zip(sp.bezier_points,points):
            v.co=p;v.handle_left_type='AUTO';v.handle_right_type='AUTO'
    o=obj(name,cv,parent);cv.materials.append(mat)
    return o


def revolve(name,profile,mat,parent,*,cut=False,arc=None,n=80,bevel=.065,section=None,axis='X'):
    """Closed meridian (outer points first in increasing axial order), with a genuine cut face."""
    a,b=(pi,2*pi) if cut else (0,2*pi)
    if arc is not None:a,b=arc
    open_arc=(b-a)<tau-.0001
    steps=max(3,round(n*(b-a)/tau)) if arc is None else n
    rows=steps+int(open_arc)
    pts=[(x,max(r,.0001)) for x,r in profile]
    size=len(pts)
    vs=[];fs=[]
    for j in range(rows):
        theta=a+(b-a)*j/steps
        for x,r in pts:vs.append((x,r*cos(theta),r*sin(theta)))
    for j in range(steps):
        j2=(j+1)%rows
        for i in range(size):
            k=(i+1)%size
            fs.append((j*size+i,j2*size+i,j2*size+k,j*size+k))
    sides=len(fs)
    if open_arc:
        # Concave meridians include the bore and the rim of every ring.
        poly=[Vector((x,y,0)) for x,y in pts]
        for tri in tessellate_polygon([poly]):
            ids=[v if isinstance(v,int) else poly.index(v) for v in tri]
            fs.extend([tuple(ids),tuple((rows-1)*size+i for i in reversed(ids))])
    o=solid(name,vs,fs,mat,parent,bevel,3,True)
    if section and open_arc:
        o.data.materials.append(section)
        for f in list(o.data.polygons)[sides:]:f.material_index=1;f.use_smooth=False
    if axis=='Y':o.rotation_euler.z=pi/2
    return o


def ring(name,a,b,r,bore,mat,parent,**kw):
    return revolve(name,[(a,r),(b,r),(b,bore),(a,bore)],mat,parent,**kw)


def wire(name,x0,x1,r,wr,turns,mat,parent,phase=0):
    n=round(turns*32)
    return edge(name,[(x0+(x1-x0)*i/n,r*cos(tau*turns*i/n+phase),r*sin(tau*turns*i/n+phase))
                      for i in range(n+1)],wr,mat,parent,poly=True)


def text_object(name,body,mat,parent,size,*,font=FONT,depth=.015,align='CENTER'):
    cv=bpy.data.curves.new(name,'FONT')
    cv.body=body;cv.align_x=align;cv.align_y='CENTER';cv.size=size
    cv.resolution_u=10
    if font and Path(font).is_file():
        cv.font=bpy.data.fonts.load(font,check_existing=True)
    cv.extrude=depth
    cv.materials.append(mat)
    return obj(name,cv,parent)


def marking(name,body,x,r,theta,size,mat,parent):
    o=text_object(name,body,mat,parent,size)
    o.location=(x,r*cos(theta),r*sin(theta))
    o.rotation_euler=(theta-pi/2,0,0)
    return o


def peg(name,x,r,theta,dims,mat,parent,bevel):
    o=box(name,(x,r*cos(theta),r*sin(theta)),dims,mat,parent,bevel)
    o.rotation_euler.x=theta
    return o


def collar(parent,m,section=False,dial=False):
    cut=dict(cut=section,section=m.face)
    revolve('Captive M30 union',[(14.7,15.9),(15.1,16.55),(22.4,16.55),(23.4,15.85),
        (23.6,12.9),(24.6,12.9),(24.6,10.7),(21.1,10.7),(21.1,14.6),(14.7,14.6)],m.nickel,parent,**cut)
    for i in range(36):
        theta=(i+.5)*tau/36
        if section and sin(theta)>0:continue
        peg('Spanner ridge',18.83,16.45,theta,(6.7,.86,1.55),m.nickel,parent,.33)
    revolve('Fixed plinth',[(22,12.9),(26.2,12.9),(26.2,21.6),(27.3,23.1),
        (30.4,23.35),(31.6,24.3),(33.6,24.3),(33.6,20.9),(30.5,20.6),(29.8,10.4),
        (22,10.4)],m.collar,parent,cut=section,bevel=.22)
    ring('Skirt edge',29.55,30.65,23.8,22.4,m.white,parent,cut=section,bevel=.16)
    ring('Reading line',33.3,34.75,24.82,20.8,m.white,parent,cut=section,bevel=.24)
    if not section or dial:
        if section:
            # Keep the narrow fixed band intact when the handle is left uncut.
            ring('Front index band',29.9,34.64,24.65,21.1,m.collar,parent,
                 arc=(0,pi),n=48,bevel=.24)
        peg('Index footing',30.9,24.46,pi/2,(8.2,2.17,5.6),m.white,parent,.75)
        solid('Index triangle',[(32.1,-1.6,25.66),(35.6,0,25.66),(32.1,1.6,25.66)],
               [(0,1,2)],m.print,parent)


def handle(parent,m):
    dial=obj('Scale rotation',parent=parent)
    revolve('Printed skirt',[(34.98,24.85),(35.3,25.55),(36.1,26.05),(45.3,26.42),
           (47.96,26.25),(48.4,25.9),(48.4,23.2),(35.2,22.5)],m.white,dial,bevel=.16)
    ring('Dark reveal',34.55,35,23.4,19.2,m.dark,dial)
    for i in range(1,6):
        theta=pi/2-(i-3)*STEP
        ink=m.print
        marking(f'Engraved setting {i}',str(i),43.62,26.49,theta,7.0,ink,dial)
        for j in range(4 if i<5 else 1):
            t=theta-j*STEP/4
            peg('Thermostat mark',37.92,26.19,t,(3.45 if j==0 else 1.82,.18,.62 if j==0 else .36),
                m.blue if i==2 and j==2 else m.red if i==3 and j==2 else ink,dial,.065)
    ice=pi/2+2.77*STEP
    for ang in [0,pi/3,2*pi/3]:
        pts=[]
        for sign in [-1,1]:
            pts.append((43.6+sign*2.3*cos(ang),26.58*cos(ice)-sign*2.3*sin(ang)*sin(ice),
                        26.58*sin(ice)+sign*2.3*sin(ang)*cos(ice)))
        edge('Frost',pts,.21,m.print,dial,poly=True)
    profile=[(47.25,26.16),(51,26.50),(68,26.23),(82,25.65),(91.8,24.80),(96.5,23.87),
             (99.0,22.58),(100.8,20.75),(102.02,18.42),(102.65,15.50),
             (100.0,15.27),(98.7,17.9),(96.7,19.76),(93.2,20.75),(85.6,21.36),
             (68,22.15),(49,22.6),(47.25,23)]
    # Individual rounded injection-moulded ribs leave through slots for air.
    rib_count=26
    for j in range(rib_count):
        angle=pi/2+j*tau/rib_count
        half=tau/rib_count*.313
        revolve('Vented radial rib',profile,m.white,dial,arc=(angle-half,angle+half),n=6,bevel=.49)
    ring('Inner reinforcing hoop',68.9,70.3,22.75,21.45,m.white,dial,bevel=.23)
    revolve('End crown',[(98.4,16.3),(101.7,17.1),(102.9,15.62),(103.5,11.2),
                          (103.5,.04),(98.4,.04)],m.white,dial,bevel=.36)
    ring('Cap seam',103.0,103.17,14.05,13.62,m.collar,dial)
    for y,matt in [(2.28,m.red),(-2.28,m.blue)]:
        peg('Economy tab',54.45,26.14,pi/2+y/26,(14,1.74,2.14),m.white,dial,.6)
        peg('Stop stripe',54.45,27.02,pi/2+y/26,(12.8,.34,1.28),matt,dial,.13)
    # A raised tactile spot flanks the basic setting.
    for ypos in [-1,1]:
        peg('Tactile bead',51.7,26.5,pi/2+ypos*.242,(4.35,.84,1.02),m.white,dial,.39)
    return dial


def valve_outer(parent,m):
    # Assembled nickel-plated casting, DN15 angle, with the protective hand cap removed.
    revolve('Nickel inlet shoulder',[(-27,14.75),(-26.35,15.2),(-15.35,15.2),(-12.5,13.9),
        (-10.0,13.9),(-8.8,14.8),(8.9,14.8),(10.3,15.2),(14.88,15.2),(16.1,14.7),
        (16.1,12.1),(12.6,11.6),(-11,10.1),(-27,10.3)],m.cast,parent,bevel=.3)
    ring('Inlet wrench flats',-26.1,-15.65,15.6,12.2,m.cast,parent,n=6,bevel=.63)
    ring('Gland wrench land',8.2,10.75,15.55,11,m.nickel,parent,n=6,bevel=.55)
    revolve('Branch of casting',[(9.4,11.8),(13.8,12.4),(18.5,12.4),(20.3,13.6),(26.5,13.6),
        (27.5,12.9),(27.5,8.3),(9.4,7.5)],m.cast,parent,axis='Y',bevel=.45)
    for i in range(3):
        ring('Running thread',11.5+1.1*i,12+1.1*i,15.52,14.7,m.nickel,parent,bevel=.09)
    arrow=[(2.15,-5),(2.15,2.1),(4.0,2.1),(0,6.55),(-4,2.1),(-2.15,2.1),(-2.15,-5)]
    o=solid('Cast water direction',[(x,y,14.68)for x,y in arrow]+[(x,y,15.18)for x,y in arrow],
            [tuple(range(6,-1,-1)),tuple(range(7,14))]+[(i,(i+1)%7,(i+1)%7+7,i+7) for i in range(7)],
            m.nickel,parent,.12)
    return o

def pipe_connections(parent,m,cut=False):
    opts=dict(cut=cut,section=m.face if cut else None)
    # 27 mm of inlet and 58 mm to the end of the radiator tail measured from the centre.
    ring('Feed fitting',-42,-26.6,13.24,9.6,m.nickel,parent,**opts)
    ring('Feed hex',-42.05,-31.7,15.56,10.8,m.nickel,parent,n=6,bevel=.5,**opts)
    ring('Supply tube',-160,-41.9,11.8,10.25,m.nickel,parent,**opts)
    ring('Union washer',25.8,28.2,12.0,7.5,m.gasket,parent,axis='Y',cut=cut)
    revolve('Tail to radiator',[(26.7,11.72),(30.2,11.72),(31.2,10.43),(39.5,10.43),
        (40.5,9.8),(42.8,9.8),(43.6,12.68),(57.1,12.68),(58,11.65),
        (58,7.7),(26.7,7.7)],m.nickel,parent,axis='Y',**opts)
    revolve('Union nut',[(20.0,15.85),(21.3,17.32),(33.5,17.32),(35,15.83),
        (35,10.59),(31.12,10.59),(31.12,13.7),(20,13.7)],m.nickel,parent,
        axis='Y',n=6,bevel=.42,**opts)
    for i in range(8):
        t=43.95+i*1.69
        revolve('R 1/2 thread',[(t,12.65),(t+.42,13.21),(t+.67,13.22),(t+1.14,12.65)],
                m.nickel,parent,axis='Y',cut=cut,bevel=.038)


def section_body(parent,m):
    # The inlet, seat and perpendicular port are one connected bore. Cut the nearer wall.
    brass=dict(cut=True,section=m.face)
    revolve('Inlet bowl',[(-27,14.9),(-15.2,14.9),(-13.6,13.6),(-9,13.6),(-7.3,14.56),
        (-6.25,14.56),(-6.25,9.4),(-10,9.4),(-13.0,8.9),(-14.3,9.15),
        (-15.3,10.3),(-27,10.3)],m.bronze,parent,**brass)
    ring('Nickel plating on casting',-26.75,-15.0,15.3,14.76,m.nickel,parent,cut=True,n=64,bevel=.12)
    for i in range(6):
        x=-25.75+i*1.69
        revolve('Tapping crest',[(x,10.42),(x+.51,9.69),(x+.7,9.69),(x+1.18,10.42)],m.brass,parent,cut=True)
    revolve('Valve seat', [(-14.4,9.4),(-10,9.2),(-9.5,8.2),(-6.6,8.2),
          (-5.95,7.25),(-5.25,7.25),(-4.88,6.75),(-4.28,6.75),(-4.0,6.45),
          (SEAT,4.78),(-4.27,4.5),(-12.7,4.5),(-14.4,6.37)],m.brass,parent,**brass)
    # Concave transition from the round valve chamber to the open lateral branch.
    # Segments below the longitudinal plane keep the rear of the casting visible.
    revolve('Chamber back wall',[(-6.6,14.5),(11.2,14.5),(11.2,12),(-6.6,12.0)],
           m.bronze,parent,arc=(pi,pi*1.655),n=46,section=m.face,bevel=.12)
    revolve('Right branch half',[(9.7,10.1),(14,12.3),(19,12.3),(20,13.35),(26.5,13.35),
            (26.8,8.25),(21,7.9),(14,7.57),(9.7,7.1)],m.bronze,parent,
           axis='Y',arc=(pi,1.5*pi),n=22,section=m.face)
    revolve('Left branch half',[(6.9,9.5),(12.6,12.3),(19,12.3),(20,13.35),(26.8,13.35),
            (26.8,8.25),(21,7.9),(13.9,7.57),(6.9,6.75)],m.bronze,parent,
           axis='Y',arc=(1.5*pi,tau),n=22,section=m.face)
    ring('Perimeter land',10.0,15.4,15.2,11.7,m.bronze,parent,**brass)
    # Continuous webs at the shoulders of the branch and its cartridge.
    revolve('Union side web',[(7.14,9.67),(9.5,9.6),(12.18,12.62),(10.67,14.55),
            (9.56,14.62),(7.56,12.8)],m.bronze,parent,arc=(1.75*pi,tau),
            n=15,section=m.face,bevel=.13)
    ring('Cartridge gasket',8.65,10.9,11.88,10.97,m.gasket,parent,cut=True,bevel=.11)
    for i in range(5):
        x=11.0+1.5*i
        revolve('M30 valve thread',[(x,14.4),(x+.47,15.15),(x+.74,15.15),(x+1.15,14.4)],
               m.brass,parent,cut=True)
    revolve('Packing cartridge',[(6.9,8.5),(8.7,8.5),(8.7,11.4),(10.9,11.4),(11.6,12.04),
        (19.9,12.04),(20.9,11.25),(20.9,8.9),(23.35,8.9),(23.35,6.8),
        (24,6.36),(24,2.08),(18.86,2.08),(18.86,6.68),(6.9,6.68)],m.brass,parent,**brass)
    for x in (19.65,22.15):
        ring('EPDM spindle seal',x,x+.97,4.0,1.88,m.gasket,parent,cut=True,bevel=.15)
    ring('Nickel land',24,24.8,5.5,2,m.nickel,parent,cut=True)
    ring('Cartridge guide',5.3,7.5,6.94,3.55,m.bronze,parent,**brass)
    # The chamber behind the cut is closed. The two intersecting bores share this floor.
    box('Rear web',(1.15,6.72,-10.1),(14.35,12.79,1.6),m.bronze,parent,.4)
    box('Shoulder behind port',(8.28,11.2,-5.72),(5.5,4.16,6.45),m.bronze,parent,.21)
    ring('Fixed spring abutment',7.15,8.25,6.63,3.65,m.brass,parent,**brass)


def moving_train(parent,m):
    train=obj('Stem carriage',parent=parent)
    # EPDM face is exactly x=0 in the moving coordinate system. The root is its sealing plane.
    revolve('Black EPDM poppet',[(0,6.65),(.28,7.12),(.9,7.76),(2.24,8.0),(3.1,7.55),
            (3.54,6.5),(3.54,.01),(0,.01)],m.gasket,train,bevel=.125)
    revolve('Poppet backing',[(2.98,5.9),(3.45,6.65),(3.81,6.65),(4.3,5.8),(4.3,.01),(2.98,.01)],
        m.brass,train,bevel=.134)
    ring('Stud on rubber nose',-.29,.05,1.76,.01,m.gasket,train,bevel=.12)
    ring('Plunger',3.55,15.5,2.94,.01,m.lining,train,bevel=.16)
    ring('Spindle collar',15.47,16.51,6.28,.01,m.brass,train,bevel=.19)
    ring('Valve pin',15.96,30.84,1.96,.01,m.steel,train,bevel=.15)
    ring('Contact button',30.84,32.0,3.25,.01,m.dark,train,bevel=.25)
    ring('Actuator push rod',31.5,59.15,2.12,.01,m.dark,train,bevel=.21)
    ring('Bellow thrust plate',57.4,59.22,6.84,.01,m.brass,train,bevel=.28)
    spring=wire('Valve return spring',0,7.28,5.12,.392,4.2,m.steel,parent,.33)
    spring.location.x=8.25
    return train,spring


def sensor(parent,m,section=False):
    cut=dict(cut=section)
    # The separate overload spring sits within the bellows bore.
    if section:
        ring('Lower head support',25.25,38.6,10.25,7.43,m.collar,parent,**cut)
        ring('Mechanical stop',35.2,38.0,16.4,9.9,m.white,parent,**cut)
        ring('Fixed head flange',29.7,32.5,19.7,10.2,m.collar,parent,**cut)
        ring('Guide wall',36.75,52.41,14.2,10.25,m.dark,parent,**cut)
        ring('Rim',50.8,54.8,16.5,12.9,m.collar,parent,**cut)
    revolve('Sensor can',[(52.73,14.64),(54.83,17.8),(56.0,18.1),(89.9,18.1),(92.4,17.6),
           (93.43,14.96),(93.6,11.76),(95.1,10.2),(95.1,.01),(92.12,.01),
           (92.12,8.5),(90.9,10.3),(90.3,15.41),(87.94,16.08),(56.75,16.08),(54,12.8)],
           m.nickel,parent,bevel=.24,**cut)
    if not section:return
    # Expose the working liquid as an amber meridian band. The dark bore is dry.
    # Keep the liquid against the actual moving end and the convoluted bore.
    wall=[(55.13,15.22),(57,16.02),(88.4,16.02),(90.25,15.1),
          (90.8,10.12),(92.02,8.18),(92.02,.01)]
    ribs=[(58.79+i*1.93+d,r) for i in range(15)
          for d,r in ((0,7.52),(.62,9.43),(1.02,9.54),(1.35,9.07))]
    charge=wall+[(88.19,.01),(88.19,7.76),(87.74,7.55)]+ribs[::-1]+[(58.79,9.82),(55.13,9.82)]
    liquid=revolve('Liquid charge',charge,m.hot,parent,cut=True,bevel=.018,n=40)
    liquid.shape_key_add(name='Free bore')
    wet=liquid.shape_key_add(name='Contracted bellows')
    wet.slider_min=-.5
    for i,v in enumerate(wet.data):
        if len(wall)<=i%len(charge)<len(charge)-2:
            v.co.x=58.79+(v.co.x-58.79)*(1-4/29.4)
    bellows=obj('Corrugated capsule',parent=parent)
    for i in range(15):
        x=i*1.93
        revolve('Bellows convolution',[(x,7.5),(x+.18,8.15),(x+.62,9.43),(x+1.02,9.52),
            (x+1.35,9.05),(x+1.93,7.54),(x+1.93,7.02),(x+1.13,8.8),(x+.82,8.99),(x+.48,8.05),(x,7.01)],
            m.lining,bellows,cut=True,bevel=.075,n=64)
    ring('Bellows end cap',28.77,29.4,7.71,.01,m.lining,bellows,cut=True)
    safety=wire('Overload safety spring',0,28.62,4.46,.78,12.4,m.steel,parent)
    ring('Fixed bellows port',57.1,58.79,9.8,6.88,m.brass,parent,cut=True)
    return bellows,safety,wet


def partial_shell(root,m):
    # Longitudinally sectioned outer moulding. Slots remain open on the rear half.
    ring('Rim section',35.1,48,26.1,23.12,m.white,root,cut=True,bevel=.27)
    for j in range(13):
        theta=pi+(j+.5)*pi/13;half=pi/13*.314
        revolve('Rear ribs',[(47.4,26.18),(51,26.5),(82,25.7),(93,24.65),(98,23.18),
                 (101.3,20.8),(102.9,15.42),(99.3,15.32),(97.1,19.25),(92.8,20.8),
                 (65,22.1),(47,22.5)],m.white,root,arc=(theta-half,theta+half),n=6,bevel=.48)
    ring('Crown section',98.9,103.43,15.33,.02,m.white,root,bevel=.62,cut=True)
    ring('Rear hoop',68.9,70.3,22.75,21.45,m.white,root,cut=True,bevel=.23)


def assembly(m,*,cut=True,head=True,dial=False):
    root=obj('TRV · assembly')
    root.scale=(S,S,S)
    a=SimpleNamespace(root=root,dial=None,train=None,sensor=None)
    pipe_connections(root,m,cut)
    if cut:
        section_body(root,m)
        a.train,a.spring=moving_train(root,m)
        collar(root,m,True,dial)
        if head:
            a.sensor=sensor(root,m,True)
            if not dial:partial_shell(root,m)
    else:
        valve_outer(root,m)
        collar(root,m)
        sensor(root,m)
    if dial or not cut:a.dial=handle(root,m)
    return a


def articulate(a,gap,setting=3,air_heat=0):
    if a.dial is not None:a.dial.rotation_euler.x=(setting-3)*STEP
    if a.train is None:return
    x=SEAT+gap
    a.train.location.x=x
    a.spring.scale.x=(15.47+x-8.25)/7.28
    if a.sensor:
        bellows,safety,liquid=a.sensor
        bellows.location.x=58.79
        bellows.scale.x=(x+88.74-58.79)/29.4
        safety.location.x=x+59.22
        safety.scale.x=(x+87.67-safety.location.x)/28.62
        liquid.value=(29.4-bellows.scale.x*29.4)/4.
