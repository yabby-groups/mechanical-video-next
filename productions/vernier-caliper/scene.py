"""An original Series 530 style caliper and a long-vernier demonstration."""
import argparse
import json
from math import cos, sin, tau
from pathlib import Path
import shutil
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import area, render_settings, studio_world, surface

SCALE = .05
PITCH = 1.95
PIN = 12.35
BORE = 24.60
CHIP = .35
FPS = 30


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render_settings(scene, 'BLENDER_EEVEE', 1920, 1080, 16)
    studio_world(scene, (.27, .37, .49), .39)
    scene.render.fps = FPS
    area(scene, 'Softbox', (-3, 1, 7), (1, 0, 0), 1200, [8, 3], (1, .93, .84))
    area(scene, 'Edge strip', (5, -4, 4), (1, -.6, 0), 750, [6, 2.5], (.59, .79, 1))
    area(scene, 'Key reflection', (4, 5, 6), (2, 0, 0), 950, [5, 4])
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    scene.camera = cam
    return scene, cam


def pigment(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.new('ShaderNodeEmission')
    shader.inputs['Color'].default_value = (*rgb, 1)
    mat.node_tree.links.new(shader.outputs['Emission'], nodes['Material Output'].inputs['Surface'])
    return mat


def finishes():
    return {
        'steel': surface('Satin stainless', (.47, .53, .56), .72, .29,
                         grain=(10, 240, 130), bump=.003, anisotropy=.26),
        'polished': surface('Polished contact and screw', (.62, .70, .75), .76, .23),
        'engraving': pigment('Dark engraving', (.008, .014, .02)),
        'brass': surface('Turned brass', (.78, .40, .09), .65, .29),
        'ring': surface('Machined phosphor bronze', (.62, .29, .08), .56, .33,
                        grain=(18, 18, 170), bump=.004),
        'bench': surface('Blue-black bench', (.023, .055, .085), .15, .52),
        'dark': pigment('Diagram navy', (.019, .05, .086)),
        'cyan': pigment('Main scale teal', (.04, .68, .76)),
        'amber': pigment('Vernier orange', (.99, .35, .052)),
        'white': pigment('Cool white', (.82, .91, .98)),
        'muted': pigment('Diagram grid', (.11, .22, .32)),
    }


def mesh(name, vertices, faces, mat, parent=None, bevel=0):
    geometry = bpy.data.meshes.new(name)
    geometry.from_pydata(vertices, [], faces)
    geometry.update()
    obj = bpy.data.objects.new(name, geometry)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    geometry.materials.append(mat)
    if bevel:
        edges = obj.modifiers.new('Machined edges', 'BEVEL')
        edges.width, edges.segments = bevel, 3
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def profile(name, points, low, high, mat, parent=None, bevel=.012):
    count = len(points)
    signed_area = sum(x0*y1-x1*y0 for (x0,y0),(x1,y1) in zip(points, points[1:]+points[:1]))
    if signed_area < 0:
        points = points[::-1]
    vertices = [(x, y, z) for z in (low, high) for x, y in points]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2*count))]
    faces.extend((i, (i+1) % count, (i+1) % count+count, i+count) for i in range(count))
    return mesh(name, vertices, faces, mat, parent, bevel)


def rectangle(name, x0, x1, y0, y1, low, high, mat, parent=None, bevel=0):
    return profile(name, [(x0,y0),(x1,y0),(x1,y1),(x0,y1)], low, high, mat, parent, bevel)


def disk(name, radius, depth, x, y, z, mat, parent=None, bevel=.012):
    polygon = [(x+radius*cos(i*tau/80),y+radius*sin(i*tau/80)) for i in range(80)]
    return profile(name, polygon, z-depth/2, z+depth/2, mat, parent, bevel)


def ring(name, inner, outer, x, y, low, high, mat):
    steps = 96
    vertices = [(x+r*cos(tau*i/steps), y+r*sin(tau*i/steps), z)
                for z in (low,high) for r in (inner,outer) for i in range(steps)]
    faces = []
    for i in range(steps):
        j = (i+1) % steps
        faces.extend(((i,j,j+2*steps,i+2*steps),
                      (i+steps,i+3*steps,j+3*steps,j+steps),
                      (i+2*steps,j+2*steps,j+3*steps,i+3*steps),
                      (i,i+steps,j+steps,j)))
    return mesh(name, vertices, [face[::-1] for face in faces], mat, bevel=.026)


def text(name, body, x, y, z, size, mat, parent=None, align='CENTER'):
    glyphs = bpy.data.curves.new(name, 'FONT')
    glyphs.body, glyphs.size, glyphs.align_x = body, size, align
    obj = bpy.data.objects.new(name, glyphs)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = (x,y,z)
    glyphs.materials.append(mat)
    return obj


