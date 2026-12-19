"""Additional Selectric II shots, reusing the core workprint's geometry and ink."""
import argparse
from math import cos, floor, pi, radians, sin, tau
from pathlib import Path
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_scene as core
from assemble_workprint import CUTS, FINAL_SIZE, final_samples, motion_samples
from preview_scene import area, ball, box, empty, label, mesh, pulse, ramp, shaft, surface, visible

bpy = core.bpy
FPS = 24
# After the return stroke and before the carrier starts to travel.
ADVANCE_HANDOFF = .43
# Frame counts belong to individual cached camera takes, not the final edit.
TAKES = {
    "machine": 35, "unlock": 30, "seat": 34, "find_a": 94, "under_key": 54,
    "interposer": 108, "select": 80, "steel_tapes": 154, "align": 58, "contact": 112,
    "strike_speed": 26, "advance": 122, "escapement": 120, "two_balls": 118,
    "end": 70, "cover_reveal": 42,
}


def strap(name, points, width, material, parent=None):
    # Thin strip along a route in the XY plane, with the narrow edge exposed.
    vertices = [(x,y,z+offset) for x,y,z in points for offset in (-width/2,width/2)]
    faces = [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(points)-1)]
    obj = mesh(name, vertices, faces, material, parent)
    obj.modifiers.new("Steel strip thickness", "SOLIDIFY").thickness = .012
    return obj


def profile(name, coordinates, thickness, material, parent=None):
    """Extrude a mechanism profile in the XZ plane."""
    size = len(coordinates)
    vertices = [(x,y,z) for y in (-thickness/2,thickness/2) for x,z in coordinates]
    faces = [tuple(range(size-1,-1,-1)), tuple(range(size,2*size))]
    faces += [(i,(i+1)%size,(i+1)%size+size,i+size) for i in range(size)]
    obj = mesh(name, vertices, faces, material, parent)
    bevel = obj.modifiers.new("Stamped edges", "BEVEL")
    bevel.width, bevel.segments = .025, 2
    return obj


def keyboard_insert(materials):
    # Sectioned orientation: keyboard/front is left, filter shaft/rear is right.
    # Keyboard chapter, figs 1, 2, 6 and 7. Only a subset of the lugs/bails is shown.
    steel, shadow, key, ink = [materials[k] for k in ("steel","shadow","key","ink")]
    station = empty("Keyboard section, source geometry simplified", (48,0,0))
    deck = box("Keyboard cut edge",(-.9,.86,.88),(6.45,.23,.17),shadow,.03,station)
    pin = empty("Keylever fulcrum",(.92,0,.97),station)
    profile("Keylever", [(-3.1,.02),(-1.06,.0),(.3,.025),(1.2,.3),(1.14,.1),
                        (.35,-.17),(-.2,-.18),(-2.97,-.18)], .18,steel,pin)
    cap = box("Sectioned A key", (-2.06,0,.21),(.8,.74,.34),key,.09,pin)
    label("A key legend","A",.24,ink,center=(0,0,.172),parent=cap,style=" Bold")
    pawl = box("Keylever pawl",(-.16,0,-.36),(.17,.18,.46),steel,.027,pin)
    shaft("Keylever pivot pin",(.92,0,.97),.112,.45,shadow,station,axis="Z").rotation_euler.x = pi/2

    pivot = empty("Interposer, drops into filter shaft path", (-2.0,0,-.065), station)
    plate = profile("Stamped interposer",[(0,.0),(.24,.26),(2.24,.29),(2.63,.48),
                     (2.91,.46),(3.04,.25),(4.21,.21),(4.19,.0)],
                    .19,materials["follow"],pivot)
    for x, width, height in ((.8,.18,.28),(1.84,.24,.26),(2.7,.36,.29),(3.29,.2,.25)):
        box("Interposer lug", (x,0,-height/2), (width,.19,height),
            materials["follow"],.02,pivot)
    bail_offset = (.8,1.27,1.84,2.24,2.7,3.29)
    bails = []
    for index,x in enumerate(bail_offset):
        bail = empty("Cycle bail" if index == 4 else "Selector bail portion",
                     (x-2.12,0,-.90),station)
        alloy = materials["teal"] if index in (0,2,5) else steel
        box("Crossbar", (0,0,.375), (.14,1.17,.13),alloy,.024,bail)
        for side in (-1,1):
            box("Crossbar support", (0,side*.56,.20),(.12,.12,.42),
                steel,.023,bail)
        bails.append(bail)
    drive = empty("Powered filter shaft", (2.26,0,-.22), station)
    axle = shaft("Filter shaft", (0,0,0), .226, 1.62, steel, drive,axis="Z")
    axle.rotation_euler.x = pi/2
    box("Filter shaft working face",(-.15,0,.18),(.20,1.2,.13),key,.028,drive)
    area(bpy.context.scene,"Key section softbox",(44,-4,8),(48,0,0),1500,(9,5),(1,.90,.76))
    area(bpy.context.scene,"Key section edge",(51,4,5),(48,0,0),1000,(6,4),(.62,.83,1))
    return station, pin, pivot, bails, drive


