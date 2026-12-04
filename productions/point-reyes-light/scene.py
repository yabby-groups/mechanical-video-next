"""Original scene illustrations for Point Reyes, lens optics and weight-driven rotation."""
import argparse
import json
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import surface

tools = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
bead, block, camera, cylinder, ease, group, pipe, ring, setup, mesh = (
    tools[name] for name in ('bead', 'block', 'camera', 'cylinder', 'ease',
                             'group', 'pipe', 'ring', 'setup', 'surface'))
PANEL_COUNT = 24
SPEED = tau / 120


def finishes():
    colors = {
        'deep sea': ((.025, .12, .19), .24, .39),
        'blue slate': ((.035, .09, .135), .2, .47),
        'shore': ((.29, .23, .147), .05, .75),
        'grass': ((.25, .31, .15), .03, .71),
        'white': ((.78, .85, .83), .1, .39),
        'brass': ((.77, .47, .16), .61, .33),
        'glass': ((.15, .53, .52), .28, .22),
        'pale glass': ((.31, .71, .63), .25, .30),
        'iron': ((.08, .145, .20), .58, .33),
        'wood': ((.44, .237, .112), .15, .51),
        'paper': ((.62, .55, .37), .03, .62),
        'flame': ((1., .52, .08), 0, .31),
        'beam': ((1., .66, .20), 0, .35),
        'path': ((.19, .69, .78), .2, .39),
    }
    materials = {name: surface(name, *params) for name, params in colors.items()}
    for name, power in (('flame', 2.8), ('beam', 1.1), ('path', .65)):
        node = materials[name].node_tree.nodes.get('Principled BSDF')
        node.inputs['Emission Color'].default_value = (*colors[name][0], 1)
        node.inputs['Emission Strength'].default_value = power
    return materials


def line(name, points, material, thickness=.028, parent=None):
    return pipe(name, points, thickness, material, parent)


def deck(m):
    block('Workbench', (0, 0, -.46), (70, 70, .35), m['blue slate'], edge=0)


def flame(center, m, parent=None, name='Continuous oil flame'):
    orb = bead(name, center, .16, m['flame'], parent)
    orb.scale.z = 1.75
    return orb


def lamp(center, m, parent=None):
    holder = group('Lamp base and wick', center, parent)
    cylinder('Fuel reservoir', .34, .22, -.35, m['brass'], holder, sides=36, edge=.026)
    cylinder('Burner', .12, .24, -.16, m['iron'], holder, sides=28, edge=.011)
    return flame((0, 0, 0), m, holder)


def lighthouse(m):
    root = group('Point Reyes lighthouse')
    cylinder('White cast-iron tower', 1.02, 1.95, .94, m['white'], root, sides=16, edge=.035)
    cylinder('Gallery platform', 1.33, .16, 1.91, m['iron'], root, sides=16, edge=.024)
    cylinder('Lantern sill', .90, .25, 2.15, m['white'], root, sides=16, edge=.019)
    for i in range(12):
        a = tau * i / 12
        block('Lantern glazing frame', (.84*cos(a), .84*sin(a), 2.54),
              (.055,.055,.68), m['iron'], root, edge=.007)
        x,y = 1.23*cos(a),1.23*sin(a)
        block('Gallery fence upright', (x,y,2.09), (.035,.035,.34), m['iron'], root, edge=.004)
    for z in (2.10, 2.25):
        ring('Gallery handrail', ((1.20,z), (1.24,z), (1.24,z+.02)),
             m['iron'], root, sides=24)
    ring('Dark polygonal lantern roof', ((0.,3.26),(.15,3.26),(1.02,2.94),
                                           (1.02,2.88),(.90,2.88),(0.,2.96)),
         m['iron'], root, sides=16)
    block('Tower doorway', (0,-.996,.52), (.38,.04,.86), m['iron'], root, edge=.015)
    flame((0,0,2.55),m,root)
    return root


def boat(name, xyz, m):
    root = group(name, xyz)
    hull = [(-.39,-.8,0),(.39,-.8,0),(.43,.35,0),(0,1.03,0),(-.43,.35,0),
            (-.28,-.62,-.21),(.28,-.62,-.21),(.26,.30,-.21),(0,.77,-.21),(-.26,.30,-.21)]
    mesh('Wooden hull', hull, [(0,1,2,3,4), (9,8,7,6,5)] +
         [(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)], m['wood'], root)
    block('Cabin', (0,-.04,.19), (.55,.61,.38), m['white'], root, edge=.031)
    block('Window', (0,.274,.245), (.34,.03,.135), m['iron'], root, edge=.01)
    cylinder('Mast', .033, 1.06, .56, m['brass'], root, sides=12, edge=.002)
    return root


