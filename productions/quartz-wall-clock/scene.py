"""Original Blender scenes for the quartz clock episode."""
import argparse
import json
from math import cos, floor, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
shapes = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet/scene.py'))
block, cylinder, ease, group, material, pipe, ring, setup, surface = (
    shapes[name] for name in ('block', 'cylinder', 'ease', 'group', 'material',
                              'pipe', 'ring', 'setup', 'surface')
)


def camera(obj, center, direction, width):
    back = Vector(direction).normalized()
    right = Vector((0, 1, 0)).cross(back).normalized()
    up = back.cross(right)
    obj.location = Vector(center) + 18*back
    obj.rotation_euler = Matrix((right, up, back)).transposed().to_euler()
    obj.data.ortho_scale = width


def palette():
    return {name: material(name, color, metal, roughness, glow) for name, color, metal, roughness, glow in (
        ('ink', (.019, .033, .048), .17, .34, 0),
        ('night', (.025, .072, .102), .15, .45, 0),
        ('white', (.81, .817, .755), .06, .31, 0),
        ('tan', (.42, .291, .166), .24, .44, 0),
        ('brass', (.76, .44, .13), .58, .31, 0),
        ('steel', (.43, .55, .61), .69, .25, 0),
        ('copper', (.77, .265, .075), .45, .34, 0),
        ('green', (.036, .29, .242), .14, .38, 0),
        ('mint', (.10, .72, .65), .24, .28, .21),
        ('red', (.87, .11, .055), .21, .37, .11),
        ('crystal', (.68, .88, .91), .27, .26, 0),
        ('blue', (.049, .36, .86), .22, .35, .12),
    )}


def text(body, x, y, z, size, finish, parent=None):
    data = bpy.data.curves.new(body, 'FONT')
    data.body = body
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.size = size
    data.extrude = .002
    item = bpy.data.objects.new(body, data)
    bpy.context.collection.objects.link(item)
    item.parent = parent
    item.location = (x, y, z)
    item.data.materials.append(finish)
    return item


def annulus(name, outer, inner, bottom, top, finish, parent=None):
    return ring(name, ((inner, bottom), (outer, bottom), (outer, top), (inner, top)),
                finish, parent, sides=96)


def pin(name, position, radius, depth, finish, parent=None):
    base = group(name + ' center', position, parent)
    return cylinder(name, radius, depth, 0, finish, base, sides=32, edge=.012)


def dial(m, parent, r, accent, *, face=True):
    if face:
        cylinder('Clock case', r + .11, .29, .03, m['ink'], parent)
        annulus('Bezel', r+.095, r-.028, .11, .255, m['brass'], parent)
        cylinder('Ivory dial', r-.027, .095, .133, m['white'], parent)
        for i in range(60):
            line = group(f'Minute index {i}', parent=parent)
            line.rotation_euler.z = -i*tau/60
            major = i % 5 == 0
            block('Index', (0, r*(.89 if major else .925), .19),
                  (r*(.028 if major else .010), r*(.076 if major else .044), .014),
                  m['ink'], line, edge=.004)
        for i in range(1, 13):
            angle = i*tau/12
            text(str(i), r*.73*sin(angle), r*.73*cos(angle), .191, r*.19, m['ink'], parent)
        text('QUARTZ', 0, -r*.34, .191, r*.086, m['ink'], parent)
        for name, angle, length, width in (('Hour', -pi/3, .49, .036), ('Minute', pi/3, .65, .023)):
            axle = group(name + ' arbor', (0, 0, .24), parent)
            axle.rotation_euler.z = angle
            block(name + ' hand', (0, r*length*.48, 0), (width*r, r*length, .046),
                  m['ink'], axle, edge=.012)
    axle = group('Seconds arbor', (0, 0, .33), parent)
    block('Seconds hand', (0, r*.36, 0), (r*.021, r*.99, .039), accent, axle, edge=.008)
    cylinder('Seconds hand counterweight cap', r*.055, .09, .016, accent, axle, sides=32)
    return axle


def clock_angle(t):
    cycle = t + .16
    return floor(cycle) + ease(cycle % 1, .00, .14)


