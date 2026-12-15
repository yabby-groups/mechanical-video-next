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
p.add_argument('--start', type=int, default=1)
p.add_argument('--end', type=int, default=480)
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
s.frame_start, s.frame_end = 1, 480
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

drive=gear('Hobbed drive wheel',(-.585,0,3.95),.49,.28,18,brass)
idler=cyl('Spring loaded idler',(.455,0,3.95),.36,.28,steel,'Y')
for o, direction, axis in ((drive,1,1),(idler,-.49/.36,1)):
    o.rotation_euler[axis]=0; o.keyframe_insert(data_path='rotation_euler',frame=1)
    o.rotation_euler[axis]=direction*math.pi*5; o.keyframe_insert(data_path='rotation_euler',frame=480); linear(o)
cyl('Drive axle',(-.585,-.19,3.95),.11,.1,steel,'Y')
cyl('Idler axle',(.455,-.19,3.95),.10,.1,dark,'Y')

# Filament runs through the same coordinate through each explanatory view.
# Continuous centreline and witness bands. Rolling contact: r_drive=0.49,
# angular travel 5*pi over 479 frames; distance = r*angle.
cyl('Solid filament above melt zone',(0,0,3.08),.095,3.25,filament)
travel=.49*math.pi*5
for j in range(8):
    band=cyl('Moving material marker %02d'%j,(0,0,4.7),.099,.035,steel,vertices=32,bevel=0)
    # Each band moves down at the same linear speed as the drive circumference.
    for f in range(1,481):
        z=4.7-((j*.48+(f-1)*travel/479)%3.35)
        band.location.z=z; band.keyframe_insert(data_path='location',frame=f)

# Visible central heat break and separate heater block / nozzle.
# Longitudinal front cutaway constructed below.
box('Heater block rear half',(0,.19,1.43),(.98,.38,.49),hot,.05)
cyl('Heater cartridge',(.34,-.38,1.44),.095,.06,steel,'Y')
cyl('Thermistor screw',(-.28,-.38,1.48),.055,.06,black,'Y')
bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.09,radius2=.27,depth=.42,location=(0,.12,.98))
finish(bpy.context.object,'Brass nozzle rear view',brass,.01)
# Material section is a qualitative visible core, not CFD.
cyl('Softening filament',(0,-.03,1.60),.10,.42,filament)
cyl('Molten material in heater',(0,-.04,1.28),.105,.25,glow)
cyl('Extruded strand',(0,-.04,.80),.055,.40,filament)
# A moving bed carries the growing bead away from the stationary nozzle.
line=path('Growing deposited bead',[(0,-.04,.60),(1.05,-.04,.60)],.045,filament)
line.data.bevel_factor_end=0; line.data.keyframe_insert(data_path='bevel_factor_end',frame=90)
line.data.bevel_factor_end=1; line.data.keyframe_insert(data_path='bevel_factor_end',frame=195)
line.location.x=0; line.keyframe_insert(data_path='location',frame=90)
line.location.x=-1.05; line.keyframe_insert(data_path='location',frame=195)
# Upstream softening can cause buckling / feeding difficulty: magnified teaching example.
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(0,0,2.38))
bulge=finish(bpy.context.object,'Premature softening bulge',filament,0)
for fr,sc in ((1,.01),(207,.01),(250,1),(300,1),(330,.01)):
    bulge.scale=(.125*sc,.125*sc,.24*sc); bulge.keyframe_insert(data_path='scale',frame=fr)
# Thin-walled half-shell exposes material while locating the heat break.
def half_tube(name,z0,z1,outer,inner,material):
    n=32; v=[]; faces=[]
    for z in (z0,z1):
        for r in (outer,inner):
            for i in range(n+1):
                a=math.pi*i/n; v.append((r*math.cos(a),r*math.sin(a),z))
    N=n+1
    for i in range(n):
        faces.extend([(i,i+1,2*N+i+1,2*N+i),(N+i,3*N+i,3*N+i+1,N+i+1),
                      (i,N+i,N+i+1,i+1),(2*N+i,2*N+i+1,3*N+i+1,3*N+i)])
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(v,[],faces); mesh.update()
    o=bpy.data.objects.new(name,mesh); s.collection.objects.link(o); o.data.materials.append(material); return o
half_tube('Sectioned heat break',1.68,3.05,.21,.13,steel)
# Rising heat cues, suppressed once the cooling assembly is introduced.
for j in range(4):
    cue=cyl('Heat migration cue %d'%j,(0,-.15,1.8),.15,.045,glow,vertices=32,bevel=0)
    for fr in range(205,321,4):
        cue.location.z=1.8+((j*.32+(fr-205)*.012)%1.20)
        cue.keyframe_insert(data_path='location',frame=fr)
    for fr,sc in ((1,.001),(204,.001),(210,1),(305,1),(330,.001)):
        cue.scale=(sc,sc,sc); cue.keyframe_insert(data_path='scale',frame=fr)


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
fanrotor.rotation_euler[1]=0; fanrotor.keyframe_insert(data_path='rotation_euler',frame=1)
fanrotor.rotation_euler[1]=math.pi*24; fanrotor.keyframe_insert(data_path='rotation_euler',frame=480); linear(fanrotor)
for o in cool:
    if o.parent: continue
    original=o.location.copy()
    o.location.x=original.x+4; o.keyframe_insert(data_path='location',frame=312)
    o.location=original; o.keyframe_insert(data_path='location',frame=345)

platform=box('Moving build platform',(0,0,.44),(5,3,.22),bed,.06)
platform.location.x=0; platform.keyframe_insert(data_path='location',frame=90)
platform.location.x=-1.05; platform.keyframe_insert(data_path='location',frame=195)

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
c2=camera('02 heater path', (3.0,-10.5,4.1), (0,0,2.00), 6.0)
c3=camera('03 cooling assembly', (3.8,-10.5,4.9), (0,0,2.65), 8.0)
for frame,cam in ((1,c1),(97,c2),(205,c2),(320,c3)):
    marker=s.timeline_markers.new(cam.name,frame=frame); marker.camera=cam
s.camera=c1
s.render.filepath=str(out/'frame_')
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'hotend-study-v2.blend'))
frames=[1,72,130,220,270,340,420] if a.stills else range(a.start,a.end+1,3 if a.preview else 1)
for frame in frames:
    s.frame_set(frame); s.render.filepath=str(out/('frame_%04d.png'%frame))
    bpy.ops.render.render(write_still=True)