def escapement_insert(materials):
    # Side section after the escapement diagrams (fig 1 and operating sequence).
    # Retraction is opened up here to make the elongated mounting slot visible.
    station = empty("Single escapement pawl section", (73,0,0))
    step = .53
    steel, shadow, gold = [materials[k] for k in ("steel","shadow","follow")]
    box("Rack section", (0,0,-.37),(8.1,.37,.38),steel,.05,station)
    for row in range(-7,8):
        x = row*step
        profile("Rack tooth",[(x,-.23),(x+.085,.0),(x+step,-.23)],.37,steel,station)
    carrier = empty("Carrier and floating mounting pin",(-.03,0,0),station)
    box("Carrier support",(-.72,.37,.5),(2.4,.48,.72),shadow,.075,carrier)
    pin = shaft("Pin inside elongated pawl slot",(-.87,-.16,.52),.135,.42,steel,carrier,axis="Z")
    pin.rotation_euler.x = pi/2
    pawl = empty("Escapement pawl, slot and engagement tip",(0,-.26,0),station)
    profile("Upper wall of pawl", [(-1.66,.61),(-1.69,.80),(-.25,.78),(.19,.47),
                                  (.11,.33),(-.47,.61)],.15,gold,pawl)
    profile("Lower wall and tooth of pawl",[(-1.66,.37),(-.45,.37),(-.22,.49),
                                          (.20,.48),(.01,-.046),(-.17,.11),
                                          (-.32,.30),(-1.68,.28)],.15,gold,pawl)
    box("End of floating pawl slot",(-1.675,0,.54),(.13,.15,.43),gold,.031,pawl)
    area(bpy.context.scene,"Escapement section softbox",(69,-5,6),(73,0,0),1600,(7,4),(1,.90,.76))
    area(bpy.context.scene,"Escapement edge",(75,3,6),(73,0,0),850,(7,4),(.64,.86,1))
    return station, carrier, pawl, step


def fit_latch(head):
    catch = next(o for o in head.children if o.name.startswith("Type element finger release"))
    hinge = empty("Hinged finger release", (0,.255,.706),head)
    catch.parent = hinge
    catch.location.y -= .255
    catch.location.z -= .706
    catch.scale.y = 1.38
    return hinge