def empty(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    return obj


def ticks(prefix, count, pitch, end_y, height, z, mat, parent=None, *, digits=True, width=.010):
    result = []
    for index in range(count):
        x = index*pitch
        long = index % 5 == 0
        tip = end_y+height*(1 if long else .72)
        mark = rectangle(f'{prefix} {index}', -width/2,width/2,min(end_y,tip),max(end_y,tip),
                         z,z+.003,mat,parent)
        mark.location.x = x
        result.append(mark)
        mark_number = index % (10 if prefix == 'Main tick' else 2) == 0
        if digits and mark_number:
            label = str(index if prefix == 'Main tick' else index//2)
            text(f'{prefix} number {label}',label,x,end_y+height+(.023 if height>0 else -.112),
                 z+.006,.087,mat,parent)
    return result


def camera(cam, x, y, scale, tilt=(0,0)):
    cam.location = (x+tilt[0],y+tilt[1],11)
    forward = (Vector((x,y,0))-cam.location).normalized()
    right = forward.cross(Vector((0,1,0))).normalized()
    up = right.cross(forward)
    cam.rotation_euler = Matrix((right,up,-forward)).transposed().to_euler()
    cam.data.ortho_scale = scale


def smooth(t, start, end):
    u = min(1, max(0, (t-start)/(end-start)))
    return u*u*(3-2*u)


def mix(a,b,w):
    return a+(b-a)*w


def interval(name, x0, x1, y, z, material):
    return rectangle(name,x0,x1,y-.010,y+.010,z,z+.003,material)


def caliper(mats):
    steel, dark = mats['steel'], mats['engraving']
    slider = empty('Slider')
    rectangle('Main beam',-.65,7.72,-.43,.38,-.13,.04,steel,bevel=.022)
    profile('Fixed outer jaw',[(-.65,-.35),(0,-.35),(0,-2.04),(-.20,-2.04),
            (-.34,-1.85),(-.61,-.83)],-.14,.05,steel,bevel=.024)
    profile('Moving outer jaw',[(0,-.46),(.69,-.46),(.49,-.99),(.24,-1.91),
            (.14,-2.04),(0,-2.04)],-.14,.05,steel,slider,.023)
    profile('Fixed inside jaw',[(-.61,.35),(.20,.35),(.18,.56),(.15,.84),
            (.10,1.13),(0,1.34),(0,.77),(-.10,.57),(-.40,.52),(-.61,.54)],
            -.04,.081,steel,bevel=.010)
    profile('Moving inside jaw',[(0,1.34),(0,.76),(.11,.58),(.30,.51),(.62,.52),
            (.62,.37),(-.20,.37),(-.18,.59),(-.14,.90),(-.085,1.14)],
            -.19,-.058,steel,slider,.010)
    rectangle('Vernier carrier',-.08,2.88,-.82,-.38,-.18,.063,steel,slider,.020)
    rectangle('Slider upper rail',.18,2.88,.38,.61,-.17,.082,steel,slider,.018)
    rectangle('Vernier rear slide',-.08,2.88,-.46,.45,-.235,-.142,mats['polished'],slider,.017)
    rectangle('Depth rod',2.55,7.73,-.09,.07,-.203,-.148,mats['polished'],slider,.009)
    disk('Thumb wheel',.17,.12,2.58,-.82,-.075,mats['polished'],slider)
    disk('Lock screw head',.12,.10,1.51,.70,.028,mats['polished'],slider)
    rectangle('Lock stem',1.469,1.548,.55,.681,-.02,.067,steel,slider,.01)
    for index in range(18):
        a = index*tau/18
        disk(f'Screw knurl {index}',.013,.098,1.51+.109*cos(a),.70+.109*sin(a),
             .028,mats['polished'],slider,.003)
    rectangle('Lock slot',1.44,1.58,.687,.715,.078,.081,dark,slider)
    ticks('Main tick',151,SCALE,-.369,.155,.047,dark)
    ticks('Vernier tick',21,PITCH*SCALE,-.430,-.139,.071,dark,slider)
    text('Vernier precision','0.05 mm',2.54,-.65,.073,.095,dark,slider)
    return slider


def pin_detail(name, diameter, mat):
    pin = disk(name, diameter*SCALE/2,.27,diameter*SCALE/2,-1.50,-.018,mat,bevel=.018)
    return pin


def spotlight(name, x, low, high, mat, parent=None, *, width=.011):
    return rectangle(name,x-width/2,x+width/2,low,high,.090,.099,mat,parent)


def physical(shot, duration, starts, cam, mats):
    sled = caliper(mats)
    rectangle('Bench',-30,30,-30,30,-.53,-.51,mats['bench'])
    pin = pin_detail('Gauge pin', PIN, mats['brass']) if shot in {'pin','integer','result'} else None
    if pin:
        ring('Turned edge', PIN*SCALE/2-.038,PIN*SCALE/2-.027,PIN*SCALE/2,-1.50,
             .118,.120,mats['polished'])
    if shot in {'pin','integer','result','zero','bore'}:
        indexed = {'pin':7,'integer':0,'result':7,'zero':0,'bore':12}[shot]
        mmark = {'pin':26,'integer':12,'result':26,'zero':0,'bore':48}[shot]
        spotlight('Selected main line',mmark*SCALE,-.369,-.145,mats['cyan'],width=.016)
        spotlight('Selected vernier line',indexed*PITCH*SCALE,-.625,-.413,mats['amber'],sled,width=.016)
    if shot in {'pin','integer','result'}:
        spotlight('Vernier zero indicator',0,-.63,-.410,mats['amber'],sled,width=.014)
        for index, x, y in ((12,.60,-.186),(13,.65,-.096)):
            text('Working millimeter '+str(index),str(index),x,y,.084,.071,mats['engraving'])
    if shot == 'result':
        spotlight('Main integer index',12*SCALE,-.37,-.145,mats['cyan'],width=.016)
        text('Fraction marker','7',7*PITCH*SCALE,-.684,.084,.061,mats['amber'],sled)
    if shot == 'zero':
        chip = rectangle('Chip',0,CHIP*SCALE,-1.75,-1.48,-.10,.124,mats['brass'],bevel=.003)
        plaque = rectangle('Chip indicator',-.025,.037,-1.80,-1.38,.122,.128,mats['amber'])
    if shot == 'bore':
        hole_x = BORE*SCALE/2
        bpy.data.objects['Fixed inside jaw'].location.z = .099
        bpy.data.objects['Moving inside jaw'].location.z = .249
        ring('Bronze bushing', BORE*SCALE/2, BORE*SCALE/2+.40,hole_x,1.22,
             -.19,.035,mats['ring'])
        ring('Turned grooves', BORE*SCALE/2+.28,BORE*SCALE/2+.293,hole_x,1.22,
             .036,.039,mats['polished'])
        disk('Fixed inside measuring tip',.043,.099,.043,1.22,.034,mats['polished'],bevel=.006)
        disk('Moving inside measuring tip',.043,.099,-.043,1.22,.034,mats['polished'],sled,.006)
        seat_left = rectangle('Left bore contact',-.021,-.001,1.06,1.20,.092,.098,mats['cyan'])
        seat_right = rectangle('Right bore contact',.001,.021,1.06,1.20,.092,.098,mats['amber'],sled)
        bore_reading = text('Bore reading','24.60 mm',2.35,1.41,.079,.22,mats['white'],align='LEFT')

    def pose(t):
        if shot == 'pin':
            closure = smooth(t,.15,1.27)
            travel = mix(21,PIN,closure)
            push = smooth(t,1.20,min(3.65,duration-.40))
            camera(cam,mix(3.53,1.28,push),mix(-.33,-.83,push),mix(9.62,3.52,push),
                   (mix(1.40,0,push), mix(-2.30,0,push)))
        elif shot == 'integer':
            travel = PIN
            focus = smooth(t,starts[1]-.35,starts[1]+1.20)
            camera(cam,mix(1.14,.73,focus),mix(-.71,-.42,focus),mix(3.62,2.91,focus))
        elif shot == 'result':
            travel = PIN
            blend = smooth(t,starts[1]+.15,starts[1]+1.75)
            camera(cam,mix(1.05,1.21,blend),mix(-.515,-.58,blend),mix(2.35,3.80,blend))
        elif shot == 'zero':
            close = smooth(t,.35,2.2)
            pull = smooth(t,starts[1]+2.45,starts[1]+3.60)
            release = smooth(t,starts[1]+1.30,starts[1]+2.25)
            restore = smooth(t,starts[1]+3.63,starts[1]+4.52)
            travel = mix(9,CHIP,close)+6*release*(1-restore)-CHIP*restore
            chip.location.y = plaque.location.y = -.68*pull
            for item in (chip,plaque):
                item.hide_render = pull >= 1
            camera(cam,.49,-.69,3.92)
        else:
            travel = mix(2.3,BORE,smooth(t,.50,min(starts[1]+.25,duration-2.)))
            camera(cam,1.64,.763,5.54,(.14,.56))
            contact = travel >= BORE-1e-5
            seat_left.hide_render = seat_right.hide_render = not contact
            bore_reading.hide_render = t < starts[1]+.55 or not contact
        sled.location.x = travel*SCALE

    return pose


def diagram(shot, duration, starts, cam, mats):
    unit = .20
    slide = empty('Diagram slider')
    rectangle('Diagram backdrop',-10,15,-6,6,-.5,-.48,mats['dark'])
    rectangle('Main scale plate',-.28,3.44,.26,.66,0,.07,mats['muted'],bevel=.023)
    rectangle('Vernier scale plate',-.28,3.44,-.65,-.26,0,.07,mats['muted'],slide,bevel=.023)
    main = ticks('Diagram main tick',17,unit,.29,.27,.08,mats['cyan'],digits=False,width=.012)
    ticks('Diagram vernier tick',9,PITCH*unit,-.29,-.275,.08,mats['amber'],
          slide,digits=False,width=.013)
    for i in range(0,17,2):
        text(f'Main scale number {i}',str(i),i*unit,.76,.085,.115,mats['cyan'])
    for i in range(9):
        text(f'Vernier scale index {i}',str(i),i*PITCH*unit,-.84,.085,.115,mats['amber'],slide)
    text('Main scale letter','mm',-.52,.76,.085,.118,mats['cyan'])
    chosen = 1 if shot == 'pitch' else 7
    comparison = 2*chosen
    focus = comparison*unit
    guide = rectangle('Vertical datum',focus-.009,focus+.009,-.27,.28,.10,.103,mats['cyan'])
    for x in (0,focus):
        rectangle('Datum dash',x-.006,x+.006,.93,1.00,.10,.103,mats['muted'])
    # The upper inset shows the same pair of ticks with horizontal displacement enlarged.
    zoom = 13 if shot == 'pitch' else 4
    zoom_center = 1.78
    rectangle('Magnifier plate',.75,2.49,1.00,1.52,0,.07,mats['muted'],bevel=.023)
    inset = rectangle('Magnified moving line',-.015,.015,1.10,1.240,.12,.125,mats['amber'])
    rectangle('Magnified main line',zoom_center-.015,zoom_center+.015,
              1.265,1.422,.12,.125,mats['cyan'])
    text('Inset magnification',f'×{zoom}',2.12,1.12,.124,.145,mats['white'])
    left_track = interval('Inset displacement track',.88,2.07,1.25,.119,mats['white'])
    gap_caption = text('Gap value','',.76,-.12,.085,.151,mats['white'],align='LEFT')
    pitch_caption = text('Spacing value','',1.92,-.12,.085,.151,mats['white'],align='LEFT')
    pitch_caption.data.body = '2.00 / 1.95 mm' if shot == 'pitch' else ''
    for i, mark in enumerate(main):
        if i%2 == 1:
            mark.data.materials[0] = mats['muted']
    guide.hide_render = True

    def pose(t):
        if shot == 'pitch':
            travel = 0
            gap_caption.data.body = '0.05 mm' if t >= starts[1] + .55 else ''
        else:
            travel = .35*smooth(t,starts[1]+.28, min(starts[1]+2.1,duration-.82))
            gap_caption.data.body = f'{.35-travel:.2f} mm'
            pitch_caption.data.body = f'+{travel:.2f} mm'
        slide.location.x = travel*unit
        delta = (chosen*PITCH+travel-comparison)*unit
        inset.location.x = zoom_center+zoom*delta
        opened = t > .90
        guide.hide_render = not opened
        inset.hide_render = left_track.hide_render = not opened
        camera(cam,1.47,.13,5.15)

    return pose


def build(index, clock):
    scene, cam = stage()
    materials = finishes()
    kind = clock['id']
    create = diagram if kind in {'pitch','align'} else physical
    return scene, create(kind, clock['duration'], clock['speech'], cam, materials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    clock = json.loads((HERE/'visual-clock.json').read_text())[str(args.shot)]
    scene, pose = build(args.shot, clock)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(
            scene, pose, count, lambda _: {}, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True,parents=True)
    last_path = None
    last_state = None
    for frame in range(0,count,5 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        pose(frame/FPS)
        state = tuple((obj.name, tuple(obj.location), tuple(obj.rotation_euler),
                       obj.hide_render, obj.data.body if obj.type == 'FONT' else '')
                      for obj in scene.objects) + (scene.camera.data.ortho_scale,)
        if not path.is_file():
            if last_state == state and last_path.is_file():
                shutil.copyfile(last_path,path)
            else:
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        last_path, last_state = path, state


if __name__ == '__main__':
    main()
