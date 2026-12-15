"""Original teaching model: filament drive, hot end and cooling assembly.

Run in Blender: blender -b -t 4 --python scene.py -- --out DIR [--preview]
The geometry is an explanatory arrangement, not a model of a specific printer.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--out', required=True)
p.add_argument('--preview', action='store_true')
p.add_argument('--stills', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
out = Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
s = bpy.context.scene
s.render.engine = 'BLENDER_EEVEE'
s.render.resolution_x, s.render.resolution_y = (640, 360) if a.preview else (1920, 1080)
s.render.resolution_percentage = 100
s.render.fps = 24
s.frame_start, s.frame_end = 1, 312
s.eevee.taa_render_samples = 8 if a.preview else 24
s.render.image_settings.file_format = 'PNG'
s.view_settings.view_transform = 'Standard'
s.view_settings.look = 'Medium High Contrast'
s.world.color = (0.07, 0.07, 0.07)

def mat(name, color, metal=0, rough=.35, emission=0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); m.use_nodes = True
    n = m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value = (*color, 1)
    n.inputs['Metallic'].default_value = metal; n.inputs['Roughness'].default_value = rough
    if emission:
        n.inputs['Emission Color'].default_value = (*color, 1); n.inputs['Emission Strength'].default_value = emission
    return m

steel = mat('Brushed aluminium', (.40,.48,.52), .8, .25)
dark = mat('Graphite polymer', (.055,.072,.083), .22, .36)
black = mat('Deep recess', (.014,.022,.027), .1, .5)
brass = mat('Drive brass', (.66,.35,.075), .72, .28)
filament = mat('Teal filament', (.025,.72,.63), .18, .27)
hot = mat('Heater block copper', (.58,.16,.065), .65, .29)
glow = mat('Heat indicator', (1.0,.105,.018), .05, .33, 1.8)
bed = mat('Build plate', (.075,.11,.13), .35, .45)

def finish(o, name, material, bevel=.025):
    o.name = name; o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new('Machined edges','BEVEL'); mod.width=bevel; mod.segments=3
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o

def box(name, loc, dims, material, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object
    o.dimensions=dims; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o,name,material,bevel)

def cyl(name, loc, radius, depth, material, axis='Z', vertices=64, bevel=.012):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object
    if axis == 'Y': o.rotation_euler[0] = math.pi/2
    return finish(o,name,material,bevel)

def gear(name, center, radius, depth, teeth, material):
    verts=[]; faces=[]; n=teeth*4
    for y in (-depth/2, depth/2):
        for i in range(n):
            angle=2*math.pi*i/n; r=radius*(1.0 if i%4 in (1,2) else .84)
            verts.append((r*math.cos(angle), y, r*math.sin(angle)))
    faces.append(tuple(reversed(range(n)))); faces.append(tuple(range(n,2*n)))
    for i in range(n): j=(i+1)%n; faces.append((i,j,j+n,i+n))
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
    o=bpy.data.objects.new(name,mesh); s.collection.objects.link(o); o.location=center
    return finish(o,name,material,.018)

def linear(o):
    # Blender 5 layered actions use their default interpolation here.
    pass

def path(name, pts, radius, material):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.resolution_u=1
    c.bevel_depth=radius; c.bevel_resolution=4
    sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for q,xyz in zip(sp.points,pts): q.co=(*xyz,1)
    o=bpy.data.objects.new(name,c); s.collection.objects.link(o); o.data.materials.append(material); return o

# One continuous spatial model.  Front is negative Y.
box('Rear carriage plate', (0,.42,2.78), (2.65,.34,3.9), dark, .12)
for z in (2.45, 2.85):
    cyl('Guide rail', (0,.56,z), .07, 5.2, steel, 'Y') .rotation_euler = (0,math.pi/2,0)

drive=gear('Hobbed drive wheel',(-.56,-.08,3.95),.49,.28,18,brass)
idler=cyl('Spring loaded idler',(.45,-.08,3.95),.36,.28,steel,'Y')
for o, direction, axis in ((drive,1,1),(idler,1,2)):
    o.rotation_euler[axis]=0; o.keyframe_insert(data_path='rotation_euler',frame=1)
    o.rotation_euler[axis]=direction*math.pi*5; o.keyframe_insert(data_path='rotation_euler',frame=312); linear(o)
cyl('Drive axle',(-.56,-.27,3.95),.11,.1,steel,'Y')
cyl('Idler axle',(.45,-.27,3.95),.10,.1,dark,'Y')

# Filament runs through the same coordinate through each explanatory view.
cyl('Filament continuous path',(0,-.18,3.22),.095,3.36,filament)
for z in (3.0,3.45,3.9,4.35,4.8):
    band=cyl('Moving filament witness mark',(0,-.18,z),.099,.045,steel,vertices=32,bevel=0)
    band.location.z=z+.15; band.keyframe_insert(data_path='location',frame=1)
    band.location.z=z-.15; band.keyframe_insert(data_path='location',frame=312); linear(band)

# Visible central heat break and separate heater block / nozzle.
cyl('Heat break tube',(0,.03,2.38),.21,1.55,steel)
box('Heater block',(0,0,1.43),(.98,.75,.49),hot,.07)
cyl('Heater cartridge',(.34,-.38,1.44),.095,.06,steel,'Y')
cyl('Thermistor screw',(-.28,-.38,1.48),.055,.06,black,'Y')
bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.09,radius2=.27,depth=.42,location=(0,0,.98))
finish(bpy.context.object,'Brass nozzle',brass,.01)
cyl('Heater glow teaching indicator',(0,-.24,1.88),.13,.42,glow)

# Fins and fan enter as a visibly separate assembly in the final section.
cool=[]
for i in range(6):
    cool.append(cyl('Cooling fin %02d'%i,(0,.02,2.22+i*.14),.43,.065,steel))
fanbody=box('Cooling fan frame',(.83,-.03,2.57),(.72,.33,.86),dark,.08); cool.append(fanbody)
fanrotor=cyl('Fan hub',(.83,-.225,2.57),.12,.1,steel,'Y'); cool.append(fanrotor)
for i in range(7):
    ang=2*math.pi*i/7
    blade=box('Fan blade',(.83+.20*math.cos(ang),-.245,2.57+.20*math.sin(ang)),(.31,.045,.10),steel,.025)
    blade.rotation_euler[1]=-ang+.45; blade.parent=fanrotor; blade.matrix_parent_inverse=fanrotor.matrix_world.inverted(); cool.append(blade)
fanrotor.rotation_euler[2]=0; fanrotor.keyframe_insert(data_path='rotation_euler',frame=1)
fanrotor.rotation_euler[2]=math.pi*24; fanrotor.keyframe_insert(data_path='rotation_euler',frame=312); linear(fanrotor)
for o in cool:
    if o.parent: continue
    o.scale=(.001,)*3; o.keyframe_insert(data_path='scale',frame=188)
    o.scale=(1,)*3; o.keyframe_insert(data_path='scale',frame=208)

box('Build platform',(0,0,.44),(5,3,.22),bed,.06)
for z in (.58,.66,.74):
    pts=[]
    for i in range(81):
        t=2*math.pi*i/80
        pts.append((1.0*math.cos(t),.62*math.sin(t),z))
    path('Original printed loop',pts,.045,filament)

def area(name,loc,power,size,color):
    bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.name=name
    o.data.energy=power; o.data.shape='DISK'; o.data.size=size; o.data.color=color
    o.rotation_euler=(Vector((0,0,2.5))-o.location).to_track_quat('-Z','Y').to_euler()
area('Warm key',(-4,-6,7),900,5,(1,.82,.67))
area('Cool rim',(4,2,6),1200,4,(.46,.78,1))
area('Front fill',(3,-5,3),450,3,(.8,1,1))

def camera(name, loc, target, scale):
    data=bpy.data.cameras.new(name); data.type='ORTHO'; data.ortho_scale=scale
    o=bpy.data.objects.new(name,data); s.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler(); return o
c1=camera('01 drive and filament', (3.0,-9.5,5.0), (0,0,3.85), 3.2)
c2=camera('02 heater path', (3.0,-10.5,4.1), (0,0,2.50), 6.0)
c3=camera('03 cooling assembly', (3.8,-10.5,4.9), (0,0,2.65), 8.0)
for frame,cam in ((1,c1),(97,c2),(193,c3)):
    marker=s.timeline_markers.new(cam.name,frame=frame); marker.camera=cam
s.camera=c1
s.render.filepath=str(out/'frame_')
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'hotend-study.blend'))
frames=[1,72,110,175,220,290] if a.stills else range(1,313,2 if a.preview else 1)
for frame in frames:
    s.frame_set(frame); s.render.filepath=str(out/('frame_%04d.png'%frame))
    bpy.ops.render.render(write_still=True)
