"""Original 3D reconstruction of a domestic horizontal-bobbin lockstitch."""
import argparse
import json
from math import cos, floor, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'blender')]
from cinematic import area, episode_quality, finish, studio_world
from product_visuals import observe
from motion import CASE_Y, EYE_ABOVE_TIP, HOOK_RADIUS, NEEDLE_Y, PITCH, cycle, phase_for, ramp
from story import SHOTS

geo = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet' / 'scene.py'))
block, cylinder, group, ring, surface = (geo[key] for key in ('block', 'cylinder', 'group', 'ring', 'surface'))


def filament(name, material, parent=None, radius=.035):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    curve.use_fill_caps = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    curve.materials.append(material)
    return obj


def path(obj, points):
    points = [Vector(point) for point in points]
    if len(points) > 2:
        samples = []
        for i, (b, c) in enumerate(zip(points, points[1:])):
            a, d = points[max(0, i-1)], points[min(i+2, len(points)-1)]
            for j in range(4):
                t = j / 4
                samples.append(.5 * (2*b + (-a+c)*t + (2*a-5*b+4*c-d)*t*t + (-a+3*b-3*c+d)*t*t*t))
        points = [*samples, points[-1]]
    curve = obj.data
    spline = curve.splines[0] if curve.splines and len(curve.splines[0].points) == len(points) else None
    if spline is None:
        curve.splines.clear()
        spline = curve.splines.new('POLY')
        spline.points.add(len(points)-1)
    spline.points.foreach_set('co', [v for point in points for v in (*point, 1)])
    curve.update_tag()


def wire(name, points, material, parent=None, radius=.035):
    obj = filament(name, material, parent, radius)
    path(obj, points)
    return obj


def outline(name, contour, front, back, material, parent, radius):
    n = len(contour)
    verts = [(x, y, z) for y in (front, back) for x, z in contour]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    faces.extend((j, j+n, (j+1) % n+n, (j+1) % n) for j in range(n))
    obj = surface(name, verts, faces, material, parent)
    mod = obj.modifiers.new('Rounded moulded edge', 'BEVEL')
    mod.width, mod.segments = radius, 4
    obj.modifiers.new('Shell normals', 'WEIGHTED_NORMAL')
    return obj