def room(m, cam, last):
    block('Painted wall', (0, 0, -.45), (22, 15, .40), m['night'])
    block('Oak ledge', (0, -2.52, -.16), (16, .38, .74), m['tan'])
    block('Book end', (-4.20, -1.84, -.02), (.35, .91, .55), m['green'])
    block('Book end', (-3.82, -1.78, -.02), (.29, 1.08, .57), m['brass'])
    block('Book end', (-3.49, -1.90, -.02), (.27, .80, .53), m['white'])
    body = group('Wall clock', (0, .30, .10))
    hand = dial(m, body, 2.12, m['red'])
    camera(cam, (0, .08, 0), (.04, -.08, 1), 10.2 if last else 9.9)

    def pose(t):
        hand.rotation_euler.z = -.58 - clock_angle(t)*tau/60
    return pose


def tooth_wheel(name, location, teeth, module, finish, parent, angle):
    # The flank profile is simplified. The pitch circle dimensions drive the kinematics.
    part = group(name, location, parent)
    pitch = teeth*module/2
    inner, outer = pitch-1.05*module, pitch+.77*module
    vertices = []
    for z in (-.09, .09):
        for index in range(teeth):
            for offset, radius in ((-.42, inner), (-.22, inner), (-.15, outer),
                                   (.15, outer), (.22, inner), (.42, inner)):
                phase = tau*(index+offset)/teeth + angle
                vertices.append((radius*cos(phase), radius*sin(phase), z))
    count = teeth*6
    faces = [tuple(reversed(range(count))), tuple(range(count, 2*count))]
    faces.extend((i, (i+1)%count, (i+1)%count+count, count+i) for i in range(count))
    surface(name + ' tooth profile', vertices, faces, finish, part)
    cylinder(name + ' hub', pitch*.45, .24, .07, finish, part, sides=32)
    return part


def drive(m):
    a = group('Rotor drive arbor', (-2.4, .10, .15))
    b = group('Transfer arbor', (-.30, .10, .15))
    c = group('Seconds drive arbor', (-.30, 2.152, .15))
    tooth_wheel('Input pinion', (0, 0, .38), 10, .06, m['brass'], a, 0)
    tooth_wheel('First driven wheel', (0, 0, .38), 60, .06, m['white'], b, pi+pi/60)
    tooth_wheel('Second pinion', (0, 0, .74), 12, .057, m['brass'], b, pi/2)
    tooth_wheel('Output wheel', (0, 0, .74), 60, .057, m['mint'], c, -pi/2+pi/60)
    for center in (a, b, c):
        pin('Pivot', (0, 0, 1.), .075, .25, m['steel'], center)
    for pole in (0, 1):
        ring('Rotor magnet pole', ((0,.02),(.47,.02),(.47,.23),(0,.23)),
             m[['red','blue'][pole]], a, start=pole*pi, end=(pole+1)*pi, sides=40)
    block('Enamelled copper coil', (-3.21, -.30, .29), (1.17, .6, .31), m['copper'])
    for index in range(18):
        block('Coil turn', (-3.75+.06*index, -.30, .455), (.023,.58,.014), m['brass'], edge=.006)
    return a, b, c