def coast(cam,m,spec):
    tower=lighthouse(m)
    tower.location=(-2.37,1.33,1.27)
    block('Ocean', (0,0,-.23), (75,75,.3), m['deep sea'], edge=0)
    coast_vertices=[(-8,-2,-.15), (-4.3,-.7,-.13), (-2.8,-.15,-.12),
                    (-1.15,1.42,-.13), (-1.75,3.5,-.12), (-8,4.7,-.13),
                    (-8,-2,2.1), (-4.6,-.39,1.65), (-3.1,.21,1.38),
                    (-1.62,1.53,1.27), (-2.21,3.5,1.72), (-8,4.7,2.6)]
    cliff=mesh('Coastal headland',coast_vertices, [(6,7,8,9,10,11)] +
               [(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)],m['shore'],None)
    cliff.data.materials.append(m['grass'])
    cliff.data.polygons[0].material_index=1
    vessel=boat('Observer aboard the ship',(3.1,-1.08,.04),m)
    vessel.rotation_euler.z=-.75
    for y in (-3.7,-2.8,-1.9,-.2,.65,2.2,3.1):
        line('Water ripple',[(x*.5+1.92,y+.10*sin(x*.7),-.067) for x in range(-7,13)],
             m['path'], .011)
    beam=line('Light path shown in air',[(-2.37,1.33,3.82),(3.10,-1.08,.49)],m['beam'],.041)
    wake=line('Ship optics',[(-.25,-.82,.1),(.0,-1.35,.08),(.25,-.82,.1)],m['path'],.022,vessel)
    switch=spec['speech'][1]

    def pose(t):
        beam.hide_render = ((t-.72)%5)>.49
        vessel.rotation_euler.x=.027*sin(t*tau/2.5)
        if t < switch:
            camera(cam,(.0,.2,2.02),(5,-8,5.3),12.80)
        else:
            camera(cam,(-.13,.15,2.04),(3,-8,4.7),11.80)
    return pose


def lens_panel(m,parent, *, steps=False):
    if steps:
        return [ring('Annular optical surface', profile, m['glass' if i%2 else 'pale glass'],
                     parent, sides=64) for i, profile in enumerate(lens_rings())]
    return ring('Ordinary thick convex lens', ((0,-.17),(1.34,-.17),(1.34,.04),
               (1.15,.26),(.80,.44),(.44,.54),(0,.59)),m['glass'],parent,sides=80)


def lens_rings():
    sphere=1.89
    peak=lambda r: sqrt(sphere*sphere-r*r)-1.21
    for i in range(6):
        r0,r1=i*.22,(i+1)*.22
        yield ((r0,-.23),(r1,-.23),(r1,peak(r1)),(r0,peak(r0)))


def optical_bench(cam,m,spec):
    deck(m)
    lamp((-3.10,0,1.32),m)
    stand = group('Lens and removable holder',(0,0,1.32))
    face = group('Convex glass', parent=stand)
    face.rotation_euler.y=pi/2
    lens_panel(m,face)
    bar=block('Lens holder base',(0,0,-1.39),(.54,2.5,.18),m['iron'],stand,edge=.024)
    block('Remote viewing screen',(3.86,0,1.35),(.07,3.52,2.68),m['white'],edge=.015)
    lamp_x,lens_x,wall_x=-3.1,0.,3.82
    markers=[]
    straight=[]
    focused=[]
    for dy,dz in ((0,0),(.42,.12),(-.42,-.12),(.69,-.36),(-.69,.36),(.27,.58),(-.25,-.58)):
        h=1.32
        hit=(lens_x,dy,h+dz)
        magnification=(wall_x-lamp_x)/(lens_x-lamp_x)
        naked=(wall_x,dy*magnification,h+dz*magnification)
        focused_wall=(wall_x,dy,h+dz)
        origin=(lamp_x,0,h)
        straight.append(line('Divergent bundle',[origin,hit,naked],m['path'],.018))
        focused.append(line('Idealized collimated bundle',[origin,hit,focused_wall],m['beam'],.022))
        markers.append((bead('Screen light from naked lamp',naked,.051,m['path']),
                        bead('Screen light from optics',focused_wall,.079,m['beam'])))
    cue=spec['speech'][1]+1.0

    def pose(t):
        shift=ease(t,cue-.30,cue+.75)
        stand.location.y=2.85*(1-shift)
        glass_in = shift > .98
        for bare, aligned, (spot1,spot2) in zip(straight,focused,markers,strict=True):
            bare.hide_render=spot1.hide_render=glass_in
            aligned.hide_render=spot2.hide_render=not glass_in
        camera(cam,(.19,0,1.25),(-2.8,-8.7,5.6),10.2)
    return pose


