"""Original teaching-model study: shaft, stationary and rotating seal faces.

Prototype only: geometry and material dimensions are illustrative, not a
particular manufacturer's assembly. Render under work/production.lock.
"""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'blender'))
from cinematic import area, render_settings, studio_world, surface

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
render_settings(scene, 'CYCLES', 640, 360, 8)
studio_world(scene, (0.025, 0.038, 0.055), 0.5)
metal = surface('Shaft brushed steel', (0.46, 0.53, 0.58), .85, .26)
housing = surface('Pump casing blue', (0.035, 0.17, 0.24), .62, .3)
carbon = surface('Rotating carbon ring', (0.055, 0.065, 0.07), .25, .23)
ceramic = surface('Stationary ceramic', (0.84, 0.84, 0.74), .12, .23)
gold = surface('Spring', (0.72, 0.39, 0.10), .75, .25)

def ring(name, x, width, inside, outside, material, arc=math.tau):
    n = 96
    start = (math.tau-arc)/2
    verts = [(xx, r*math.cos(start+arc*i/n), r*math.sin(start+arc*i/n))
             for xx in (x-width/2, x+width/2) for r in (inside, outside) for i in range(n+1)]
    m = n+1
    faces = []
    for i in range(n):
        j=i+1
        faces.extend([(i,j,m+j,m+i), (2*m+i,3*m+i,3*m+j,2*m+j),
                      (m+i,m+j,3*m+j,3*m+i), (i,2*m+i,2*m+j,j)])
    faces.extend([(0,m,3*m,2*m),(n,2*m+n,3*m+n,m+n)])
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts, [], faces); mesh.update()
    obj=bpy.data.objects.new(name,mesh); scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    bevel=obj.modifiers.new('Machined edges','BEVEL'); bevel.width=.025; bevel.segments=3
    obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return obj

def cylinder(name, x, length, radius, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=length, location=(x,0,0), rotation=(0,math.pi/2,0))
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth=True
    return o

shaft=cylinder('Rotating shaft',0,7,.35,metal)
ring('Cutaway casing',.95,.45,.72,1.45,housing,arc=math.pi*1.55)
fixed=ring('Stationary seal',.70,.23,.40,.80,ceramic)
moving=ring('Rotating seal',.45,.25,.40,.80,carbon)
collar=ring('Drive collar',-.42,.3,.36,.70,metal)
curve=bpy.data.curves.new('Compression spring wire','CURVE'); curve.dimensions='3D'; curve.bevel_depth=.045; curve.bevel_resolution=3
sp=curve.splines.new('POLY'); sp.points.add(259)
for i,p in enumerate(sp.points):
    t=i/259; a=t*math.tau*5
    p.co=(-.27+.53*t,.58*math.cos(a),.58*math.sin(a),1)
spring=bpy.data.objects.new('Spring',curve); scene.collection.objects.link(spring); spring.data.materials.append(gold)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.2,0,.35))
mark=bpy.context.object; mark.name='Shaft rotation marker'; mark.scale=(.38,.07,.025)
mark.data.materials.append(gold)

area(scene,'Key',(1,-5,6),(0,0,0),1100,(5,5))
area(scene,'Rim',(1,4,4),(0,0,0),1400,(4,4),(.55,.78,1))
area(scene,'Warm',(-4,-1,2),(0,0,0),550,(3,3),(1,.65,.35))
cam_data=bpy.data.cameras.new('Camera'); cam=bpy.data.objects.new('Camera',cam_data); scene.collection.objects.link(cam)
cam.location=(0,-9,3); target=Vector((.1,0,0)); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam_data.type='ORTHO'; cam_data.ortho_scale=7.5; scene.camera=cam

out=ROOT/'work'/'mechanical-seal-study-v5'; out.mkdir(parents=True,exist_ok=True)
for frame in range(90):
    t=frame/89
    angle=t*math.tau*1.4
    shaft.rotation_mode='QUATERNION'
    shaft.rotation_quaternion=Quaternion((0,1,0), math.pi/2) @ Quaternion((0,0,1), angle)
    moving.rotation_euler.x=angle
    collar.rotation_euler.x=angle
    spring.rotation_euler.x=angle
    mark.rotation_euler.x=angle
    mark.location.y=-.35*math.sin(angle)
    mark.location.z=.35*math.cos(angle)
    # Pull the rotary face away and return it to the fixed face, visibly
    # showing which two surfaces mate. The endpoint positions are illustrative.
    moving.location.x=-.65*math.sin(math.pi*t)**2
    spring.location.x=moving.location.x
    collar.location.x=moving.location.x
    cam_data.ortho_scale=7.5-2.0*t
    scene.render.filepath=str(out/f'{frame:04d}.jpg')
    bpy.ops.render.render(write_still=True)
