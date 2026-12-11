"""Original animation for the fan-submitted roll-up bag concept."""
import argparse
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HOME = Path(__file__).resolve().parent
sys.path[:0] = [str(HOME), str(HOME.parents[1] / 'blender')]
from cinematic import area, render_settings, studio_world, surface
from mechanism import (COLS, CORE, EXIT, FREE_MAX, FULL, LENGTH, ROLLER_R,
                       ROLLER_X, ROLLER_Y, ROWS, SHUT, Web, mix, pose_values, ramp,
                       width_parameter)


def mesh(name, points, faces, mat, parent=None, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    if mat:
        data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = smooth
    return obj


def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def edge(obj, width):
    mod = obj.modifiers.new("Soft edges", 'BEVEL')
    mod.width = width
    mod.segments = 3
    obj.modifiers.new("Face normals", 'WEIGHTED_NORMAL')
    return obj


def cube(name, center, size, mat, parent=None, rounding=.06):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location = name, parent, center
    for v in obj.data.vertices:
        for i in range(3):
            v.co[i] *= size[i]
    obj.data.materials.append(mat)
    return edge(obj, rounding) if rounding else obj


def cylinder(name, center, radius, depth, mat, parent=None, rounding=.035, sides=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=depth)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location = name, parent, center
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices)==4
    return edge(obj, rounding) if rounding else obj


def sweep(name, profile, mat, parent=None, start=0, end=2*pi, radial_steps=100, slot=False):
    n = len(profile)
    points = []
    for i in range(radial_steps+1):
        angle = mix(start,end,i/radial_steps)
        for r,z in profile:
            points.append((r*cos(angle),r*sin(angle),z))
    faces = []
    opening = []
    for i in range(radial_steps):
        mid = (mix(start,end,(i+.5)/radial_steps)*180/pi)%360
        if slot and 21 < mid < 43:
            opening.append(i)
        for j in range(n):
            nxt = (j+1)%n
            if i in opening and j in (0,1,2,3,15,16,17,18,19):
                continue
            faces.append((i*n+j,(i+1)*n+j,(i+1)*n+nxt,i*n+nxt))
    if opening:
        for i in opening:
            faces.append((i*n+4,(i+1)*n+4,(i+1)*n+15,i*n+15))
        for i in (opening[0],opening[-1]+1):
            face=tuple(i*n+j for j in (0,1,2,3,4,15,16,17,18,19))
            faces.append(face if i==opening[0] else face[::-1])
    if end-start >= 6.27:
        faces=[tuple(vertex % (radial_steps*n) for vertex in face) for face in faces]
        points=points[:radial_steps*n]
    if end-start < 6.27:
        faces.extend((tuple(range(n-1,-1,-1)),tuple(radial_steps*n+j for j in range(n))))
    return mesh(name,points,faces,mat,parent)


def housing(rig, mat, section):
    profile = [(3.28,.042),(3.30,.38),(3.29,1.65),(3.23,2.76),
               (3.17,3.01),(3.13,3.35),(3.04,3.68),(2.86,3.98),(2.58,4.13),
               (2.29,4.20),(.045,4.20),(.045,3.94),(2.51,3.94),
               (2.76,3.76),(2.88,3.37),(2.93,3.01),(3.03,2.76),(3.05,1.65),
               (3.07,.38),(3.05,.042)]
    halves = []
    for side in (-1,1):
        profile_max = [(r,z*side) for r,z in profile]
        parent = empty('Upper housing' if side==1 else 'Lower housing',rig)
        start,end = (radians(103),radians(192)) if section else (0,2*pi)
        body = sweep(f'Rounded snap shell {side}',profile_max,mat['shell'],parent,start,end,192,not section)
        if side == -1:
            slot = cube('Thumb slider recess',(-3.04,0,-3.145),(.95,.65,1.38),
                        mat['shell'],parent,0)
            opening = body.modifiers.new('Thumb slider travel and shell clearance','BOOLEAN')
            opening.operation = 'DIFFERENCE'
            opening.object = slot
            bpy.context.view_layer.objects.active = body
            bpy.ops.object.modifier_apply(modifier=opening.name)
            bpy.data.objects.remove(slot,do_unlink=True)
        for angle in (radians(100),radians(157),radians(219),radians(298)):
            if section and not start<angle<end:
                continue
            if side == 1:
                clip = cube("Snap tongue",(3.00*cos(angle),3.00*sin(angle),-.09),
                            (.18,.37,.37),mat['shell'],parent,.039)
                clip.rotation_euler.z = angle
                bead = cube("Snap bead",(3.09*cos(angle),3.09*sin(angle),-.19),
                            (.22,.39,.10),mat['shell'],parent,.04)
                bead.rotation_euler.z = angle
            else:
                receiver = cube('Recessed snap seat',(3.03*cos(angle),3.03*sin(angle),-.30),
                                (.23,.54,.13),mat['shell'],parent,.035)
                receiver.rotation_euler.z = angle
        halves.append(parent)
    return halves