def gears(m, cam, early, speech):
    block('Bench', (0,0,-.41), (18,14,.48), m['night'])
    block('Mechanism back plate', (-1.50,.94,-.08), (5.8,5.3,.37), m['ink'])
    a, b, c = drive(m)
    clock = group('Face reference aligned with gears', (3.22,.77,.12))
    face_hand = dial(m, clock, 1.56, m['red'], face=early)
    if early:
        camera(cam, (-.27,.91,.1), (.07,-.15,1), 11.05)
        circuit = group('Oscillator circuit on back plate', (-2.44,-.82,.22))
        block('Control board',(0,0,0),(1.49,.72,.09),m['green'],circuit)
        block('Divider IC',(-.20,0,.08),(.45,.24,.09),m['ink'],circuit)
        block('Metal crystal can',(.40,0,.08),(.38,.19,.16),m['steel'],circuit,edge=.06)
        lamp = pin('One-second command',(0,.21,.14),.088,.048,m['mint'],circuit)
        for x in (-.44,-.30,-.12,.09,.23,.41):
            block('Control PCB traces',(x,0,.048),(.023,.54,.011),m['brass'],circuit,edge=.005)
        text('180°',-2.05,1.04,.70,.35,m['white'])
        text('6°',4.65,2.44,.31,.34,m['red'])
    else:
        for child in face_hand.children:
            child.hide_render = True
        for name, x, y in (('6 : 1', -2.69, 1.53), ('5 : 1', 1.36, 2.86)):
            text(name, x, y, 1.33, .39, m['ink'])
        text('OUTPUT', -.26, 3.65, 1.36, .35, m['ink'])
        for i in range(13):
            marker = group('Seconds shaft angle scale', (-.30,2.152,1.26))
            marker.rotation_euler.z = -.26-i*tau/60
            block('Six-degree tick', (0,1.53,0), (.045,.16,.04),
                  m['ink'] if i%5==0 else m['steel'],marker,edge=.010)
    for obj in c.children:
        if obj.name.startswith('Output wheel'):
            block('Output witness mark', (0, .98, .37), (.072,.60,.04), m['red'], obj, edge=.012)

    def pose(t):
        turns = clock_angle(t)
        a.rotation_euler.z = -turns*pi
        b.rotation_euler.z = turns*pi/6
        c.rotation_euler.z = -turns*pi/30
        face_hand.rotation_euler.z = -.58 + c.rotation_euler.z
        if early:
            lamp.hide_render = ((t+.16)%1) > .19
            move = ease(t, speech[-1]+.72, speech[-1]+1.77)
            camera(cam, (-.27-1.35*move,.91-.56*move,.1), (.07,-.15,1), 11.05-2.2*move)
        else:
            move = ease(t,speech[-1]-1.15,speech[-1]-.25)
            camera(cam, (-1.36+1.12*move, .02+1.32*move,.86), (.22,-.65+move*.44,1),
                   7.75-1.1*move)
    return pose


def rack(m, cam, speech):
    block('Studio floor', (0,0,-.48), (24,15,.55), m['night'])
    cabinet = group('Broadcast timing equipment', (-1.3,.24,0))
    for i in range(3):
        x = (i-1)*1.26
        block('Instrument rack', (x,0,.24), (1.18,4.15,.72), m['tan'], cabinet)
        block('Instrument fascia', (x,.04,.64), (1.04,3.95,.12), m['ink'], cabinet)
        for row in range(3):
            y = -1.37 + row*1.28
            block('Meter panel', (x,y,.73), (.87,1.12,.14), m['steel'], cabinet)
            pin('Round meter', (x,y+.14,.84), .28,.12,m['white'],cabinet)
            block('Meter needle', (x+.042,y+.19,.91), (.16,.019,.014), m['ink'], cabinet)
            for col in (-1, 0, 1):
                pin('Instrument knob', (x+.23*col,y-.35,.85), .061,.11,m['ink'],cabinet)
    text('1959', -1.31, 2.78, .1, .47, m['white'])
    watch = group('1969 wrist quartz size illustration', (2.48,.19,.03))
    block('Leather strap', (0,0,.10), (.99,4.12,.22), m['tan'], watch, edge=.10)
    for offset in (-.055,.055):
        block('Buckle rail', (.76*offset, 1.88,.21), (.98,.072,.14), m['steel'], watch)
    annulus('Watch bezel', .83,.71,.14,.37,m['steel'],watch)
    watch_hand = dial(m, watch, .72, m['red'])
    watch.scale = (.24,)*3
    text('1969', 2.48, 1.15, .1, .39, m['white'])
    stage = speech[-1]

    def pose(t):
        compare = ease(t, speech[1]+.4, speech[1]+1.4)
        closer = ease(t, stage+.24, stage+1.74)
        camera(cam, (-1.21+compare*1.50+closer*2.19,.27-.08*closer,0),
               (.20,-.23,1), 7.5+compare*2.5-closer*7.45)
        watch_hand.rotation_euler.z = -.74 - clock_angle(t)*tau/60
    return pose