def setup(width=864, height=486):
    scene, _, _ = core.setup(width, height)
    scene.render.fps = FPS
    scene.render.image_settings.quality = 93
    materials = core.materials_for_preview()
    materials["blue"] = surface("Tilt tape highlight",(.13,.53,.75),.58,.26)
    materials["teal"] = surface("Rotate tape highlight",(.18,.68,.55),.58,.26)
    materials["cut"] = surface("Platen cut edge charcoal",(.14,.155,.167),.12,.48)
    materials["warm"] = surface("Cutaway tip of the carbon ribbon",(.12,.064,.11),.34,.32)
    get = bpy.data.objects.__getitem__
    cover = get("Top shell, cutaway only")
    carrier = get("Escaping carrier")
    rocker = get("Print rocker, pivots toward the paper")
    tilt = get("Tilt ring, transverse character-band axis")
    rotate = get("Upper socket, rotates about the tilted element axis")
    ribbon = get("Ribbon lift guide assembly")
    cue = get("Editorial highlight following the Courier a")
    glyph = get("Tracked type slug a")
    italic_glyph = get("Tracked type slug a.001")
    heads = [get("Courier 12"), get("Courier 12 Italic")]
    latches = [fit_latch(head) for head in heads]
    full_paper = get("Platen and full sheet")
    paper_section = get("Platen and paper section")
    ink = [get("Ink impression 1"),get("Ink impression 2")]
    cue_print = get("Replay ink impression")
    a_key = get("A key")
    camera = scene.camera
    edge = shaft("Section face of the rubber platen",(-.125,core.PLATEN_Y,core.PLATEN_Z),
                 core.PLATEN_RADIUS,.012,materials["cut"],paper_section)
    # The two paths here omit long return runs and side pulleys outside the cut.
    # Rotate: lower carrier pulley drives the rotate shaft/socket.
    # Tilt: the carrier pulley and link drive the tilt ring about its cross pin.
    rotate_tape = empty("Rotate tape local path", (0,-.43,-.64),carrier)
    pulley = shaft("Rotate tape carrier pulley", (0,0,0),.34,.10,materials["steel"],
                   rotate_tape,axis="Z")
    connection = shaft("Rotate shaft segment rising to the socket",(0,0,.29),
                       .07,.64,materials["teal"],rotate_tape,axis="Z")
    green_points = [(-3.15,-.33,0)] + [
        (.34*cos(radians(n)),.34*sin(radians(n)),0) for n in range(-90,91,15)
    ] + [(3.0,.34,0)]
    strap("Local rotate tape wrap",green_points,.072,materials["teal"],rotate_tape)
    blue_root = empty("Tilt tape local path",(.22,-.83,-.31),carrier)
    tilt_pulley = shaft("Tilt carrier pulley", (0,0,0),.218,.093,materials["steel"],
                        blue_root,axis="Z")
    tilt_pulley.rotation_euler.y = radians(22)
    strap("Local tilt tape spans", [(-3,0,-.10),(-.28,0,-.10),(0,-.13,-.14),
          (.24,0,-.11),(3.04,.01,-.11)],.073,materials["blue"],blue_root)
    blue_link = box("Tilt pulley-to-ring linkage",(.26,.22,.41),(.087,.105,.89),
                    materials["blue"],.025,blue_root)
    blue_link.rotation_euler.x = radians(-25)
    # Color-aided display of the two axes close to the real ring and socket.
    axis_group = empty("Axes indicated at actual pivot and socket", (0,0,0),tilt)
    shaft("Transverse tilt pin highlight",(0,0,-.058),.072,1.52,materials["blue"],axis_group)
    shaft("Rotate socket highlight",(0,0,-.17),.14,.29,materials["teal"],axis_group,axis="Z")

    keyboard, lever, interposer, bails, filter_shaft = keyboard_insert(materials)
    escape_section, escape_carriage, escape_pawl, step = escapement_insert(materials)
    strike_normal = Vector((0,core.PLATEN_Y-core.PAPER_Y,core.PLATEN_Z-core.STRIKE_Z)).normalized()
    idle = -strike_normal.angle(Vector((0,1,0))) - core.ROW_ANGLES[0] - core.ROCKER_ANGLE
    key_rest = a_key.location.z

    # End insert, both balls isolated in the same pose. Their selected character
    # face is aimed at the same camera without altering the slot/ring layout.
    display = empty("Two physical type elements in matching orientation", (25,0,0))
    balls_for_display = []
    for idx, x in enumerate((-1.22,1.22)):
        head = empty(("Courier upright specimen","Courier italic specimen")[idx],
                     (x,0,-3.58),display)
        face = ball(materials,head,core.MAPPING,bool(idx))
        face.data.materials[0] = materials["follow"]
        # Aim the outward normal of the tracked a toward the camera.
        head.rotation_euler.z = radians(190)
        balls_for_display.append(head)
    area(scene,"Specimen softbox",(22,-6,5),(25,0,-3.5),1050,(7,5),(1,.91,.78))
    area(scene,"Specimen edge",(29,4,2),(25,0,-3.5),950,(5,4),(.66,.85,1))

    def view(position, target, scale):
        camera.location = position
        camera.rotation_euler = (Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.type = "ORTHO"
        camera.data.ortho_scale = scale
        camera.data.clip_start = .014

    def print_cycle(phase, column=0, italic=False, highlight=True):
        selection_r = pulse(phase,-.99,-.37,.20,.80)
        selection_t = pulse(phase,-.94,-.34,.24,.86)
        rocking = pulse(phase,-.54,0,.041,.42)
        film = pulse(phase,-.79,-.15,.08,.49)
        movement = ramp(phase,.48,.99)
        carrier.location.x = (column + movement) * core.PITCH
        rocker.rotation_euler.x = core.ROCKER_ANGLE * rocking
        tilt.rotation_euler.x = idle + (core.ROW_ANGLES[0]-core.ROW_ANGLES[core.A_ROW])*selection_t
        rotate.rotation_euler.z = core.A_OFFSET*core.SLOT*selection_r
        ribbon.location.z = core.STRIKE_Z-.292*(1-film)
        a_key.location.z = key_rest-.29*pulse(phase,-1.25,-.74,.07,.75)
        visible(heads[0],not italic)
        visible(heads[1],italic)
        glyph.hide_render = italic or highlight
        italic_glyph.hide_render = not italic
        cue.hide_render = italic or not highlight

    def apply(shot, frame, *, motion_fix=False):
        n = TAKES[shot]
        u = (frame-1)/(n-1)
        for group in (keyboard,escape_section,display,axis_group,rotate_tape,blue_root):
            visible(group,False)
        for head, latch in zip(heads,latches):
            head.location = (0,0,0)
            latch.rotation_euler.x = 0
        print_cycle(-1.4,highlight=False)
        visible(cover,True)
        cover.location = (0,0,0)
        visible(full_paper,True)
        visible(paper_section,False)
        for mark in (*ink,cue_print):
            mark.hide_render = True

        if shot == "machine":
            view((14-5*u,-24+3*u,15+1.2*u),(0,-3.2,-.46),31.8-2.6*u)
        elif shot in ("unlock","seat"):
            seating = shot == "seat"
            print_cycle(-1.4,column=1,italic=seating,highlight=False)
            ink[0].hide_render = False
            active = int(seating)
            travel = 1-ramp(u,.10,.73) if seating else ramp(u,.46,.98)
            opened = 1-ramp(u,.73,.98) if seating else ramp(u,.06,.45)
            heads[active].location.z = 2.50*travel
            latches[active].rotation_euler.x = -radians(72)*opened
            orbit = 1-u if seating and motion_fix else u
            view((-3.46+.32*orbit,-4.0,6.05+.18*orbit),
                 (.05,.58,.56+1.07*travel),4.55)
        elif shot == "find_a":
            print_cycle(-1.45,highlight=True)
            view((-3.70+.42*u,1.38+.18*u,4.15-.93*u),
                 (0,.59,.37),3.64-.57*u)
        elif shot == "cover_reveal":
            # Match the exit from the ball macro and travel toward the A key.
            # The shell remains in place while this camera crosses the machine.
            t = ramp((frame-1)/n, 0, 1)
            arch = sin(pi*t)
            x,y,z = a_key.location
            print_cycle(-1.45,highlight=t < .67)
            position = Vector((-3.28,1.56,3.22)).lerp(Vector((x-3.4,y-3.8,z+5.4)),t)
            position.z += 6.8*arch
            target = Vector((0,.59,.37)).lerp(Vector((x+.14,y+.37,z-.03)),t)
            view(position,target,3.07+1.15*t+5.6*arch)
        elif shot == "under_key":
            print_cycle(-1.35,highlight=False)
            x,y,z = a_key.location
            cover.location.z = 1.55*ramp(u,.10,.81)
            view((x-3.4+1.7*u,y-3.8,z+5.4-1.84*u),
                 (x+.14,y+.37,z-.03),4.22-.95*u)
            a_key.location.z -= .25*ramp(u,.42,.87)
        elif shot in ("interposer","select"):
            visible(keyboard,True)
            # Keylever first lowers the interposer. The powered filter shaft
            # then swings its working face into it and drives it toward front.
            press = ramp(u,.12,.65) if shot == "interposer" else 1.0
            drive = ramp(u,.20,.63) if shot == "select" else 0
            release = ramp(u,.82,1.00) if shot == "select" else 0
            lever.rotation_euler.y = -.155*press*(1-release)
            interposer.rotation_euler.y = .139*press*(1-release)
            interposer.location.x = -2.0-.34*drive*(1-release)
            interposer.location.z = -.065-.056*press*(1-release)
            filter_shaft.rotation_euler.y = -tau*(u if shot=="select" else .0)
            for idx,bail in enumerate(bails):
                degree = (press*.19 if idx == 4 else drive*.46 if idx in (0,2,5) else 0)
                bail.rotation_euler.y = -degree*(1-release)
            if shot == "interposer":
                view((46.3,-7.6,3.54-.8*u),(47.81,0,.22),6.55-.6*u)
            else:
                view((49.8-2.1*u,-6.0,1.47+1.1*u),(48.08,0,-.03),4.88-.37*u)
        elif shot == "steel_tapes":
            visible(cover,False)
            elapsed = -1.21+.84*ramp(u,.12,.86)
            print_cycle(elapsed,highlight=True)
            ribbon.location.z = core.STRIKE_Z-.292
            visible(rotate_tape,True)
            visible(blue_root,True)
            visible(axis_group,True)
            tilt_pulley.rotation_euler.z = .55*ramp(u,.24,.91)
            pulley.rotation_euler.z = core.A_OFFSET*core.SLOT*ramp(u,.16,.84)
            blue_link.rotation_euler.x = radians(-25) - .17*ramp(u,.24,.91)
            view((-3.85+1.5*u,-5.2+2.8*u,2.55+2.4*u),
                 (0,.20+.38*u,-.04+.32*u),6.95-2.30*u)
        elif shot in ("align","contact","strike_speed"):
            visible(cover,False)
            visible(full_paper,False)
            visible(paper_section,True)
            if shot == "align":
                print_cycle(-.37,highlight=True)
                ribbon.location.z = core.STRIKE_Z-.292
                view((-3.8+.43*u,2.46-.44*u,2.45-.49*u),(-.03,.94,.40),3.52-.34*u)
            elif shot == "contact":
                swing = .37*ramp(u,.29,.55)
                retreat = .43*ramp(u,.58,.92)
                phase = -.37 + swing + retreat
                if abs(phase) < 1e-8:
                    phase = 0
                print_cycle(phase,highlight=True)
                if u <= .58:
                    ribbon.location.z = core.STRIKE_Z-.292*(1-ramp(u,.02,.28))
                cue_print.hide_render = phase < 0
                view((-3.62+.20*u,.32-.28*u,1.65-.39*u),(.015,1.04,.39),3.48-.38*u)
                if phase == 0:
                    bpy.context.view_layer.update()
                    tip = cue.matrix_world @ Vector((0,0,.013))
                    assert abs(tip.y-(core.PAPER_Y-.014)) < .006, tip
            else:
                # Centre the short live-speed cycle on the strike transient at
                # 48.19 s. Let the next angle own carriage travel.
                phase = min((42*u-17)*.36,ADVANCE_HANDOFF) if motion_fix else (frame-11)*.60
                print_cycle(phase,highlight=False)
                cue_print.hide_render = phase < 0
                view((-3.5,-1.48,2.92),(0,.62,.27),4.05)
        elif shot == "advance":
            visible(cover,False)
            if motion_fix:
                phase = ADVANCE_HANDOFF+(1.04-ADVANCE_HANDOFF)*ramp(u,.03,.80)
            else:
                phase = .26+.78*ramp(u,.12,.80)
            print_cycle(phase,highlight=False)
            ink[0].hide_render = False
            view((-1.64,-5.05,1.67),(.21,.88,-.24),3.76)
        elif shot == "escapement":
            visible(escape_section,True)
            release = ramp(u,.14,.30)
            seek = ramp(u,.30,.55)
            engage = ramp(u,.55,.67)
            follow = ramp(u,.65,.86)
            angle = -.28*(release-engage)
            anchor = Vector((-.87-step*seek,0,.52))
            recenter = anchor - Matrix.Rotation(angle,3,"Y") @ anchor
            escape_pawl.location = Vector((step*seek,-.26,0))+recenter
            escape_pawl.rotation_euler.y = angle
            escape_carriage.location.x = -.03+step*follow
            view((73.06,-7.8,2.98-.27*u),(72.77,.05,.26),5.08-.63*u)
        elif shot == "two_balls":
            visible(display,True)
            for idx,head in enumerate(balls_for_display):
                head.rotation_euler.z = radians(179+6*(1-u)+idx*4)
            view((24.6+.49*u,-6.9,1.55-.74*u),(25,0,-3.53),5.39-.67*u)
        elif shot == "end":
            print_cycle(-1.4,column=2,italic=True,highlight=False)
            for mark in ink:
                mark.hide_render = False
            view((14-3.3*u,-23+2.2*u,16),(0,-2.83,-.38),32.3-2.3*u)
    return scene, apply


def render_motion_fix(folder, shots, *, final=False):
    """Render each new pose at its edit time and retain usable cached poses."""
    if final:
        samples = {target: (cut, output, source)
                   for cut, output, source, target in final_samples(folder)}
    else:
        samples = {folder / cut.name / f"{output:04}.jpg": (cut, output, source)
                   for cut, output, source, needed in motion_samples() if needed}
    starts = {cut.name: previous for previous, cut in
              zip([0, *(cut.end_frame for cut in CUTS)], CUTS)}
    for use_core in (True, False):
        pending = [(target, cut, output, source) for target, (cut, output, source) in samples.items()
                   if (cut.cached and cut.name != "cover_reveal") == use_core
                   and (shots is None or cut.name in shots) and not target.is_file()]
        if not pending:
            continue
        if use_core:
            scene, apply, _ = core.setup(*(FINAL_SIZE if final else (960, 540)))
        else:
            scene, apply = setup(*FINAL_SIZE) if final else setup()
        if final:
            scene.render.image_settings.quality = 96
        for target, cut, output, source in pending:
            target.parent.mkdir(parents=True, exist_ok=True)
            if cut.name == "cover_reveal":
                if final:
                    progress = (source - cut.first) / (cut.last - cut.first)
                    source = 1 + progress * (cut.end_frame - starts[cut.name] - 1)
                else:
                    source = 1 + output - starts[cut.name]
            scene.frame_set(floor(source), subframe=source % 1)
            if use_core:
                apply(source,key_closeup=cut.name in {"key_first","key_second"})
            else:
                apply(cut.name,source,motion_fix=True)
            scene.render.filepath = str(target.resolve())
            bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--shots", nargs="+")
    parser.add_argument("--motion-fix", action="store_true")
    parser.add_argument("--final", action="store_true", help="Render the corrected edit at native 1080p")
    parser.add_argument("--samples", type=float, nargs="+",
                        help="Render only normalized positions in each specified shot")
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.motion_fix or args.final:
        render_motion_fix(args.frames,args.shots,final=args.final)
        return
    scene, apply = setup()
    for shot in args.shots or (name for name in TAKES if name != "cover_reveal"):
        folder = args.frames / shot
        folder.mkdir(parents=True, exist_ok=True)
        frames = ([round(t*(TAKES[shot]-1))+1 for t in args.samples]
                  if args.samples else range(1,TAKES[shot]+1))
        for frame in frames:
            target = folder / f"{frame:04d}.jpg"
            if target.is_file() and not args.replace:
                continue
            scene.frame_set(frame)
            apply(shot,frame)
            scene.render.filepath = str(target.resolve())
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