def optical_steps(cam,m,spec):
    deck(m)
    stage = group('Convex profile sliced into rings',(-2.48,0,1.32))
    stage.rotation_euler.x=pi/2
    annuli = lens_panel(m,stage,steps=True)
    right=group('Reassembled stepped optic',(2.38,0,1.32))
    right.rotation_euler.x=pi/2
    finished=lens_panel(m,right,steps=True)
    flash=[]
    for i,(profile,part) in enumerate(zip(lens_rings(),finished,strict=True)):
        insert=profile[2][1]
        verts=[(r,z+.09-insert) if j>=2 else (r,z+.23) for j,(r,z) in enumerate(profile)]
        replacement=ring('Thin stepped lens ring',verts, m['pale glass' if i%2 else 'glass'],right,sides=72)
        bpy.data.objects.remove(part,do_unlink=True)
        flash.append(replacement)
    planes=[]
    for i in range(1,6):
        r=.22*i
        planes.append(ring('Cut boundary',((r-.008,-.22),(r+.008,-.22),(r+.008,.78)),
                           m['path'],stage,sides=72))
    right_base=block('Stepped lens plinth',(2.38,0,-.18),(2.82,1.4,.22),m['iron'],edge=.03)
    cue=spec['speech'][1]

    def pose(t):
        separate=ease(t,cue,cue+1.4)
        for i,part in enumerate(annuli):
            part.location.z=.18*(len(annuli)-i)*separate
        for item in planes:
            item.hide_render=t<cue-.5 or t>cue+3.
        for i,part in enumerate(flash):
            part.hide_render=t<cue+1.3+i*.36
        right_base.hide_render=t<cue+1.3
        camera(cam,(-1.05 if t<cue else 0.,-.07,1.55),
               (6.6,-7.2,3.8),6.70 if t<cue else 8.7)
    return pose


def arcs(center,radius,start,stop,z):
    return [(center[0]+radius*cos(start+(stop-start)*i/36),
             center[1]+radius*sin(start+(stop-start)*i/36),z) for i in range(37)]


def voyage(cam,m,spec):
    deck(m)
    shapes=(
        [(-4.8,2),(-4.3,2.7),(-3,2.7),(-2.0,2.1),(-2.36,1.4),(-3.24,1.23),(-3.04,.7),(-2.49,.5),(-2.82,.28),(-3.52,.71),(-3.69,1.33),(-4.38,1.61)],
        [(-2.73,.68),(-2.10,.58),(-1.51,.12),(-1.70,-.66),(-2.15,-1.21),(-2.37,-2.04),(-2.75,-2.3),(-2.64,-1.49),(-3.0,-.72),(-3.23,.05)],
        [(.16,1.9),(.28,2.25),(1.23,2.44),(2.38,2.3),(3.10,2.7),(4.46,2.18),(4.52,1.43),(3.8,.87),(3.03,.95),(2.71,.55),(2.32,.34),(2.08,1.04),(1.56,1.17),(.74,1.11),(.1,1.45)],
        [(.18,1.19),(.98,1.05),(1.74,.55),(1.76,-.16),(1.29,-1.33),(.73,-.97),(.46,-.39),(.21,-.17),(-.25,.05),(-.38,.69),(-.05,1.14)],
        [(3.24,-.95),(4.05,-.81),(4.43,-1.11),(4.68,-1.79),(3.86,-1.86),(3.12,-1.57)]
    )
    for poly in shapes:
        h=.08
        count=len(poly)
        verts=[(x,y,z) for z in (-.22,h) for x,y in poly]
        faces=[tuple(range(count,2*count))]+[(i,(i+1)%count,(i+1)%count+count,i+count)
                                            for i in range(count)]
        mesh('Landmass',verts,faces,m['paper'],None)
    france=(.22,1.80,.14)
    cape=(-2.62,-2.40,.14)
    california=(-4.38,1.40,.14)
    points=[france,(-.7,1.28,.14),(-1.12,.23,.14),(-1.52,-.63,.14),(-1.88,-1.45,.14),cape,
            (-3.09,-2.28,.14),(-3.42,-.81,.14),(-3.54,.41,.14),california]
    route=line('France to California via Cape Horn',points,m['beam'],.048)
    for p in (france,california):
        bead('Port',p,.105,m['flame'])
    pack=group('Lighthouse cargo',(13.5,0,0))
    for x,y,sz in ((-1,0,1.25),(1.1,.4,1.12),(.08,-1.0,.8)):
        block('Shipping crate',(x,y,sz*.48),(sz,sz,sz*.96),m['wood'],pack,edge=.05)
        for xx in (x-sz*.33,x+sz*.33):
            block('Crate strap',(xx,y,sz*.96),(sz*.08,sz+.045,.035),m['iron'],pack,edge=.006)
    t=spec['speech'][1]

    def pose(value):
        route.data.bevel_factor_end=ease(value,t-1.1,t+4.8)
        if value < t+5.5:
            camera(cam,(0,.0,.05),(.01,-3.0,8.4),10.9)
        else:
            camera(cam,(13.5,.0,.33),(2.4,-7.8,5.3),5.40)
    return pose


