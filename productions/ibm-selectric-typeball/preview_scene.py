"""Selectric II: original Blender reconstruction for the A-key workprint."""

import argparse
from functools import cache
from math import cos, pi, sin, radians, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from cinematic import area, render_settings, studio_world, surface


def mesh(name, vertices, faces, material, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(material)
    return obj


def box(name, center, size, material, bevel=.06, parent=None):
    x, y, z = (n / 2 for n in size)
    obj = mesh(name, [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                      (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],
               [(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],
               material, parent)
    obj.location = center
    if bevel:
        modifier = obj.modifiers.new("Machined edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def empty(name, center, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    obj.parent = parent
    return obj


def shaft(name, center, radius, length, material, parent=None, axis="X"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=length)
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.location = center
    obj.rotation_euler = (0, pi/2, 0) if axis == "X" else (0, 0, 0)
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    modifier = obj.modifiers.new("Turned rim", "BEVEL")
    modifier.width = min(.035, radius * .14, length * .12)
    modifier.segments = 3
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


@cache
def font(style):
    path = Path("/System/Library/Fonts/Supplemental") / f"Courier New{style}.ttf"
    return bpy.data.fonts.load(str(path), check_existing=True)


def label(name, text, size, material, *, center=(0,0,0), parent=None, style="",
          x_axis=(1,0,0), y_axis=(0,1,0), relief=0, mirror=False):
    shape = bpy.data.curves.new(name, "FONT")
    shape.body, shape.size, shape.font = text, size, font(style)
    shape.align_x = "CENTER"
    shape.align_y = "CENTER"
    shape.extrude = relief
    shape.bevel_depth = relief * .15
    shape.resolution_u = 5
    obj = bpy.data.objects.new(name, shape)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = center
    right, up = Vector(x_axis), Vector(y_axis)
    obj.rotation_euler = Matrix((right, up, right.cross(up))).transposed().to_euler()
    if mirror:
        obj.scale.x = -1
    shape.materials.append(material)
    return obj


def lathe(name, profile, material, parent, hollow=False):
    segments = 88
    vertices = [(r*cos(tau*i/segments),r*sin(tau*i/segments),z)
                for r,z in profile for i in range(segments)]
    faces = [(j*segments+i,j*segments+(i+1)%segments,
              (j+1)*segments+(i+1)%segments,(j+1)*segments+i)
             for j in range(len(profile)-1) for i in range(segments)]
    if not hollow:
        faces += [tuple(range(segments-1,-1,-1)),
                  tuple(range(len(vertices)-segments,len(vertices)))]
    obj = mesh(name, vertices, faces, material, parent)
    for poly in obj.data.polygons[:len(faces) if hollow else -2]:
        poly.use_smooth = True
    return obj


def cabinet(materials):
    shell, shadow, keys, ink, metal = (materials[k] for k in
                                       ("shell","shadow","key","ink","steel"))
    cover = empty("Top shell, cutaway only", (0,0,0))
    box("Lower case pan", (0,-3.3,-3.48), (28.2,17.9,1.23), shadow,.25)
    box("Front apron", (0,-11.8,-2.85), (28,1.1,1.32), shell,.21,cover)
    box("Keyboard deck", (0,-8.25,-2.86), (27.8,6.66,.75), shell,.25)
    for side in (-1,1):
        box("Side cheek", (side*13.4,-3.2,-1.81), (1.3,17.75,3.05),shell,.26,cover)
    box("Upper cover / stepped front", (0,-4.52,-.86), (26.4,2.55,2.18),
        shell,.22,cover)
    box("Rear shoulder of cover", (0,4.72,-.29), (26.4,1.66,1.52),shell,.23,cover)
    box("Front margin scale", (0,-5.83,-.76), (22.8,.1,.36),shadow,.027,cover)
    for tick in range(-76,77):
        size = .195 if tick % 10 == 0 else .095
        box("Margin scale tick",(tick*.146,-5.89,-.74),(.015,.012,size),
            keys,.001,cover)
    label("Front badge","IBM   Selectric II",.33,keys,center=(10,-5.83,-.26),
          parent=cover,y_axis=(0,0,1),style=" Bold")
    for side in (-1,1):
        shaft("Platen knob", (side*14.0,3.06,.28),.88,.7, shadow)
        shaft("Knob inset", (side*14.38,3.06,.28),.66,.08,metal)
    a_key = None
    for row, lettering in enumerate(("1234567890-=", "QWERTYUIOP[]",
                                      "ASDFGHJKL;'", "ZXCVBNM,./")):
        y = -6.3-row*1.19
        z = -1.94-row*.145
        for column, char in enumerate(lettering):
            x = (column - 5.6 + row*.32)*1.43
            key = box(f"{char} key", (x,y,z), (1.31,1.08,.53),keys,.15)
            label("Key legend",char,.40,ink,parent=key,center=(0,.06,.268),style=" Bold")
            if char == "A":
                a_key = key
    for name,x,y,z,w in (("TAB",-10,-7.49,-2.08,1.9),("SHIFT",-9.5,-9.87,-2.38,2.65),
                         ("SHIFT",9,-9.87,-2.38,2.65),("RETURN",10,-8.68,-2.23,2.65)):
        key = box(name,(x,y,z),(w,1.08,.53),keys,.15)
        label("Key legend",name,.25,ink,center=(0,.06,.268),parent=key)
    box("Spacebar", (0,-10.99,-2.46), (10.6,1.05,.45),keys,.15)
    return cover, a_key


# Drawn as cubic contours from visual comparison of the two IBM type specimens.
# Each row gives anchor, incoming handle and outgoing handle in 1/100 x-height.
ROMAN_A = [
    [(13,78,5,70,21,92),(53,100,34,100,75,100),(88,72,88,89,88,54),
     (88,12,88,27,88,12),(101,12,101,12,101,12),(101,0,101,0,101,0),
     (73,0,73,0,73,0),(73,11,73,11,73,11),(37,-3,50,-3,13,-3),
     (6,23,6,8,6,44),(47,54,22,51,57,56),(73,51,66,53,73,60),
     (63,85,78,81,49,94),(23,75,35,87,20,71)],
    [(73,38,64,41,73,31),(62,18,74,22,47,7),(25,11,37,6,16,15),
     (25,33,17,24,38,44)]
]

ITALIC_A = [
    [(91,96,91,96,91,96),(123,96,123,96,123,96),(120,84,120,84,120,84),
     (107,84,107,84,102,66),(85,14,88,23,86,9),(100,12,94,7,100,12),
     (97,1,97,1,88,-2),(74,-1,82,-2,68,1),(70,13,67,6,57,2),
     (36,-3,48,-3,12,-4),(9,33,6,12,11,56),(43,93,26,81,62,105),
     (87,86,77,96,87,86)],
    [(82,72,77,79,79,61),(66,29,75,46,59,22),(38,12,49,14,24,11),
     (26,36,21,23,29,56),(50,76,39,68,64,86),(74,78,63,82,78,76)]
]


def tracked_glyph(name, origin, right, up, material, *, italic=False, raised=False,
                  parent=None):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "2D"
    data.fill_mode = "BOTH"
    data.resolution_u = 10
    data.extrude = .012 if raised else 0
    data.bevel_depth = .002 if raised else .0
    unit = .00116
    center = 63 if italic else 52
    for contour in (ITALIC_A if italic else ROMAN_A):
        spline = data.splines.new("BEZIER")
        spline.bezier_points.add(len(contour)-1)
        spline.use_cyclic_u = True
        for point, (x,y,lx,ly,rx,ry) in zip(spline.bezier_points, contour):
            point.handle_left_type = point.handle_right_type = "FREE"
            point.co = ((x-center)*unit, (y-48)*unit, 0)
            point.handle_left = ((lx-center)*unit, (ly-48)*unit, 0)
            point.handle_right = ((rx-center)*unit, (ry-48)*unit, 0)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = origin
    right, up = Vector(right), Vector(up)
    obj.rotation_euler = Matrix((right, up, right.cross(up))).transposed().to_euler()
    if raised:
        obj.scale.x = -1
    data.materials.append(material)
    return obj


ROW_ANGLES = [radians(value) for value in (28, 11, -6, -23)]
SLOT = tau / 22
PITCH = (25.4 / 12) / 16.7  # 12 CPI, scene units are one nominal ball radius.
ROCKER_ANGLE = radians(-15)
BALL_OFFSET = Vector((0,-.36,1.55))
RIM_RADIUS = 1.005
PLATEN_Z = .04
PLATEN_Y = 2.91
PLATEN_RADIUS = 1.42
STRIKE_Z = .24
PAPER_Y = PLATEN_Y - (PLATEN_RADIUS**2-(STRIKE_Z-PLATEN_Z)**2)**.5


def ball(materials, root, mapping, italic):
    steel, black = materials["chrome"],materials["shadow"]
    profile = [(cos(phi),sin(phi)) for phi in
               (radians(-37 + j*4) for j in range(20))]
    skin = [*profile, *((r-.085,z-.007) for r,z in reversed(profile)), profile[0]]
    lathe("Type element / hollow plated shell",skin,steel,root,hollow=True)
    shaft("Top identification cap",(0,0,.637),.68,.092,black,root,axis="Z")
    box("Type element finger release",(0,-.04,.709),(.69,.35,.06),
                black,.05,root)
    box("Latch hinge",(0,.26,.702),(.36,.16,.07),steel,.03,root)
    label("Pitch and style","12",.19,materials["key"],center=(0,-.365,.686),
          parent=root,style=" Bold")
    label("Ball identification","COURIER" if not italic else "COURIER ITALIC",
          .112,materials["key"],center=(0,.41,.686),parent=root)
    mesh("Alignment triangle",[(0,.55,.685),(-.065,.475,.685),(.065,.475,.685)],
         [(0,1,2)],materials["key"],root)

    active = None
    for row, layout in enumerate(mapping):
        elevation = ROW_ANGLES[row]
        for offset, char in zip(range(-5,17), layout, strict=True):
            azimuth = pi/2 - offset*SLOT
            outward = Vector((cos(azimuth)*cos(elevation),sin(azimuth)*cos(elevation),
                              sin(elevation)))
            up = Vector((-cos(azimuth)*sin(elevation),-sin(azimuth)*sin(elevation),
                         cos(elevation)))
            right = up.cross(outward)
            origin = outward * RIM_RADIUS
            if char == "a":
                active = tracked_glyph("Tracked type slug a",origin,right,up,steel,
                                       italic=italic,raised=True,parent=root)
            elif char:
                label(f"Type face {row}:{offset} {char}",char,.24,steel,
                      center=origin,parent=root,style=" Italic" if italic else "",
                      x_axis=right,y_axis=up,relief=.011,mirror=True)
    for i in range(22):
        azimuth = pi/2-i*SLOT
        r = .827
        tooth = box("Rotate detent skirt tooth",(r*cos(azimuth),r*sin(azimuth),-.605),
                    (.16,.14,.105),steel,.024,root)
        tooth.rotation_euler.z = azimuth
    return active


def paper(materials, cutaway=False):
    chrome, black, white, ink = (materials[k] for k in ("chrome","shadow","paper","ink"))
    root = empty("Platen and paper section" if cutaway else "Platen and full sheet", (0,0,0))
    start, end = (-.12,12.15) if cutaway else (-12.15,12.15)
    shaft("Rubber platen",((start+end)/2,PLATEN_Y,PLATEN_Z),
          PLATEN_RADIUS,end-start,black,root)
    shaft("Fixed platen shaft",((start+end)/2,PLATEN_Y,PLATEN_Z),
          .23,end-start+.4,chrome,root)
    # Upper sheet leaves the cylinder tangentially toward the back.
    segments = [(PLATEN_Y-(PLATEN_RADIUS+.008)*cos(t),PLATEN_Z+(PLATEN_RADIUS+.008)*sin(t))
                for t in (radians(-52 + i*5) for i in range(38))]
    segments += [(4.84,2.53),(5.13,3.29),(5.25,4.31),(5.32,5.9)]
    vertices = [(x,y,z) for y,z in segments for x in (max(-8.45,start),8.45)]
    faces = [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(segments)-1)]
    sheet = mesh("Paper, held by platen during the line",vertices,faces,white,root)
    for face in sheet.data.polygons:
        face.use_smooth = True
    modifier = sheet.modifiers.new("Sheet edge","SOLIDIFY")
    modifier.thickness = .008
    shaft("Paper bail rod",((start+end)/2,2.99,1.64),.073,end-start,chrome,root)
    for x in (-7.25,7.25):
        if x > start:
            shaft("Paper bail roller",(x,2.99,1.64),.205,.62,black,root)
    if cutaway:
        return root
    right, up = (1,0,0), (0,.141,.99)
    # An overprint is visible only after the type contacts this point.
    marks = [tracked_glyph(f"Ink impression {i+1}",(i*PITCH,PAPER_Y-.014,STRIKE_Z),
                           right,up,ink,italic=bool(i)) for i in range(2)]
    return root, marks


def visible(root, show):
    root.hide_render = not show
    for child in root.children_recursive:
        child.hide_render = not show


# US 88-character layout. Rows run from the upper printing band downward.
# Within each half, offsets run from -5 to +5, viewed as rotations from home.
# See the physical slot layout cross-check in preview-notes.md.
MAPPING = (
    "13784z25609!#&*$Z@%¢)(",
    "xudcltnekhb" + "XUDCLTNEKHB",
    "mvrao½.'isw" + 'MVRAO¼>"ISW',
    "gf;,/j=pqy-" + "GF:<?J+PQY_",
)
A_ROW, A_OFFSET = 2, -2
FPS = 30
LAST_FRAME = 474
FIRST_HIT, SECOND_HIT, SPEED_HIT, SLOW_HIT, REPRISE_HIT = 18, 64, 162, 294, 429


def ramp(time, start, end):
    phase = max(0, min(1, (time - start) / (end - start)))
    return phase * phase * (3 - 2 * phase)


def pulse(time, start, full, release, end):
    return ramp(time, start, full) - ramp(time, release, end)


def ribbon_object(materials, carrier):
    # Short exposed section of the ribbon across two moving guide fingers.
    # The feed hardware behind the cartridge is out of this local view.
    lift = empty("Ribbon lift guide assembly", (0, PAPER_Y-.034, STRIKE_Z), carrier)
    box("Black film ribbon", (0,0,0), (2.52,.021,.214), materials["ribbon"], .005, lift)
    for side in (-1, 1):
        guide = box("Ribbon lift finger", (side*1.12,-.025,-.085),
                    (.07,.115,.41),materials["steel"],.015,lift)
        guide.rotation_euler.y = side * .13
    return lift


def mechanism(materials, carrier, rocker, tilt, center):
    steel, dark = materials["steel"], materials["shadow"]
    shaft("Print shaft", (0,-1.65,-1.42), .145, 25.3, steel)
    shaft("Print sleeve bearing", (0,-1.65,-1.42), .247, 3.22, dark, carrier)
    box("Carrier casting", (0,-.32,-1.67), (3.23,2.69,.26), steel,.064,carrier)
    box("Rocker casting", (0,-.07,-.027), (2.20,1.09,.24),dark,.075,rocker)
    shaft("Rocker shaft", (0,0,0),.135,2.84,steel,rocker)
    for side in (-1, 1):
        leg = box("Yoke arm", (side*.81,center.y,center.z*.47),
                  (.22,.41,1.26),steel,.058,rocker)
        leg.rotation_euler.y = side * .18
        shaft("Tilt ring pivot pin",(side*.66,0,0),.085,.27,steel,tilt)
    shaft("Upper ball socket / spindle", (0,0,-.03),.216,1.21,steel,tilt,axis="Z")
    box("Fixed escapement rack", (0,1.22,-1.40), (24.8,.29,.17),dark,.025)
    for tooth in range(-80,81):
        x = tooth*PITCH
        mesh("Escapement rack tooth",
             [(x,1.06,-1.36),(x+PITCH*.77,1.06,-1.36),
              (x+PITCH*.77,.985,-1.36),(x,.985,-1.36),
              (x,1.06,-1.26),(x+PITCH*.77,1.06,-1.26),(x,.985,-1.26)],
             [(0,1,2,3),(0,4,5,1),(0,3,6,4),(4,6,2,1,5),(3,2,6)],steel)
    # The pawls and torque bar are below the cut. Only the rack and the
    # carrier's measured pitch are visible in this workprint.


def materials_for_preview():
    return {
        "shell": surface("Selectric blue enamel",(.094,.229,.268),.27,.32),
        "shadow": surface("Charcoal molded plastic",(.047,.052,.055),.06,.41),
        "key": surface("Warm flint keycaps",(.73,.697,.61),.0,.38),
        "ink": surface("Carbon-black impression",(.009,.012,.015),.01,.59),
        "paper": surface("Cream typing bond",(.82,.79,.69),.0,.82),
        "steel": surface("Satin carrier steel",(.33,.36,.40),.68,.35),
        "chrome": surface("Bright nickel-plated type element",(.57,.61,.66),.78,.26),
        "ribbon": surface("Black carbon-film ribbon",(.024,.025,.03),.12,.34),
        "follow": surface("Warm tracking highlight on the selected a",(.95,.38,.072),.4,.3),
        "stage": surface("Slate desktop",(.056,.077,.089),.0,.72),
    }


def setup(width, height):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.frame_end, scene.render.fps = LAST_FRAME, FPS
    render_settings(scene, "BLENDER_EEVEE", width, height, 12)
    scene.render.image_settings.file_format = "JPEG"
    studio_world(scene, (.19,.22,.27), .52)

    materials = materials_for_preview()
    cover, a_key = cabinet(materials)
    complete_paper, marks = paper(materials)
    section_paper = paper(materials,cutaway=True)
    replay_mark = tracked_glyph("Replay ink impression",(0,PAPER_Y-.014,STRIKE_Z),
                                (1,0,0),(0,.141,.99),materials["ink"])
    box("Studio table",(0,-3.0,-4.24),(200,200,.29),materials["stage"],.1)
    carrier = empty("Escaping carrier", (0,0,0))
    strike_normal = Vector((0, PLATEN_Y-PAPER_Y, PLATEN_Z-STRIKE_Z)).normalized()
    strike = Vector((0,PAPER_Y-.014,STRIKE_Z))
    pivot = strike - (RIM_RADIUS+.013)*strike_normal - Matrix.Rotation(
        ROCKER_ANGLE,3,"X") @ BALL_OFFSET
    rocker = empty("Print rocker, pivots toward the paper", pivot, carrier)
    tilt = empty("Tilt ring, transverse character-band axis", BALL_OFFSET, rocker)
    rotate = empty("Upper socket, rotates about the tilted element axis", (0,0,0), tilt)
    heads = [empty(style, (0,0,0), rotate) for style in ("Courier 12", "Courier 12 Italic")]
    glyph, italic_glyph = [ball(materials, root, MAPPING, bool(i))
                          for i, root in enumerate(heads)]
    tracked = glyph.copy()
    tracked.data = glyph.data.copy()
    bpy.context.collection.objects.link(tracked)
    tracked.name = "Editorial highlight following the Courier a"
    tracked.data.materials[0] = materials["follow"]
    assert italic_glyph
    neutral_tilt = strike_normal.angle(Vector((0,1,0))) * -1 - ROW_ANGLES[0] - ROCKER_ANGLE

    mechanism(materials, carrier, rocker, tilt, BALL_OFFSET)
    ribbon = ribbon_object(materials, carrier)
    camera_data = bpy.data.cameras.new("Macro and table cameras")
    camera = bpy.data.objects.new("Active camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    area(scene,"Long softbox",(-5,-8,12),(0,0,0),1750,(9,6),(1,.93,.8))
    area(scene,"Narrow cold edge",(7,4,8),(0,0,0),1850,(7,5),(.68,.81,1))
    area(scene,"Print point fill",(-3.8,-.8,3.8),(0,1,.28),68,(2.1,1.4),(1,.93,.82))
    area(scene,"Dark side bounce",(5,-5,2),(0,0,0),340,(10,7),(.68,.83,1))

    def view(position, target, scale):
        camera.location = position
        camera.rotation_euler = (Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = scale
        camera_data.clip_start = .016

    def apply(frame, *, key_closeup=False):
        # The original-speed strike is sampled over a roughly 65 ms cycle.
        # Interpolation on the slow view establishes order, not measured cam timing.
        second = 47 <= frame <= 108
        replay = 148 <= frame <= 450
        slow = 181 <= frame <= 402
        hit = (SLOW_HIT if slow else REPRISE_HIT if frame >= 403 else SPEED_HIT
               if replay else SECOND_HIT if second else FIRST_HIT)
        time = (frame-hit) / (96 if slow else 1)
        selection_r = pulse(time,-.99,-.37,.20,.80)
        selection_t = pulse(time,-.94,-.34,.24,.86)
        rocking = pulse(time,-.54,0,.041,.42)
        film = pulse(time,-.79,-.15,.08,.49)
        movement = ramp(time,.48,.99)
        advance = (int(second) + movement) * PITCH
        if 109 <= frame <= 147 or frame > 450:
            advance = 2*PITCH
        start_z = a_key["rest_z"]
        key_travel = pulse(frame, hit-6,hit-3,hit,hit+3)
        a_key.location.z = start_z - .29*key_travel
        carrier.location.x = advance
        rocker.rotation_euler.x = ROCKER_ANGLE * rocking
        tilt.rotation_euler.x = neutral_tilt + (ROW_ANGLES[0]-ROW_ANGLES[A_ROW])*selection_t
        rotate.rotation_euler.z = A_OFFSET * SLOT * selection_r
        ribbon.location.z = STRIKE_Z-.292*(1-film)
        visible(heads[0], not second)
        visible(heads[1], second)
        glyph.hide_render = second or slow
        tracked.hide_render = not slow
        visible(complete_paper, not replay)
        visible(section_paper, replay)
        marks[0].hide_render = replay or frame < FIRST_HIT
        marks[1].hide_render = replay or frame < SECOND_HIT
        replay_mark.hide_render = not replay or frame < hit

        expose = ramp(frame,123,146)
        # Cutaway transition. In the actual print cycle the shell is static.
        cover.location.y = -4.6*ramp(frame,128,146)
        cover.location.z = 4.4*expose
        visible(cover, frame < 145)

        if key_closeup or frame <= 14 or 47 <= frame <= 60 or frame in (FIRST_HIT, SECOND_HIT):
            x, y, z = a_key.location
            drift = (frame % 47) * .009
            view((x+3.1+drift,y-5.7,z+7.3),(x+.78,y+.24,z),5.38)
        elif frame <= 108 or frame > 450:
            # Camera inside the air gap at the fixed platen. A scale change,
            # rather than a physically larger glyph, makes the imprint legible.
            center = PITCH*.5
            scale = .385 + .036*ramp(frame,70,104)
            view((center,PAPER_Y-.176,STRIKE_Z+.034),(center,PAPER_Y,STRIKE_Z+.003),scale)
        elif frame <= 147:
            t = ramp(frame,109,147)
            view((16-11*t,-28+23.0*t,17-13.0*t),
                 (0,-3.1+3.6*t,-.41+.63*t),32.7-28.4*t)
        elif slow:
            if 263 <= frame <= 351:
                t = ramp(frame,263,351)
                view((-4.7,1.51-.09*t,.92),(.0,1.03,.24),3.10)
            elif frame >= 352:
                view((-1.23,-4.04,1.68),(.16,.82,-.37),3.95)
            else:
                t = ramp(frame,181,262)
                view((-4.2,1.81+.49*t,2.85-.6*t),(.0,.65,.27),4.08)
        else:
            view((-4.2,1.81,2.85),(.0,.65,.27),4.08)
        bpy.context.view_layer.update()
        if frame == SLOW_HIT:
            contact = tracked.matrix_world @ Vector((0,0,.013))
            normal = (tracked.matrix_world.to_3x3() @ Vector((0,0,1))).normalized()
            assert (contact-strike).length < .006, (tuple(contact),tuple(strike))
            assert normal.dot(strike_normal) > .999, tuple(normal)

    a_key["rest_z"] = a_key.location.z
    visibility = {replay_mark, *marks, *heads, glyph, tracked, cover, complete_paper, section_paper}
    for root in (*heads, complete_paper, section_paper, cover):
        visibility.update(root.children_recursive)

    def save(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        prior_visibility = {}
        for frame in range(1, LAST_FRAME+1):
            scene.frame_set(frame)
            apply(frame)
            for obj in (carrier, rocker, tilt, rotate, cover, a_key, ribbon, camera):
                obj.keyframe_insert(data_path="location", frame=frame)
                obj.keyframe_insert(data_path="rotation_euler", frame=frame)
            for obj in visibility:
                hidden = obj.hide_render
                if prior_visibility.get(obj) != hidden:
                    obj.keyframe_insert(data_path="hide_render", frame=frame)
                    obj.hide_viewport = hidden
                    obj.keyframe_insert(data_path="hide_viewport", frame=frame)
                    prior_visibility[obj] = hidden
            camera_data.keyframe_insert(data_path="ortho_scale", frame=frame)
        for frame, name in ((1,"Same key"),(64,"Second impression"),(109,"Selectric II"),
                            (148,"Real speed"),(181,"Follow a"),(294,"Imprint"),
                            (325,"Return and advance"),(403,"Real speed replay")):
            scene.timeline_markers.new(name, frame=frame)
        scene.frame_set(233)
        bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()))

    return scene, apply, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--only", type=int, nargs="*")
    parser.add_argument("--blend", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene, apply, save = setup(args.width, args.height)
    args.frames.mkdir(parents=True, exist_ok=True)
    if args.blend:
        save(args.blend)
        # Render the same animated data as stored in the editable scene.
        apply = lambda frame: None
    for frame in args.only or range(1,LAST_FRAME+1):
        scene.frame_set(frame)
        apply(frame)
        scene.render.filepath = str((args.frames/f"{frame:04d}.jpg").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