def fork_parts(m, parent, finish, scale=1.0):
    block('Stem', (0,-1.26*scale,.16), (.26*scale,.82*scale,.19), finish,parent)
    block('Fork bridge', (0,-.73*scale,.16), (1.19*scale,.25*scale,.20), finish,parent)
    tines = []
    for side in (-1, 1):
        tine = group('Tine root', (side*.46*scale,-.70*scale,0),parent)
        block('Tine', (0,.98*scale,.16), (.25*scale,2.02*scale,.19), finish,tine)
        tines.append(tine)
    return tines


def forks(m, cam, speech):
    block('Work surface',(0,0,-.32),(20,14,.55),m['night'])
    left = group('Steel sounding fork',(-2.45,.18,0))
    right = group('Quartz fork assembly',(2.12,.19,0))
    old = fork_parts(m,left,m['steel'],1.02)
    modern = fork_parts(m,right,m['crystal'],1.02)
    block('Quartz package base',(0,0,-.09),(1.94,3.92,.23),m['ink'],right)
    for sign in (-1,1):
        block('Electrode contact',(sign*.46,-.48,.272),(.15,.45,.027),m['brass'],right)
    striker = group('Rubber-headed striker',(-4.37,.4,.18))
    block('Striker handle',(-.43,0,0),(.76,.18,.15),m['tan'],striker)
    pin('Striker head',(0,0,0),.19,.27,m['red'],striker)
    text('ACOUSTIC',-2.45,2.32,.20,.30,m['steel'])
    text('QUARTZ',2.12,2.32,.20,.30,m['mint'])
    def pose(t):
        start = speech[1]+.25
        x = t-start
        striker.location.x = -4.37 + 1.18*(ease(x,-.50,.05)-ease(x,.06,.52))
        angle = .11*sin(x*12)*max(0,1-x/2.4) if x >= 0 else 0
        for sign, tine in zip((-1,1), old, strict=True):
            tine.rotation_euler.z = sign*angle
        y = t-speech[2]
        quartz = .10*sin(y*11)*max(0,1-y/3.6) if y >= 0 else 0
        for sign, tine in zip((-1,1), modern, strict=True):
            tine.rotation_euler.z = sign*quartz
        steel = ease(t,speech[1]-.75,speech[1]-.10)
        crystal = ease(t,speech[2]-.62,speech[2]-.08)
        camera(cam,(-.20-2.14*steel+4.46*crystal,.24,0),(.05,-.14,1),
               9.45-2.2*steel-.12*crystal)
    return pose


def feedback(m, cam, speech):
    block('Electronics mat',(0,0,-.28),(19,13,.51),m['night'])
    block('Oscillator board',(0,.2,.04),(8.5,4.15,.17),m['green'])
    crystal = group('Quartz',(-.21,.30,.14))
    tines = fork_parts(m,crystal,m['crystal'],1.04)
    block('Amplifier',(2.37,.39,.26),(1.85,1.26,.28),m['ink'])
    text('AMP',2.37,.39,.407,.24,m['white'])
    paths = [
        [(-.71,-.48,.16),(-1.33,-.48,.16),(-1.33,1.46,.16),(2.37,1.46,.16),(2.37,1.04,.16)],
        [(2.37,-.25,.16),(2.37,-1.40,.16),(.23,-1.40,.16),(.23,-.59,.16)]]
    lamps = []
    for i, path in enumerate(paths):
        pipe('Board feedback trace',path,.038,m['brass'])
        lamps.append([pin('Signal sample',xyz,.10,.065,m['mint']) for xyz in path])
        text('SENSE' if i==0 else 'DRIVE',.53,1.72 if i==0 else -1.74,.15,.25,m['white'])
    camera(cam,(0,.30,0),(.06,-.17,1),10.15)

    def pose(t):
        cycle = (t-speech[0]) % 2.2
        active = 1 if cycle<.85 else 0
        fraction = (cycle/.85 if active else (cycle-.85)/1.35)
        for i, points in enumerate(lamps):
            for j, point in enumerate(points):
                point.hide_render = i!=active or j!=min(len(points)-1,int(fraction*len(points)))
        for sign, tine in zip((-1,1),tines,strict=True):
            tine.rotation_euler.z = sign*.12*sin(cycle*tau/2.2)
    return pose