def gear(name,r,z,depth,teeth,mat,parent,offset=0):
    profile=[]
    for i in range(teeth):
        for k,h in enumerate((0,0,.16,.16)):
            a=offset+2*pi*(i+(k+.08)/4)/teeth
            profile.append(((r+h)*cos(a),(r+h)*sin(a)))
    n=len(profile)
    points=[(x,y,z+b*depth/2) for b in (-1,1) for x,y in profile]
    faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    faces += [tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    return edge(mesh(name,points,faces,mat,parent,False),.025)


def fabric(mat,rig):
    points=[(0,0,0)]*(2*(ROWS+1)*(COLS+1))
    faces, trims = [], []
    stride=COLS+1
    panel=(ROWS+1)*stride
    for side in range(2):
        offset=side*panel
        hole=set()
        for row in range(ROWS):
            for col in range(COLS):
                if ((row+.5-165)/7.0)**4 + ((col+.5-COLS/2)/(COLS*.245))**4 < 1:
                    hole.add((row,col))
        for row in range(ROWS):
            for col in range(COLS):
                if (row,col) in hole:
                    continue
                index=offset+row*stride+col
                face=(index,index+1,index+1+stride,index+stride)
                border=any((row+dr,col+dc) in hole for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)])
                trim=(1 if row>=ROWS-2 or col in (0,COLS-1) or border else
                      2 if (col+1)%(COLS//6)==0 and col+1<COLS else 0)
                # Match the diagonal on the two offset panels. Independent
                # quad tessellation cuts through the opposite sheet at folds.
                for triangle in ((face[0],face[1],face[2]),(face[0],face[2],face[3])):
                    faces.append(triangle if side else triangle[::-1])
                    trims.append(trim)
    for row in range(ROWS):
        for col in (0,COLS):
            i=row*stride+col
            faces.append((i,i+stride,panel+i+stride,panel+i))
            trims.append(1)
    for col in range(COLS):
        faces.append((col,col+1,panel+col+1,panel+col))
        trims.append(1)
    obj=mesh("Continuous ripstop tote · twin panels with openings",points,faces,mat['fabric'],rig)
    obj.data.materials.append(mat['hem'])
    obj.data.materials.append(mat['crease'])
    for face,idx in zip(obj.data.polygons,trims):
        face.material_index=idx
    # Thin physical sheet backs, visible at the mouth and handle holes.
    solidify=obj.modifiers.new("0.11 mm nylon", 'SOLIDIFY')
    solidify.thickness=.011
    solidify.offset=0
    return obj


SPRING_U = np.linspace(0,1,417)


def spring_points(phase):
    winding=(SHUT-phase)/(2*pi)
    turns=5.15+winding
    anchor=2.47
    # Withdrawing the bag tightens this spring around its fixed outer anchor.
    u=SPRING_U
    angle=anchor-2*pi*turns*(1-u)
    target=52.0
    lower,upper=.25,14.
    minimum_pitch=.062*turns
    for _ in range(19):
        exponent=(lower+upper)/2
        radius=.51+minimum_pitch*u+(1.84-minimum_pitch)*u**exponent
        xy=np.column_stack((radius*np.cos(angle),radius*np.sin(angle)))
        length=np.linalg.norm(np.diff(xy,axis=0),axis=1).sum()
        if length>target:
            lower=exponent
        else:
            upper=exponent
    offset=np.array([-.018,-.018,.018,.018])
    height=np.array([3.20,3.46,3.46,3.20])
    bands=radius[:,None]+offset
    return np.stack((bands*np.cos(angle[:,None]),bands*np.sin(angle[:,None]),
                     np.broadcast_to(height,bands.shape)),axis=2).reshape(-1,3)


def spring(mat,rig):
    points=spring_points(SHUT).tolist()
    faces=[(i+j,i+(j+1)%4,i+4+(j+1)%4,i+4+j)
           for i in range(0,len(points)-4,4) for j in range(4)]
    faces.extend(((3,2,1,0),tuple(range(len(points)-4,len(points)))))
    return mesh('Flat spiral drive spring',points,faces,mat['spring'],rig)


def material_set(i):
    return {
        'shell': surface('Satin mineral mint',(.26,.41,.36),.0,.37,grain=(78,78,78),bump=.06),
        'metal': surface('Satin stainless steel',(.47,.55,.56),.69,.32),
        'spool': surface('Deep cedar anodized spool',(.095,.19,.17),.55,.29),
        'spring': surface('Cold rolled spring steel',(.54,.53,.43),.72,.30),
        'dark': surface('Graphite bearing polymer',(.035,.065,.063),.05,.48),
    'fabric': surface('Ochre olive ripstop',(.37,.25,.10),0,.72,grain=(112,112,112),bump=.10,
                          grain_colors=((.25,.16,.065),(.49,.37,.17))),
        'hem': surface('Bound hem and handle',(.18,.12,.053),0,.79),
        'crease': surface('Heat set fold trace',(.31,.21,.084),0,.76),
        'accent': surface('Release slider · oxidized brass',(.64,.28,.095),.4,.36),
        'ground': surface('Studio cyclorama',(.095,.149,.167) if i in (2,3,5,6,8) else
                          (.48,.45,.37),0,.87),
        'fruit': surface('Apricot',(.68,.223,.07),.0,.45,grain=(18,18,18),bump=.08),
        'fruit2': surface('Yellow-green pear',(.39,.50,.12),0,.49,grain=(16,16,16),bump=.14),
        'white': surface('Warm porcelain',(.70,.65,.51),.1,.40),
    }


def set_mesh(obj, points):
    data=np.asarray(points,dtype=np.float32)
    obj.data.vertices.foreach_set('co',data.ravel())
    obj.data.update()


def build_product(rig, mat, section=False, manual=False):
    shell=housing(rig,mat,section)
    axle=empty('Rotating spindle',rig)
    cylinder('Web spool', (0,0,0),1.392,5.62,mat['spool'],axle)
    cylinder('Spindle shaft',(0,0,0),.48,7.64,mat['metal'],axle)
    for side in (-1,1):
        cylinder('Spool flange', (0,0,side*2.91),2.55,.248,mat['spool'],axle)
        cylinder('Shaft bushing',(0,0,side*3.77),.73,.25,mat['dark'],rig)
        sweep('Stationary end plate',[(2.80,side*3.68),(.74,side*3.68),
              (.74,side*3.86),(2.80,side*3.86)],mat['metal'],rig,
              radians(110) if section else 0,radians(238) if section else 2*pi,64)
    cube('Fabric anchor spline',(1.475,0,0),(.15,.16,5.45),mat['accent'],axle,.021)
    rollers=[]
    for i,y in enumerate(ROLLER_Y):
        roller=cylinder(f'Guide roller {i+1}',(ROLLER_X,y,0),ROLLER_R,5.71,mat['metal'],rig,.025)
        rollers.append(roller)
        for z in (-2.98,2.98):
            cube('Roller seat',(ROLLER_X,y,z),(.40,.32,.38),mat['dark'],rig,.053)
    cloth=fabric(mat,rig)
    tab=empty('Pull stop',rig)
    cube('Low profile pull lip',(.07,0,0),(.18,.36,.92),mat['dark'],tab,.083)
    cube('Grip insert',(.16,0,0),(.052,.22,.66),mat['white'],tab,.019)
    lanyard=curve_loop('Hanging loop',(-.64,-1.13,4.35),.80,.14,mat['metal'],rig)
    lanyard.rotation_euler.x=pi/2
    cylinder('Loop insert',(-.64,-1.13,4.21),.43,.25,mat['dark'],rig)
    coil=spring(mat,rig) if not manual else None
    if coil:
        key=2.47-2*pi*5.15-SHUT
        inner=cube('Keyed inner spring hub',(.51*cos(key),.51*sin(key),3.33),
                   (.21,.16,.31),mat['accent'],axle,.02)
        inner.rotation_euler.z=key
        cube('Fixed outer spring lug',(2.32*cos(2.47),2.32*sin(2.47),3.34),
             (.38,.53,.47),mat['dark'],rig,.05)
    lock=empty('Axial dog and external slider',rig)
    if not manual:
        gear('Indexed lock wheel',2.20,-3.27,.24,20,mat['spool'],axle,pi-FULL-.145*2*pi/20)
        cube('Lock dog',(-2.38,0,-3.26),(.275,.18,.23),mat['accent'],lock,.025)
        cube('Release rocker',(-2.76,0,-3.28),(.62,.27,.20),mat['accent'],lock,.044)
        cube('External thumb slider',(-3.18,0,-2.95),(.38,.55,.88),mat['accent'],lock,.13)
    damper=sweep('Coaxial viscous cartridge',[(.69,-3.72),(1.45,-3.72),(1.45,-3.44),(.69,-3.44)],
                 mat['dark'],rig,radians(104) if section else 0,
                 radians(252) if section else 2*pi,64)
    pinion=cylinder('Viscous cartridge rotor',(0,0,-3.56),.68,.245,mat['metal'],axle)
    cube('Rotor witness',(.49,0,-3.692),(.27,.10,.034),mat['accent'],axle,.014)
    dial=None
    if manual:
        dial=cylinder('Manual rewind dial',(0,0,4.25),1.96,.30,mat['spool'],axle,.1)
        for i in range(14):
            a=i*2*pi/14
            grip=cube('Raised thumb grip',(1.70*cos(a),1.70*sin(a),4.44),
                      (.21,.17,.12),mat['white'],axle,.05)
            grip.rotation_euler.z=a
    return shell,axle,rollers,cloth,tab,coil,lock,pinion,dial,damper


def curve_loop(name,center,radius,thick,mat,parent):
    return sweep(name,[(radius+thick*cos(2*pi*i/10),thick*sin(2*pi*i/10))
                       for i in range(10)],mat,parent,radial_steps=48)


def fruit(name,mat,rig,pear):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1.4 if pear else 1.25)
    obj=bpy.context.object
    obj.name,obj.parent=name,rig
    for vertex in obj.data.vertices:
        x,y,z=vertex.co
        taper=(1-.25*x) if pear else (1+.09*cos(4*pi*x))
        vertex.co=(x*(1.28 if pear else .9),y*taper,z*taper)
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth=True
    stick=cylinder(name+' stem',(1.48 if pear else 1.02,0,0),.084,.46,
                   mat,obj,.015,12)
    stick.rotation_euler.y=pi/2
    return obj


def camera_pose(index,t,web):
    p=min(t/(7,9,13,14,15,16,17,13,18,15)[index],1)
    exit_x=EXIT[0]+web.free
    if index==0:
        follow=exit_x*.5
        open_width=16*web.opened
        return (follow,1.25,0),(8,30+24*web.opened,43-18*web.opened),max(16,exit_x*.99+9+open_width),False
    if index==1:
        return (max(6,exit_x*.49),1,0),(10,28,46),max(22,exit_x*.98+11),False
    if index==2:
        return (mix(8,3.6,p),1,0),(15,20,45),mix(36,18,p),False
    if index==3:
        return (10-ramp(t,.0,13)*4,2,0),(9,48,10),25,False
    if index==4:
        close=ramp(t,5,14.7)
        return (15-12*close,1,0),(mix(8,-32,close),60,mix(16,34,close)),mix(59,19,close),False
    if index==5:
        return (mix(9,.1,p),.2,0),(21,18,35),mix(29,17,p),False
    if index==6:
        turn=ramp(t,5.8,7.22)
        detail=ramp(t,10.08,12.0)
        side=mix(19,-39,turn)
        height=mix(43,-14,turn)-24*detail
        return (0,.35,mix(2.65,-2.8,turn)),(side,mix(24,18,turn),height),mix(18,13,turn),False
    if index==7:
        tilt=ramp(t,2,7.9)
        return (23,.8,0),(mix(55,35,tilt),51,23),mix(84,70,tilt),True
    if index==8:
        turn=ramp(t,3.65,8.6)
        detail=ramp(t,6.35,12.05)
        aim=mix(23,mix(exit_x*.49,0,detail),turn)
        width=mix(84,max(21,(exit_x+7)*1.60),turn)
        return (aim,1,-1.2*detail),(mix(47,16,turn),43,mix(23,-26,detail)),width,True
    return (mix(9,.1,ramp(t,1.1,8.4)),.7,.45),(13,28,mix(21,29,p)),mix(32,16,ramp(t,2.5,10.3)),False


def build(index, *, section_override=None, product_only=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Roll-up tote · shot %02d' % (index+1)
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    render_settings(scene,'BLENDER_EEVEE',1920,1080,3)
    scene.render.fps=30
    scene.view_settings.look='AgX - Medium High Contrast'
    studio_world(scene,(.37,.46,.51),.35)
    mat=material_set(index)
    rig=empty('Fan roll bag · centimetres')
    section = index in (3,4,5,6,8) if section_override is None else section_override
    shell,axle,rollers,cloth,tab,coil,lock,pinion,dial,damper=build_product(
        rig,mat,section=section,manual=index==2)
    hang=scene.objects['Hanging loop']
    hang.location=(-.64,-1.13,4.93)
    fruits=[]
    if index in (7,8) and not product_only:
        fruits=[fruit('Apricot',mat['fruit'],rig,False),fruit('Pear',mat['fruit2'],rig,True)]
    stage=cube('Matte studio sweep',(10,-6.3,0),(240,.4,230),mat['ground'],rounding=0)
    area(scene,'Long diffused overhead',(17,29,27),(10,1,0),6900,(25,19),(1,.88,.71))
    area(scene,'Cool edge',(-10,10,-22),(3,0,0),3700,(18,11),(.65,.83,1))
    area(scene,'White bounce',(30,14,-4),(14,0,0),5100,(22,19),(.94,1,.93))
    area(scene,'Capsule softbox',(-4,11,11),(0,0,0),850,(9,7),(.91,.96,1))
    camera_data=bpy.data.cameras.new('Product lens')
    camera=bpy.data.objects.new('Product lens',camera_data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera_data.type='ORTHO'

    coords=np.array([(LENGTH*r/ROWS,width_parameter(c),side) for side in (-1,1)
                     for r in range(ROWS+1) for c in range(COLS+1)]).T

    def pose(t, override=None):
        free,opened,jam,unlocked=pose_values(index,t) if override is None else override
        web=Web(free,opened,jam)
        axle.rotation_euler.z=web.phase
        for sign, roller in zip((-1, 1), rollers):
            roller.rotation_euler.z=sign*free/ROLLER_R
        set_mesh(cloth,web.points(*coords))
        tab.location=web.point(LENGTH,1/12,-1)
        if coil:
            set_mesh(coil,spring_points(web.phase))
        lock.location.z=-.39*unlocked
        if index==5:
            shell[0].location.z=-1.15*ramp(t,1.5,5.8)
            shell[1].location.z=1.15*ramp(t,1.5,5.8)
        for n,obj in enumerate(fruits):
            if index==7:
                s=ramp(t,2.8+n*1.3,5.7+n*1.1)
            else:
                s=1-ramp(t,.15+n*.64,2.75+n*.47)
            obj.location=(mix(52+n*3,15.3+n*2.9,s),EXIT[1]+.04,(-1)**n*1.7)
        if product_only:
            aim,view,width,upright = camera_pose(0,t,web)
        else:
            aim,view,width,upright = camera_pose(index,t,web)
        camera.location=Vector(aim)+Vector(view)
        direction=Vector(aim)-camera.location
        up=Vector((1,0,0) if upright else (0,0,1))
        right=direction.normalized().cross(up).normalized()
        up=right.cross(direction.normalized())
        from mathutils import Matrix
        camera.rotation_euler=Matrix((right,up,-direction.normalized())).transposed().to_euler()
        camera_data.ortho_scale=width
        scene['cloth_free_cm']=free
        scene['cloth_wound_cm']=web.wound
        scene['roll_radius_cm']=web.radius
        scene['open_fraction']=opened
        scene['released_fraction']=unlocked
        return web
    return scene,pose


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--timing',type=Path)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--shot',type=int,required=True)
    p.add_argument('--preview',action='store_true')
    p.add_argument('--frame',type=int)
    p.add_argument('--blend',type=Path)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene,pose=build(args.shot, section_override=False if args.blend else None,
                     product_only=bool(args.blend))
    if args.blend:
        from export_blend import save
        save(scene,pose,args)
        return
    count=json.loads(args.timing.read_text())[args.shot] if args.timing else 1
    if checker := globals().get('check_mechanics'):
        def measure(_graph):
            return {key: float(scene[key]) for key in (
                'cloth_free_cm', 'cloth_wound_cm', 'roll_radius_cm', 'open_fraction', 'released_fraction')}

        if checker(scene,pose,count,measure,model=lambda graph: None):
            return
    scene.render.resolution_percentage=50 if args.preview else 100
    scene.eevee.taa_render_samples=6 if args.preview else 12
    directory=args.directory/f'shot-{args.shot}'
    directory.mkdir(parents=True,exist_ok=True)
    step=5 if args.preview else 1
    frames=[args.frame] if args.frame is not None else range(0,count,step)
    for frame in frames:
        file=directory/f'{frame:05d}.jpg'
        if file.exists():
            continue
        pose(frame/30)
        scene.render.filepath=str(file.resolve())
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