def lens_cage(m, name='Rotating lens cage', location=(0, 0, 0)):
    rotor=group(name,location)
    for z in (-1.13,-.96,.96,1.13):
        ring('Brass lens rim',((1.11,z),(1.24,z),(1.24,z+.055),(1.11,z+.055)),
             m['brass'],rotor,sides=96)
    for i in range(PANEL_COUNT):
        angle=i*tau/PANEL_COUNT
        pivot=group('Lens panel',parent=rotor)
        pivot.rotation_euler.z=angle
        for j,(rad,z) in enumerate(((.94,-.89),(1.08,-.66),(1.18,-.37),(1.20,-.10),
                                   (1.20,.19),(1.15,.44),(1.04,.67),(.92,.87))):
            ring('Glass prism course',((rad-.052,z-.105),(rad+.029,z-.069),
                 (rad+.049,z+.066),(rad-.065,z+.107)),m['glass' if j%2 else 'pale glass'],
                 pivot,start=-.112,end=.112,sides=3)
        block('Brass glazing upright',(1.18,0,0),(.042,.025,2.04),m['brass'],pivot,edge=.006)
    return rotor


def radial_beams(m, parent, radius=4.2):
    segments=[]
    for i in range(PANEL_COUNT):
        a=i*tau/PANEL_COUNT
        segments.append(line('Collimated spoke', [(1.23*cos(a),1.23*sin(a),0),
                             (radius*cos(a),radius*sin(a),0)],m['beam'],.021,parent))
    return segments


def wheel(cam,m,spec):
    deck(m)
    rotor=lens_cage(m)
    rotor.location.z=1.52
    lamp((0,0,1.52),m)
    radial_beams(m,rotor)
    pointer = line('Fixed bearing on the route',[(3.4,0,1.48),(4.35,0,1.48)],m['path'],.055)
    seen=bead('Passing beam reaches the route',(4.25,0,1.52),.19,m['flame'])
    cue=spec['speech'][1]

    def pose(t):
        rotor.rotation_euler.z=SPEED*(t-.70)
        seen.hide_render=((t-.70+.28)%5)>.56
        if t<cue:
            camera(cam,(0,0,1.36),(4.1,-7.2,4.1),9.35)
        else:
            camera(cam,(0,0,1.36),(.05,-1.8,9.4),9.35)
    return pose


def gear(name, teeth, radius, center, m):
    parent=group(name,center)
    cylinder('Gear web',radius-.075,.15,0,m['brass'],parent,sides=max(teeth*2,36),edge=.012)
    cylinder('Hollow hub', radius*.28,.33,0,m['iron'],parent,sides=36,edge=.016)
    for tooth in range(teeth):
        phase=tooth*tau/teeth
        rad=radius+.041
        wedge=block('Spur tooth',(rad*cos(phase),rad*sin(phase),0),
                    (.19, radius*tau/teeth*.43,.15),m['brass'],parent,edge=.009)
        wedge.rotation_euler.z=phase
    return parent