def dividers(m, cam, speech):
    block('Instrument panel',(0,0,-.29),(22,12,.52),m['night'])
    rows = []
    for index, (x, label) in enumerate(zip((-4.0,-1.85,.30,2.45,4.60),
                                          ('IN','/ 2','/ 2','/ 2','OUT'),strict=True)):
        block('Frequency gate',(x,.36,0),(1.8,2.0,.31),m['ink'])
        text(label,x,.84,.18,.36,m['white'])
        rows.append(pin('Gate indicator',(x,-.04,.28),.31,.18,m['mint']))
        if index<3:
            pipe('Trace to the next gate',[(x+.84,.35,.09),(x+1.31,.35,.09)],.028,m['brass'])
    counts = [('32768 Hz',-4.),('16384',-1.85),('8192',.30),('4096',2.45),('1 Hz',4.60)]
    for label,x in counts:
        text(label,x,1.72,.12,.36,m['mint'])
    text('15 STAGES',.3,-1.20,.12,.34,m['white'])
    text('...',3.53,.45,.12,.38,m['white'])
    camera(cam,(.28,.10,0),(0,-.08,1),12.4)

    def pose(t):
        events = floor(max(0,t-speech[1]+.4)/.28)
        for i, light in enumerate(rows):
            if i == 4:
                light.hide_render = t < speech[2]
            else:
                light.hide_render = not ((events // (2**i))%2)
    return pose


def motor(m, cam, speech):
    block('Cutaway bench',(0,0,-.34),(21,13,.53),m['night'])
    rotor = group('Permanent magnet rotor',(1.55,.18,.30))
    for pole, color in enumerate(('red','blue')):
        ring(color+' rotor pole',((0,.05),(1.26,.05),(1.26,.33),(0,.33)),m[color],rotor,
             start=pole*pi-pi/2,end=(pole+1)*pi-pi/2,sides=48)
    text('N',.70,0,.352,.34,m['white'],rotor)
    text('S',-.70,0,.352,.34,m['white'],rotor)
    cylinder('Rotor shaft',.20,.67,.16,m['steel'],rotor,sides=40)
    stator = group('Asymmetric stator',(1.55,.18,.0))
    for direction in (0, pi):
        vertices = []
        count = 66
        for index in range(count):
            local = -1.49 + 2.98*index/(count-1)
            phase = direction + local
            notch = .18 * max(0, 1-abs(local-(pi/2-.22))/.11)
            vertices.extend((r*cos(phase),r*sin(phase),z)
                            for r,z in ((1.42+notch,.13),(2.01,.13),
                                        (2.01,.46),(1.42+notch,.46)))
        faces = [(i*4+j,(i+1)*4+j,(i+1)*4+(j+1)%4,i*4+(j+1)%4)
                 for i in range(count-1) for j in range(4)]
        faces.extend([(3,2,1,0),tuple(range((count-1)*4,count*4))])
        surface('Stator shoe with recessed parking position',vertices,faces,m['steel'],stator)
    pipe('Upper stator limb',[(-3.85,.49,.24),(-.73,1.5,.24),
                             (2.38,1.81,.24)],.205,m['steel'])
    pipe('Lower stator limb',[(-3.85,-.12,.24),(-.73,-1.27,.24),
                             (2.38,-1.46,.24)],.205,m['steel'])
    for index in range(25):
        block('Coil winding',(-3.72+.088*index,.21,.48),(.066,1.10,.40),m['copper'],edge=.015)
    pulses = []
    for symbol,color in (('+','red'),('−','blue')):
        indicator = text(symbol,-2.68,1.71,.27,.75,m[color])
        indicator.name = 'Coil polarity '+symbol
        pulses.append(indicator)
    camera(cam,(-.38,.25,.04),(.09,-.10,1),10.65)
    start = speech[1]+.30

    def pose(t):
        progress = max(0,t-start)
        step = floor(progress/1.45)
        phase = progress - step*1.45
        pulse_rotation = (pi-.22)*ease(phase,.19,.78)
        detent_rotation = .22*ease(phase,.84,1.03)
        rotor.rotation_euler.z = -.22 - pi*step - pulse_rotation - detent_rotation
        polarity = 1 if step%2==0 else -1
        energized = t>=start and .12<=phase<=.84
        for item, sign in zip(pulses,(1,-1),strict=True):
            item.hide_render = not energized or sign!=polarity
    return pose


def sweep(m, cam, speech):
    block('Side by side bench',(0,0,-.33),(21,13,.53),m['night'])
    clocks = [group(name, (x,.24,.12)) for name,x in (('Step clock',-2.25),('Sweep clock',2.25))]
    hands = [dial(m, body,1.70, m[color]) for body,color in zip(clocks,('red','blue'),strict=True)]
    for name,body in zip(('1 STEP / SEC','FINE STEPS'),clocks,strict=True):
        text(name,0,2.20,.14,.25,m['white'],body)
    start = speech[-1]+.3
    counter = [text(str(i)+' SEC',0,-1.85,.15,.33,m['mint']) for i in range(4)]
    camera(cam,(0,.17,0),(0,-.06,1),10.9)

    def pose(t):
        elapsed = max(0,min(3,t-start))
        step = min(3, floor(elapsed+.0001))
        fine = min(3, floor(elapsed*8+.0001)/8)
        for hand,value in zip(hands,(step,fine),strict=True):
            hand.rotation_euler.z = .21-value*tau/60
        for i, item in enumerate(counter):
            item.hide_render = i!=step
    return pose


def build(index, shot):
    scene, cam = setup(index)
    scene.eevee.taa_render_samples = 5
    mats = palette()
    speech = shot['speech']
    builders = (
        lambda: room(mats,cam,False), lambda: gears(mats,cam,True,speech),
        lambda: rack(mats,cam,speech), lambda: forks(mats,cam,speech),
        lambda: feedback(mats,cam,speech), lambda: dividers(mats,cam,speech),
        lambda: motor(mats,cam,speech), lambda: gears(mats,cam,False,speech),
        lambda: sweep(mats,cam,speech), lambda: room(mats,cam,True),
    )
    return scene, builders[index]()


def visual_state(index, frame, shot):
    """Deduplicate only poses that evaluate to the same visible state."""
    t = frame/30
    speech = shot['speech']
    if index == 1:
        return (round(clock_angle(t),6), round(ease(t,speech[-1]+.72,speech[-1]+1.77),6),
                ((t+.16)%1)>.19)
    if index in (0, 9):
        return round(clock_angle(t),6)
    if index == 2:
        return (round(ease(t,speech[1]+.4,speech[1]+1.4),6),
                round(ease(t,speech[-1]+.24,speech[-1]+1.74),6),
                round(clock_angle(t),6) if t>=speech[1] else None)
    if index == 3:
        if t<speech[1]-.75:
            return 'both forks'
        if speech[1]+2.65<t<speech[2]-.62:
            return 'steel at rest'
        if t>speech[2]+3.6:
            return 'crystal at rest'
    if index == 4:
        return frame%66
    if index == 5:
        return (floor(max(0,t-speech[1]+.4)/.28)%16, t>=speech[2])
    if index == 6:
        if t<speech[1]+.30:
            return 'parked'
    if index == 8:
        return min(24,floor(max(0,t-speech[-1]-.3)*8+.0001))
    if index == 7:
        return (round(clock_angle(t),6),
                round(ease(t,speech[-1]-1.15,speech[-1]-.25),6))
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing',type=Path,required=True)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--shot',type=int,required=True)
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    shot = json.loads((HERE/'visual-clock.json').read_text())[str(args.shot)]
    scene, pose = build(args.shot,shot)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(
            scene,pose,count,lambda _: {},model=lambda _:None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    if args.preview:
        scene.eevee.taa_render_samples = 3
    directory = args.directory/f'shot-{args.shot}'
    directory.mkdir(parents=True,exist_ok=True)
    states = {}
    for frame in range(0,count,5 if args.preview else 1):
        path = directory/f'{frame:05d}.jpg'
        state = visual_state(args.shot, frame, shot)
        if not path.is_file():
            if (previous := states.get(state)) is not None:
                path.hardlink_to(previous)
            else:
                pose(frame/30)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        states[state] = path


if __name__ == '__main__':
    main()