def setup():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.fps = 30
    scene.render.image_settings.file_format = 'JPEG'
    studio_world(scene, (.20, .24, .30), .52)
    area(scene, 'Warm workbench softbox', (-4,-6,10), (0,0,1), 1850, (9,7), (1,.87,.72))
    area(scene, 'Cool edge box', (5,5,7), (0,0,0), 2250, (7,5), (.65,.80,1))
    area(scene, 'Under-plate fill', (-3,-4,-2), (0,0,-.2), 325, (3.3,2.6), (.76,.86,1))
    area(scene, 'Thread highlight', (0,-3,3.5), (0,0,-.5), 285, (4,2))
    mats = {}
    for name, family, color, roughness in (
        ('porcelain','coated_metal',(.82,.87,.87),.37), ('bluepanel','coated_metal',(.053,.19,.28),.45),
        ('steel','steel',(.50,.57,.64),.29), ('chrome','steel',(.68,.73,.81),.21),
        ('black','coated_metal',(.05,.071,.089),.46), ('brass','steel',(.44,.28,.12),.31),
        ('red','coated_metal',(.83,.057,.045),.49), ('blue','coated_metal',(.035,.35,.86),.47),
        ('cloth','coated_metal',(.57,.76,.70),.86), ('lining','coated_metal',(.74,.54,.29),.88),
        ('wood','coated_metal',(.145,.075,.037),.64), ('bench','coated_metal',(.044,.086,.10),.73)):
        options = dict(grain_mm=(.46,.49,.38), bump_mm=.052, mm_per_unit=5.4) if name in ('cloth','lining') else {}
        mats[name] = finish(name, family, color=color, roughness=roughness, **options)
    camera = bpy.data.objects.new('Observation camera', bpy.data.cameras.new('Observation camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.clip_start = .025
    block('Studio floor', (0,0,-3.9), (200,200,.3), mats['bench'], edge=0)
    return scene, camera, mats


def exterior(m):
    shell = group('Domestic sewing machine shell')
    outline('Rounded free-arm case', [(-1.42,2.58),(-1.42,6.12),(-.98,6.64),(5.18,6.64),
            (5.78,6.34),(5.99,5.96),(5.99,-.73),(5.67,-1.09),(3.42,-1.09),
            (3.42,3.44),(3.04,3.65),(1.44,3.65),(1.29,2.81),(.92,2.50)],
            -1.14, 1.62, m['porcelain'], shell, .25)
    block('Extension table and free arm', (2.02,.21,-.94), (7.33,4.03,1.72), m['porcelain'], shell, edge=.24)
    block('Free arm moulding joint', (2.03,-1.786,-.80), (7.0,.024,.045), m['bluepanel'], shell, edge=.012)
    block('LCD and stitch-selection fascia', (4.67,-1.19,4.57), (1.43,.12,3.02), m['bluepanel'], shell, edge=.14)
    block('LCD window', (4.66,-1.263,5.45), (1.02,.043,.52), m['black'], shell, edge=.065)
    for row in range(3):
        for col in range(3):
            block('Stitch selection key', (4.29+.36*col,-1.277,4.95-.37*row), (.24,.07,.22),
                  m['porcelain'], shell, edge=.055)
    for x in (-.56,-.16,.24):
        block('Needle-position and start control', (x,-1.146,3.1), (.21,.105,.19),
              m['bluepanel'], shell, edge=.043)
    wheel = group('Handwheel', (6.03,.42,5.48), shell)
    wheel.rotation_euler.y = pi/2
    cylinder('Handwheel moulding', .72,.63,0,m['bluepanel'],wheel,edge=.087)
    cylinder('Handwheel face', .64,.11,.34,m['porcelain'],wheel,edge=.05)
    cylinder('Spool pin', .08, .77, 6.92, m['chrome'], shell, edge=.02).location.xy = (3.8,.78)
    spool = group('Red upper-thread supply', (3.8,.78,6.79), shell)
    cylinder('Spool of red thread', .34,.52,.32,m['red'],spool)
    for z in (.048,.59):
        cylinder('Spool flange', .43,.07,z,m['porcelain'],spool)
    block('Wood sewing surface', (1.7,.2,-1.98), (18,10,.33), m['wood'], shell, edge=.13)
    return shell


def needle_and_foot(m):
    needle = group('Needle datum', (0, NEEDLE_Y, 0))
    ring('Tapered needle shank', ((.009,.018),(.078,.20),(.098,.38),(.098,1.38),
             (.145,1.58),(.145,2.66),(.0,2.66),(.0,1.58),(.045,.34),(.044,.19)),
         m['chrome'], needle, sides=32)
    # A small fitted eye and channel are shown at macro scale.
    eye = group('Needle eye', (0.078,-.014,EYE_ABOVE_TIP+.085), needle)
    eye.rotation_euler.y = pi/2
    ring('Eye rim', ((.05,-.045),(.075,-.045),(.075,.045),(.05,.045)),
         m['chrome'], eye, sides=36)
    eye.scale.x = 1.37
    block('Needle bar guide', (0,NEEDLE_Y,2.65), (.35,.38,.60), m['steel'], edge=.05)
    foot = group('Presser foot', (0, NEEDLE_Y, .19))
    block('Presser foot left toe', (-.23,-.16,.061), (.25,.76,.106), m['chrome'], foot, edge=.036)
    block('Presser foot right toe', (.25,-.13,.061), (.25,.72,.106), m['chrome'], foot, edge=.032)
    block('Foot bridge', (0,.35,.075), (.72,.26,.14), m['chrome'], foot, edge=.052)
    block('Foot upright', (.33,.34,.53), (.24,.28,.88), m['steel'], foot, edge=.053)
    cylinder('Presser bar', .125, 1.15, 1.40, m['steel'],foot).location.xy = (.33,.36)
    return needle, eye, foot


def throat(m, full):
    plate = group('Needle plate datum')
    for x in (-.82,.82):
        block('Needle plate side with open feed slot', (x,.03,-.058), (.80,2.42,.145),
              m['steel'], plate, edge=.06)
    for y in (-.92, 1.02):
        block('Needle plate bridge', (0,y,-.058), (.86,.48,.145), m['steel'], plate, edge=.049)
    for line in range(4):
        block('Seam allowance groove', (.65+.115*line,-.02,.016), (.012,.86,.011),
              m['black'], plate, edge=.003)
    for x in (-.98,.98):
        fastener = cylinder('Needle plate screw', .09,.033,.019,m['chrome'],plate,edge=.005)
        fastener.location.xy = (x,.67)
    if full:
        block('Bobbin access lid', (.04,-1.42,-.055), (1.79,.64,.12), m['bluepanel'],plate,edge=.055)
    return plate


def bobbin(m):
    fixed = group('Horizontal bobbin holder', (0, CASE_Y, -.76))
    ring('Dark stationary bobbin case', ((.61,-.21),(.78,-.21),(.79,.16),(.73,.22),(.64,.19)),
         m['black'], fixed, sides=72)
    cylinder('Holder floor', .75, .071, -.19, m['black'], fixed)
    spool = group('Blue bobbin spool', (0,0,.035), fixed)
    cylinder('Thread core', .49,.235,0,m['blue'],spool,edge=.027)
    for i in range(7):
        ring('Wound bobbin thread', ((.459,-.126+i*.037),(.51,-.126+i*.037),(.527,-.112+i*.037),
                                    (.48,-.099+i*.037)), m['blue'], spool, sides=40)
    for z in (-.155,.148):
        ring('Bobbin flange', ((.13,z-.024),(.58,z-.024),(.62,z),(.58,z+.031),(.13,z+.031)),
             m['steel'],spool,sides=64)
    spring = block('Bobbin tension spring', (-.66,-.18,.18), (.24,.18,.062), m['brass'], fixed)
    spring.rotation_euler.z = .28
    hook = group('Rotary hook race', (0, CASE_Y, -.62))
    ring('Hook heel and partial race', ((.85,-.18),(.94,-.18),(.97,-.12),(.95,.05),(.89,.075),(.86,.018)),
         m['steel'], hook, start=-2.18, end=-.18, sides=54)
    tip = surface('Tapering hook beak', [(x,y,z) for z in (-.052,.045) for x,y in
                  ((.85,-.40),(.99,-.36),(HOOK_RADIUS,0.),(.848,-.18))],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
                  m['chrome'],hook)
    marker = group('Hook point', (HOOK_RADIUS,0,0),hook)
    return fixed, spool, hook, marker


def feed_dogs(m):
    dogs = group('Feed dog carrier')
    for x in (-.31,.31):
        block('Feed dog rail', (x,.03,-.08), (.17,1.10,.15),m['black'],dogs,edge=.023)
        for y in (-.46,-.28,-.10,.08,.26,.44):
            tooth = outline('Serrated feed tooth', [(-.088,-.045),(.088,-.045),
                               (.088,.055),(-.088,.070)], y-.042,y+.035,m['steel'],dogs,.009)
            tooth.location.x = x
    return dogs


def stitch(m, cloth, y, number):
    path_y = [y-.49*PITCH, y-.25*PITCH, y, y+.25*PITCH, y+.49*PITCH]
    upper = [(0,p,z) for p,z in zip(path_y,(.125,.190,.193,.190,.125))]
    lower = [(0,p,z) for p,z in zip(path_y,(.027,-.009,-.010,-.009,.027))]
    return (wire(f'Red face stitch {number}',upper,m['red'],cloth,.029),
            wire(f'Blue underside stitch {number}',lower,m['blue'],cloth,.029))


def fabric(m, length=11.4, width=3.76, *, reveal=False, cutaway=False):
    swatch = group('Two-layer workpiece')
    lower = block('Lower cloth', (-.42,.42 if not reveal else .62,.041), (width,length,.084),
                  m['lining'], swatch, edge=.032)
    upper = group('Upper cloth fold', (0,0,.085), swatch)
    center = .42 if not reveal else .62
    if cutaway:
        block('Visible edge of upper cloth', (-.65,center,.041), (1.23,length,.084),
              m['cloth'],upper,edge=.037)
    else:
        block('Top cloth to right of seam', (.60,center,.041), (1.2,length,.084),m['cloth'],upper,edge=.035)
        flap = group('Loose allowance', (0,0,0), upper)
        block('Top cloth seam allowance', (-1.077,center,.041),(2.15,length,.084),
              m['cloth'],flap,edge=.047)
    first = -4 if reveal else -17
    last = 6 if reveal else 0
    stitches = [stitch(m,swatch,NEEDLE_Y+n*PITCH,n) for n in range(first,last+1)]
    return swatch, upper, stitches, None if cutaway else flap


def working_thread(m):
    return (filament('Upper thread at the needle',m['red'],radius=.034),
            filament('Upper thread flexible loop',m['red'],radius=.037),
            filament('Blue thread from the bobbin',m['blue'],radius=.039),
            filament('Red thread to the take-up lever',m['red'],radius=.032))


def sectional_result(m, parent, x, exposed):
    item = group('Tension comparison sample',(x,0,0),parent)
    for dz, material in ((.095,m['cloth']),(-.095,m['lining'])):
        block('Sectioned fabric band',(0,.49,dz),(3.36,.97,.173),material,item,edge=.043)
    z = .199 if exposed else .004
    for offset in (-1.15,0,1.15):
        wire('Upper thread section', [(offset-.55,-.016,.208),(offset-.22,-.034,.22),
               (offset-.08,-.06,z+.06),(offset+.02,-.105,z),(offset+.16,-.06,z+.085),
               (offset+.27,-.034,.22),(offset+.55,-.016,.208)],m['red'],item,.047)
        wire('Lower thread section', [(offset-.55,-.02,-.215),(offset-.20,-.043,-.211),
               (offset-.085,-.07,z-.035),(offset+.016,-.061,z+.019),
               (offset+.15,-.055,z-.074),(offset+.25,-.039,-.214),
               (offset+.55,-.02,-.214)],m['blue'],item,.045)
    return item

def build(index):
    name, length, *_ = SHOTS[index]
    full = name in ('sew', 'two-sides', 'repeat', 'seam')
    sample_only = name in ('two-sides', 'seam')
    scene, camera, m = setup()
    if name == 'sew':
        exterior(m)
    needle, eye, foot = needle_and_foot(m)
    plate = throat(m, full)
    fixed, spool, hook, marker = bobbin(m)
    dogs = feed_dogs(m)
    swatch, upper, stitches, flap = fabric(m, length=5.5 if sample_only else 11.4,
                                          reveal=sample_only, cutaway=not full)
    upper_line, loop, bottom_line, head_line = working_thread(m)

    lever = group('Take-up lever pivot', (0,.05,1.90))
    lever_eye = group('Take-up eye', (-.79,-.11,.13), lever)
    block('Steel take-up lever', (-.41,0,.073), (.86,.22,.145),m['steel'],lever,edge=.060)
    guide = group('Take-up eye rim', (0,0,0),lever_eye)
    guide.rotation_euler.x = pi/2
    ring('Polished take-up guide', ((.061,-.065),(.12,-.065),(.135,0),(.10,.07),(.061,.07)),
         m['chrome'],guide,sides=28)
    housing = cylinder('Lever pivot bearing', .212,.24,0,m['brass'],lever)
    housing.rotation_euler.x = pi/2

    def hide(part):
        for obj in (part, *part.children_recursive):
            obj.hide_render = True

    if name != 'take-up':
        hide(lever)
        hide(head_line)
    if full or name == 'tension':
        hide(fixed)
        hide(hook)
    if sample_only or name == 'tension':
        for obj in (dogs, needle, foot, plate):
            hide(obj)
    if name == 'tension':
        sectional_result(m,None,-2.18,True)
        sectional_result(m,None,2.18,False)
        hide(swatch)
    if name in ('around', 'cross'):
        for obj in (foot, plate, swatch, dogs, scene.objects['Needle bar guide']):
            hide(obj)
    if name == 'around':
        hide(needle)
    if name == 'under':
        hide(dogs)
    if name == 'seam':
        for n in range(-4,5):
            y = NEEDLE_Y + n*PITCH
            wire('Exposed red crossing', [(0,y-.12,.194),(-.056,y-.052,.132),
                 (-.076,y,.098),(.012,y+.061,.095),(0,y+.12,.194)],m['red'],swatch,.032)
            wire('Exposed blue crossing', [(.026,y-.085,.028),(-.032,y-.034,.119),
                 (-.088,y+.005,.123),(-.049,y+.059,.087),(0,y+.090,.027)],
                 m['blue'],swatch,.033)

    def pose(seconds):
        clock = phase_for(name, seconds, length)
        phase, tip_z, angle, slack, advance, travel, lift = cycle(clock)
        needle.location.z = tip_z
        hook.rotation_euler.z = angle
        spool.rotation_euler.z = .43 * clock
        dogs.location.y = travel
        dogs.location.z = -.107 + .16*lift
        swatch.location.y = advance
        lever.rotation_euler.y = -.42 + .95*ramp(phase,.79,.87)
        if sample_only:
            swatch.location = (-.63,-1.89,.115) if name == 'two-sides' else (-1.68,-1.74,.32)
            angle = .14 + 2.65*ramp(seconds,.78,3.18) if name == 'two-sides' else -.32
            swatch.rotation_euler.y = angle
            swatch.rotation_euler.z = .26 if name == 'two-sides' else -.04
            if name == 'seam':
                flap.rotation_euler.y = 1.08*ramp(seconds,.62,3.62)
                swatch.location.x -= .52*ramp(seconds,0,2.3)
        if name == 'under':
            opening = ramp(seconds,.75,3.05)
            swatch.location.x = -3.15*opening
            plate.location.y = -1.94*opening
            foot.location.x = -.82*opening

        completed = floor(clock) + int(phase >= .86)
        for position, (red, blue) in enumerate(stitches):
            if name == 'tension' or name in ('around','cross'):
                continue
            show = sample_only or position >= 17 - min(completed, 12)
            red.hide_render = blue.hide_render = not show

        eye_point = (.143, NEEDLE_Y-.014, tip_z+EYE_ABOVE_TIP+.085)
        prior = (0, NEEDLE_Y+advance - completed*PITCH, .183)
        point = Vector((HOOK_RADIUS*cos(hook.rotation_euler.z), CASE_Y+HOOK_RADIUS*sin(hook.rotation_euler.z), -.62))
        thread_at_needle = (0, NEEDLE_Y-.03, .205)
        path(upper_line, [(.14,NEEDLE_Y,2.22),(.14,NEEDLE_Y,tip_z+.94),
                          (.148,NEEDLE_Y,tip_z+.46),eye_point,thread_at_needle,prior])
        if phase < .41:
            width = .025 + .33*slack
            low = eye_point[2] - .105*slack
            high = eye_point[2] + .16*slack
            loop_points = [eye_point,(.17*slack,NEEDLE_Y+.09*slack,low-.07*slack),
                           (0,NEEDLE_Y+.45*width,-.62 if phase > .390 else low),
                           (-.22*slack,NEEDLE_Y+width,high+.03*slack),(.082,NEEDLE_Y+.17*slack,high),eye_point]
        else:
            release = .735
            q = ramp(phase,.41,.64)
            tail = .17 + .60*q
            release_angle = -pi/2 + 2*tau*(release-.408)
            lead = point if phase < release else Vector((HOOK_RADIUS*cos(release_angle),
                                                         CASE_Y+HOOK_RADIUS*sin(release_angle), -.62))
            carried = [eye_point,(.20,NEEDLE_Y+.077,-.50),
                           (.32*q,NEEDLE_Y+.31*q,-.49+.17*q),
                           (tail*lead.x, NEEDLE_Y+(lead.y-NEEDLE_Y)*(.56+.22*q),-.60+.30*q),
                           lead,
                           (tail*lead.x-.19*q, NEEDLE_Y+(lead.y-NEEDLE_Y)*(.58+.20*q),-.64-.51*q),
                           (-.44*q,NEEDLE_Y+.57*q,-.60-.52*q),
                           (-.05,NEEDLE_Y+.086,-.62),eye_point]
            closed = [eye_point, (.11,NEEDLE_Y,.20), (.06,NEEDLE_Y,.13), (.015,NEEDLE_Y,.087),
                      (-.025,NEEDLE_Y+.035,.075), (0,NEEDLE_Y+.045,.046),
                      (0,NEEDLE_Y+.018,.082), (.07,NEEDLE_Y,.19), eye_point]
            blend = ramp(phase,release,.867)
            loop_points = [Vector(a).lerp(Vector(b),blend) for a,b in zip(carried,closed)]
        path(loop,loop_points)
        path(bottom_line,[(0.42,CASE_Y+.18,-.62),(-.58,CASE_Y+.20,-.52),
                          (-.67,CASE_Y-.19,-.49),(-.47,CASE_Y-.35,-.47),
                          (-.12,NEEDLE_Y+.22,-.21),(0,NEEDLE_Y+.035,-.028),
                          (0,prior[1]+.11,-.019)])
        head_z = 2.03 + .79*sin(lever.rotation_euler.y)
        path(head_line,[(1.1,.12,2.98),(.40,.044,2.41),(-.76,-.06,head_z),
                        (-.28,-.14,1.67),eye_point])
        upper_line.hide_render = loop.hide_render = bottom_line.hide_render = sample_only or name == 'tension'
        loop.hide_render |= full or phase < .30 or phase > .875
        bottom_line.hide_render |= full or name == 'feed'
        upper_line.hide_render |= name == 'take-up'
        foot.location.z = .19 + (.27*ramp(seconds,4.30,4.95) if name=='repeat' else 0)
        aim(camera,name,seconds,length)

    def measure(depsgraph):
        def position(obj):
            return obj.evaluated_get(depsgraph).matrix_world.translation

        anchor, eye_position, beak = position(needle), position(eye), position(marker)
        holder, dog = position(fixed), position(dogs)
        return {
            'needle': anchor.z, 'eye': eye_position.z, 'hook_gap': (beak-eye_position).length,
            'beak_x': beak.x, 'beak_y': beak.y, 'case_y': holder.y,
            'dog_z': dog.z, 'dog_y': dog.y, 'cloth_y': position(swatch).y,
            'foot': position(foot).z, 'fold': flap.rotation_euler.y if flap else 0.,
            'view': position(camera).z, 'lever_z': position(lever_eye).z,
        }

    return scene, pose, measure


def aim(camera, name, seconds, length):
    t = ramp(seconds,0,length)
    views = {
        'sew': ((1.85,0,3.09),(3.6,-10,3.9),19.3,43),
        'two-sides': ((-.88,-1.51,.33),(1.7,-6.8,5.6),7.6,55),
        'under': ((.03,.36,-.27),(3.0,-4.2,2.85),5.85,49),
        'loop': ((.04,-.20,-.36),(4.7,-3.2,.10),3.64,56),
        'catch': ((-.05,-.10,-.53),(4.2,-4.3,1.28),3.83,57),
        'around': ((.02,.60,-.48),(-1.25,-2.25,4.9),4.15,52),
        'cross': ((-.14,.10,-.22),(4.8,-5.3,1.48),4.30,54),
        'take-up': ((-.12,-.18,1.28),(4.34,-7.4,1.50),6.9,47),
        'tension': ((0,.08,.02),(0,-6.3,2.4),10.75,46),
        'feed': ((.04,-.31,.05),(4.62,-7.4,1.9),4.78,54),
        'repeat': ((.24,-.15,.31),(1.88,-5.64,3.55),7.7,54),
        'seam': ((-1.98,-3.25,.83),(1.45,-7.05,2.27),6.05,54),
    }
    anchor, direction, distance, lens = views[name]
    if name == 'under':
        distance -= 1.46*t
        direction = (3.0, -4.2, 2.85 + 1.9*t)
    elif name == 'around':
        direction = (-1.25+2.25*t, -2.25+.68*t, 4.9)
    elif name == 'seam':
        anchor = (-1.98-.34*t,-3.25,.73)
        distance -= .66*t
    elif name == 'sew':
        distance -= .78*t
    else:
        distance -= .22*t
    observe(camera,anchor,direction,distance,lens,screen=(.50,.54))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--step', type=int, default=1)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot)
    pose(0)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda graph: measure(graph)):
        return
    episode_quality(scene, 'draft' if args.preview else 'standard')
    scene.render.resolution_percentage = 37 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True,parents=True)
    for frame in range(0,count,5 if args.preview else args.step):
        file = folder / f'{frame:05d}.jpg'
        if file.is_file():
            continue
        scene.frame_set(frame)
        pose(frame/30)
        scene.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
