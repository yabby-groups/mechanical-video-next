"""Camera, lighting and explanatory layers. Units before root scaling are millimetres."""
from math import sin,cos,tau,pi,sqrt,exp,radians
from types import SimpleNamespace
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
from product import S, obj, box, solid, edge, ring, pig, emit, text_object, CHINESE, FONT
from cinematic import area, studio_world, render_settings


def clamp(x):
    return min(1.,max(0.,x))


def ease(x,a=0,b=1):
    t=clamp((x-a)/(b-a))
    return t*t*(3-2*t)


def lerp(a,b,t):
    return a+(b-a)*t


def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=30
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.001/S
    camera=obj('Macro camera',bpy.data.cameras.new('Macro lens'))
    scene.camera=camera
    camera.data.lens=62
    camera.data.clip_start=.015
    camera.data.clip_end=1500
    camera.data.sensor_fit='HORIZONTAL'
    camera.data.sensor_width=36
    return scene,camera


def point(camera,location,look,width,*,up=(0,1,0),lens=68,focus=False):
    camera.data.lens=lens
    along=Vector(location).normalized()
    right=Vector(up).cross(along).normalized()
    vertical=along.cross(right).normalized()
    rot=Matrix((right,vertical,along)).transposed()
    camera.rotation_euler=rot.to_euler()
    distance=width*lens/36
    camera.location=(Vector(look)+along*distance)*S
    camera.data.dof.use_dof=focus
    if focus:
        camera.data.dof.focus_distance=distance*S
        camera.data.dof.aperture_fstop=2.8


def setup(scene,*,room=False,focus=(35,3,1)):
    studio_world(scene,(.28,.38,.5),.47 if not room else .66)
    def lamp(n,at,watts,sizes,color):
        return area(scene,n,Vector(at)*S,Vector(focus)*S,watts,
                    (sizes[0]*S,sizes[1]*S),color)
    lamp('Softbox · key',(-33,62,133),525,(104,77),(1,.903,.78))
    lamp('Cool strip · fill',(106,-74,74),265,(123,33),(.64,.81,1))
    lamp('Warm tangent',(-82,-24,35),210,(25,105),(1,.61,.32))
    lamp('Overhead long strip',(70,93,5),420,(150,23),(.63,.83,1))
    lamp('White rim',(106,-1,-28),315,(58,106),(.85,.94,1))
    if room:
        lamp('Window glow',(-350,185,450),8400,(400,700),(.8,.87,1))
        lamp('Room bounce',(320,30,165),3250,(410,335),(1,.75,.52))
        area(scene,'Light on upholstery',Vector((607,-485,740))*S,Vector((900,238,10))*S,
             18600,(672*S,480*S),(.91,.9,.99))
        area(scene,'Reading light',Vector((1203,53,368))*S,Vector((830,220,-60))*S,
             9500,(370*S,434*S),(1,.72,.43))
    else:
        # A continuous navy sweep, cooler behind the warm section surfaces.
        sweep=emit('Midnight seamless',(.011,.031,.057))
        nt=sweep.node_tree
        uv=nt.nodes.new('ShaderNodeTexCoord')
        d=nt.nodes.new('ShaderNodeVectorMath')
        d.operation='DISTANCE'
        d.inputs[1].default_value=(.54,.48,1)
        grad=nt.nodes.new('ShaderNodeValToRGB')
        grad.color_ramp.elements[0].color=(.043,.102,.16,1)
        grad.color_ramp.elements[1].position=.237
        grad.color_ramp.elements[1].color=(.006,.014,.029,1)
        nt.links.new(uv.outputs['Generated'],d.inputs[0])
        nt.links.new(d.outputs['Value'],grad.inputs[0])
        nt.links.new(grad.outputs[0],nt.nodes.get('Emission').inputs[0])
        box('Backdrop',(15,30,-72),(860,700,3),sweep,None,.0).scale=(S,S,S)
        bpy.data.objects['Backdrop'].location=Vector((15,30,-72))*S


def quality(scene,preview=False,*,width=None,samples=None):
    width=width or (960 if preview else 1920)
    render_settings(scene,'BLENDER_EEVEE',width,round(width*9/16),samples or (7 if preview else 18))
    scene.render.image_settings.quality=96
    scene.view_settings.exposure=-.35
    scene.render.use_persistent_data=True
    if hasattr(scene.eevee,'use_gtao'):scene.eevee.use_gtao=True