def drive(cam,m,spec):
    deck(m)
    small=gear('Twelve-tooth drive pinion',12,.42,(-1.1,.28,.95),m)
    large=gear('Thirty-six-tooth driven wheel',36,1.26,(.58,.28,.95),m)
    lifted=group('Weight',(-2.32,-.15,1.05))
    cylinder('Hanging mass',.24,.53,0,m['iron'],lifted,sides=36,edge=.028)
    cap = cylinder('Winding drum',.31,.37,1.45,m['wood'],sides=42,edge=.025)
    cap.location.x,cap.location.y=-1.10,.28
    line('Winding spool seam',[(-.81,.28,1.58),(-.81,.28,1.33)],m['path'],.015)
    line('Route to weight pulley',[(-.81,.28,1.57),(-1.19,-.14,1.45),(-2.33,-.15,1.62)],
         m['path'],.027)
    pulley=cylinder('Rope pulley',.16,.10,1.63,m['brass'],sides=32,edge=.012)
    pulley.location.x,pulley.location.y=-2.32,-.15
    pulley.rotation_euler.x=pi/2
    cord=block('Loaded vertical rope',(-2.32,-.15,1.5),(.036,.036,1),m['path'],edge=.006)
    shaft = cylinder('Lens spindle',.084,1.3,1.62,m['iron'],sides=36,edge=.008)
    shaft.location.x,shaft.location.y=.58,.28
    rotor=lens_cage(m,location=(.58,.28,2.90))
    rotor.scale=(.5,.5,.5)
    flame((.58,.28,2.90),m)

    def pose(t):
        progress=min(1.,t/spec['duration'])
        small.rotation_euler.z=-4.4*progress
        cap.rotation_euler.z=small.rotation_euler.z
        large.rotation_euler.z=4.4*progress/3+pi/36
        rotor.rotation_euler.z=large.rotation_euler.z
        lifted.location.z=1.12-.80*progress
        top=1.60
        lower=lifted.location.z+.25
        cord.location.z=(top+lower)*.5
        cord.scale.z=top-lower
        camera(cam,(-.3,-.02,1.54),(1.5,-7.8,6.7),6.4)
    return pose


def returning(cam,m,spec):
    deck(m)
    rotor=lens_cage(m,location=(-2.86,0,1.64))
    lamp((-2.86,0,1.64),m)
    radial_beams(m,rotor,2.22)
    partition=block('Two views divide',(0.,0.,.06),(.052,6.8,.08),m['path'],edge=.008)
    block('Ocean view',(2.74,0.,-.20),(5.33,6.35,.23),m['deep sea'],edge=.065)
    ship=boat('Fixed observer in the second view',(2.63,-.57,.01),m)
    ship.rotation_euler.z=-1.15
    position=(4.81,1.71,.05)
    tower=lighthouse(m)
    tower.location=position
    tower.scale=(.44,.44,.44)
    beam=line('Beam reached a fixed heading',[(4.81,1.71,1.17),(2.63,-.57,.33)],m['beam'],.046)
    splash=bead('Signal seen at sea',(2.63,-.57,.76),.13,m['flame'])
    t0=spec['duration']-6.55

    def pose(t):
        rotor.rotation_euler.z=SPEED*(t-t0)
        is_visible=((t-t0+.25)%5)<.5
        beam.hide_render=splash.hide_render=not is_visible
        camera(cam,(0,-.2,1.03),(1.6,-7.8,5.9),11.4)
    return pose


BUILDERS=(coast,optical_bench,optical_steps,voyage,wheel,drive,returning)


def build(index,spec):
    scene,cam=setup(index)
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.045,.085,.135,1)
    scene.eevee.shadow_ray_count=1
    for light in bpy.data.lights:
        light.use_shadow_jitter=False
        light.use_shadow=light.name=='Window'
    return scene,BUILDERS[index](cam,finishes(),spec)


def identical_source(frame,spec):
    """Reuse poses after the visible motion settles or returns to an identical phase."""
    sid=spec['id']
    s1=spec['speech'][-1]
    if sid=='coast':
        boundary=round(s1*30)
        start=0 if frame<boundary else boundary
        return start+(frame-start)%150
    if sid=='bench':
        start=round((s1+.25)*30)
        stop=round((s1+1.80)*30)
        if frame < start:
            return 0
        return min(frame,stop)
    if sid=='steps':
        start=round((s1-.56)*30)
        stop=round((s1+3.30)*30)
        if frame < start:
            return 0
        return min(frame,stop)
    if sid=='voyage':
        start=round(max(0,s1-1.15)*30)
        stop=round((s1+5.55)*30)
        if frame<start:
            return 0
        return min(frame,stop)
    if sid=='wheel':
        boundary=round(s1*30)
        start=0 if frame<boundary else boundary
        return start+(frame-start)%150
    if sid=='return':
        return frame%150
    return frame


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing',type=Path,required=True)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--shot',type=int,required=True)
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    clock=json.loads((HERE/'visual-clock.json').read_text())[str(args.shot)]
    scene,pose=build(args.shot,clock)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(
            scene,pose,count,lambda _: {},model=lambda _: None):
        return
    scene.render.resolution_percentage=38 if args.preview else 100
    output=args.directory/f'shot-{args.shot}'
    output.mkdir(exist_ok=True,parents=True)
    for frame in range(0,count,5 if args.preview else 1):
        target=output/f'{frame:05d}.jpg'
        if target.exists():
            continue
        source=output/f'{identical_source(frame,clock):05d}.jpg'
        if source!=target and source.is_file():
            target.hardlink_to(source)
            continue
        pose(frame/30)
        scene.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