def tube_points(name,fn,width,mat,root,n=11):
    return edge(name,[fn(k/(n-1)) for k in range(n)],width,mat,root,poly=True)


def flow_path(t,x,gap):
    # Follow the physical throat before turning into the union, not a line through the seal.
    mid=-4+gap*(.46+.26*x)
    pts=[(-45,1.6*x),(-18,1.55*x),(-9.2,1.3*x),(-5.6,1.15*x+.37),
         (mid,3.15),(mid,6.4),(mid-.08,8.65),(-1.1+1.4*x,11.3),
         (.2+2.2*x,17.6),(.23+2.55*x,27),(-.4+2.5*x,39),(.23+2.55*x,62)]
    weights=(0,.17,.28,.36,.425,.485,.535,.584,.64,.73,.83,1.0)
    i=next((k for k in range(len(weights)-1) if weights[k]<=t<weights[k+1]),len(weights)-2)
    f=clamp((t-weights[i])/(weights[i+1]-weights[i]))
    # Piecewise lines are gently eased at the two changes of direction.
    u,v=pts[i],pts[i+1]
    return (lerp(u[0],v[0],f),lerp(u[1],v[1],f),.38+.28*(1-x*x))


def water_section(parent,m):
    from mathutils.geometry import tessellate_polygon
    # A coloured meridian inside the bores. Its boundary follows the poppet face.
    left=[(-158,-9.43),(-27,-9.43),(-15.6,-9.43),(-14.4,-6.33),(-12.7,-4.45),
          (-4.25,-4.45),(-4.02,-4.76),(-4.02,-6.43),(-4.89,-6.73),(-5.48,-7.19),
          (-6.25,-8.22),(-6.25,-11.8),(7.12,-11.8),(7.12,-8.2)]
    mobile=[(.09,-8.14),(-.18,-7.12),(-.18,-1.77),(-.37,-1.6),
            (-.37,1.6),(-.18,1.77),(-.18,7.12),(.09,8.14)]
    right=[(6.92,8.2),(7.08,9.7),(7.44,14),(7.38,26.54),(7.58,28.3),(7.58,58),
           (-7.58,58),(-7.58,28.3),(-7.4,26.55),(-7.51,14),(-6.6,7.3),(-6.31,7.35),
           (-5.97,7.25),(-5.25,7.25),(-4.87,6.75),(-4.28,6.74),(-4.02,6.44),
           (-4.02,4.77),(-4.25,4.45),(-12.68,4.45),(-14.4,6.33),(-15.6,9.43),
           (-27,9.43),(-158,9.43)]
    # The full disc is a real solid in front of this slice. Keep its silhouette clean.
    xy=left+[(u-.20,v) for u,v in mobile]+right
    verts=[Vector((u,v,.025)) for u,v in xy]
    faces=[[i if isinstance(i,int) else verts.index(i) for i in face]
           for face in tessellate_polygon([verts])]
    section=solid('Water inside port',verts,faces,m.pipe,parent)
    section.shape_key_add(name='Open')
    restricted=section.shape_key_add(name='Reduced passage')
    for k in range(len(left),len(left)+len(mobile)):
        restricted.data[k].co.x-=3.18
    return restricted


def fluid(parent,m):
    # Short luminous path elements encode route and relative supply only.
    water=water_section(parent,m)
    tracers=[]
    for lane in range(3):
        x=lane-1
        for k in range(11):
            o=tube_points('Flow glint',lambda t:(t,0,0),.255 if lane==1 else .176,
                          m.glint if lane==1 else m.current,parent,8)
            tracers.append((o,x,k,(k/11+.023*lane)%1))
    def pose(clock,gap):
        frac=gap/3.8
        water.value=(3.8-gap)/3.18
        for o,x,k,phase in tracers:
            t=(clock+phase)%1
            fade=min(1,max(0,min(t,1-t)*18))
            throat=ease(t,.325,.405)*(1-ease(t,.535,.625))
            thickness=(.465 if x==0 else .292)*fade
            if x: thickness*=.16+.84*frac
            o.data.bevel_depth=max(.001,thickness*(1-.8*throat*(1-frac)))
            length=(.014+(.027 if x==0 else .02)*frac)*fade
            for idx,v in enumerate(o.data.splines[0].points):
                v.co=(*flow_path(clamp(t-idx/7*length),x,gap),1.)
    return pose
