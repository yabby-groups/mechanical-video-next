"""Original 3D staging of a pressed CD, with enlarged optical teaching views."""

from math import asin, cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "music-box-cylinder"))
from stage import aim, area, joint, line, material, mesh, setup, shape, smooth, tube

IDS = (
    "window", "spiral", "interference", "spectrum", "along", "load", "pickup",
    "return", "timing", "speed", "samples", "coda",
)
RADIUS = 1.2
HOLE = .15
INNER = .50
OUTER = 1.16
TRACK_SPACING = 1.60
BLUE = (.025, .33, 1)
RED = (1, .07, .021)
WHITE = (.76, .87, 1)
GOLD = (.99, .53, .12)
PITS = ((-2.72, -2.25), (-1.91, -1.13), (-.52, -.19),
        (.18, .66), (1.22, 1.57), (1.96, 2.81))
CODA_NOTES = ((8/30, .36, 64), (.72, .34, 67), (1.18, .49, 69),
              (1.80, .35, 67), (2.25, .39, 64), (2.79, .36, 62),
              (3.25, 1.13, 60))


def annulus(name, inner, outer, bottom, top, mat, segments=128):
    vertices = [(r*cos(tau*i/segments), r*sin(tau*i/segments), z)
                for r,z in ((inner,bottom),(outer,bottom),(outer,top),(inner,top))
                for i in range(segments)]
    faces = []
    for group in range(4):
        next_group = (group+1)%4
        for i in range(segments):
            j = (i+1)%segments
            faces.append((group*segments+i, group*segments+j,
                          next_group*segments+j, next_group*segments+i))
    obj = mesh(name, vertices, faces, mat)
    for poly in obj.data.polygons:
        poly.use_smooth = poly.index//segments in (1, 3)
    return obj


def paint(name, rgb, light=.6):
    return material(name, rgb, roughness=.52, emission=light)


def spectrum_material():
    mat = material("Pressed aluminum with an animated diffraction lobe", (.52,.60,.72), .72, .25)
    tree = mat.node_tree
    nodes, links = tree.nodes, tree.links
    shader = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex.outputs["Object"], separate.inputs[0])

    def scalar(operation, a, b=None):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, (a,b)):
            if isinstance(value, (float,int)):
                socket.default_value = value
            elif value is not None:
                links.new(value, socket)
        return node

    angle = scalar("ARCTAN2", separate.outputs["Y"], separate.outputs["X"])
    phase = nodes.new("ShaderNodeValue")
    phase.label = "Lobe rotation with tilt"
    delta = scalar("SUBTRACT", angle.outputs[0], phase.outputs[0])
    twice = scalar("MULTIPLY", delta.outputs[0], 2)
    band = scalar("SINE", twice.outputs[0])
    color_position = scalar("MULTIPLY_ADD", band.outputs[0], 1.22)
    color_position.inputs[2].default_value = .5
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    stops = (
        (0, (.006,.009,.015,1)), (.07,(.06,.019,.44,1)), (.20,(.015,.19,1,1)),
        (.36,(.01,.62,.93,1)), (.49,(.018,.81,.15,1)), (.65,(1,.71,.02,1)),
        (.79,(1,.17,.009,1)), (.91,(.65,.02,.008,1)), (1,(.008,.01,.013,1)),
    )
    ramp.color_ramp.elements[0].color = stops[0][1]
    ramp.color_ramp.elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        ramp.color_ramp.elements.new(pos).color = col
    links.new(color_position.outputs[0], ramp.inputs[0])
    links.new(ramp.outputs[0], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = .74
    return mat, phase


def disc(name, position, surface, back, clear):
    mount = joint(name, position)
    parts = [
        annulus(name+" polycarbonate", HOLE, RADIUS, -.023,.005,clear),
        annulus(name+" data surface", .317,1.172,.006,.011,surface),
        annulus(name+" silver hub", HOLE,.317,.006,.010,back),
        annulus(name+" label side", .323,1.159,-.024,-.023,back),
    ]
    for part in parts:
        part.parent = mount
    return mount


def phase_arc(name, origin, angle, distance, mat, thickness=.012):
    points = [(origin[0]+distance*cos(angle+u*.30), origin[1]+distance*sin(angle+u*.30),
               origin[2]) for u in (-1,-.75,-.5,-.25,0,.25,.5,.75,1)]
    return line(name, points, thickness, mat)


def slot_surface(name, y, edges, mat, highlighted, width=.19, depth=-.12):
    lip = .025
    profile = [(-3.6,0)]
    for start, end in edges:
        profile.extend(((start-lip,0),(start+lip,depth),(end-lip,depth),(end+lip,0)))
    profile.append((3.6,0))
    vertices = [(x,y+offset,z) for x,z in profile for offset in (-width,width)]
    faces = [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(profile)-1)]
    obj = mesh(name, vertices, faces, mat)
    obj.data.materials.append(highlighted)
    for polygon in obj.data.polygons:
        if polygon.index % 4 in (1, 2, 3):
            polygon.material_index = 1
    obj.modifiers.new("Visual thickness", "SOLIDIFY").thickness = .023
    return obj


def update_line(obj, points):
    for point, position in zip(obj.data.splines[0].points, points, strict=True):
        point.co = (*position,1)


def build(index, count):
    duration = count/30
    name = IDS[index]
    scene,camera = setup("The rainbow in a compact disc", (.19,.235,.31), .52,
                         background=name != "return")
    soft = (.89,.95,1)
    area(scene,"North window",(-4,-3,7),(0,0,.8),690,5.6,soft)
    area(scene,"Warm bounce",(2.5,4,4),(0,0,.7),540,4.2,(1,.73,.51))
    area(scene,"Silver edge",(3,-3,2),(0,0,.7),180,2.6,(.61,.76,1))

    silver = material("Aluminum",(.51,.61,.74),.77,.27)
    poly = material("Polycarbonate edge",(.31,.44,.56),.34,.22)
    metal = material("Anodized charcoal",(.063,.076,.097),.52,.34)
    paper = material("Ivory card",(.78,.74,.58),roughness=.78)
    gold = paint("Track direction and transitions",GOLD)
    blue = paint("Short wavelength",BLUE,1.1)
    red = paint("Long wavelength",RED,1.1)
    white = paint("White light",WHITE,.92)
    charcoal = material("Indigo deck",(.052,.079,.14),.32,.43)

    def window_stage():
        surface, phase = spectrum_material()
        cd = disc("Pressed music CD",(-1.25,.23,.58),surface,silver,poly)
        mirror = joint("Mirror",(1.35,.28,.59))
        shape("Mirror frame",(0,0,0),(1.91,1.91,.073),metal,.065).parent = mirror
        glass = material("Mirror neutral reflector",(.69,.73,.79),.64,.16)
        shape("Silver mirror",(0,0,.043),(1.77,1.77,.025),glass,.038).parent = mirror
        # The slim white patch is the window reflected in a plane mirror.
        stripe = shape("Neutral window reflection",(0,0,.058),(.21,1.74,.001),white,.003)
        stripe.parent = mirror
        shape("Oak table",(0,.3,.03),(8.0,4.8,.12),
              material("Smoked oak",(.22,.118,.061),roughness=.46),.07)
        wood = material("Subtle oak pore",(.205,.103,.057),roughness=.57)
        for i in range(23):
            y = -1.99+i*.191
            line("Table grain",[(-3.98+7.96*j/20,y+.011*sin(j+i),.092)
                                for j in range(21)],.0022,wood)
        frame = material("Painted window casing",(.36,.33,.29),roughness=.65)
        for x in (-2.8,-1.07,.66,2.39):
            shape("Window mullion",(x,2.65,2.28),(.081,.08,4.28),frame,.016)
        shape("Window sill",(-.21,2.62,.48),(5.35,.28,.14),frame,.025)

        def pose(t):
            progress = smooth(t/duration)
            tilt = .29 + .23*sin(t*.48)
            cd.rotation_euler = (tilt, -.29+.16*cos(t*.41), -.26)
            mirror.rotation_euler = (tilt,cd.rotation_euler.y,.04)
            stripe.location.x = .48*sin(t*.48-.35)
            phase.outputs[0].default_value = .42+.65*sin(t*.43)
            if name == "spectrum":
                aim(camera,(3.5,-6.3,5.65),(-.16,.46,.35),5.9-.32*progress)
            else:
                aim(camera,(2.6,-5.6,5.6),(-.12,.25,.48),6.05-.52*progress)
        return pose

    def spiral_stage():
        blank = annulus("Enlarged silver disc",HOLE,RADIUS,.04,.085,silver)
        track = []
        turns = 12
        for i in range(turns*92+1):
            f = i/(turns*92)
            a = tau*turns*f
            r = .34+.824*f
            track.append((r*cos(a),r*sin(a),.097))
        spiral = line("One continuous spiral",track,.008,
                      material("Spiral engraving",(.043,.116,.23),.43,.36))
        selected = line("Trace from inner to outer radius",track,.012,gold)
        pitch = line("One turn to the next",
                     [(.789,0,.106),(.858,0,.106)],.008,white)
        endpoints = [line("Track pitch endpoint",[(x,-.028,.106),(x,.028,.106)],.007,white)
                     for x in (.789,.858)]

        def pose(t):
            selected.data.bevel_factor_end = .003+.997*smooth((t-.9)/(duration*.78))
            k = smooth((t-duration*.36)/(duration*.57))
            pitch.hide_render = k < .70
            for endpoint in endpoints:
                endpoint.hide_render = pitch.hide_render
            aim(camera,(.14+1.15*k,-3.2+1.32*k,4.1),(.73*k,0,.085),3.4-2.69*k)
            scene["trace_fraction"] = selected.data.bevel_factor_end
            scene["pitch"] = TRACK_SPACING
        return pose

    def interference_stage():
        shape("Enlarged neighboring tracks",(0,.38,.007),(6.75,4.10,.16),charcoal,.07)
        spacing = .88
        for index in range(-2,3):
            x = index*spacing
            line("Local path of a spiral turn",[(x,-1.51,.109),(x,2.29,.109)],.025,silver)
        def fronts(color, wavelength, angle):
            # d*sin(theta) = lambda in the screen-plane teaching coordinates.
            objects = []
            for track in (-1,0,1):
                origin = (track*spacing,.18,.18)
                for order in range(6):
                    arc = phase_arc("Outgoing wavefront",origin,angle,.13+order*wavelength,color)
                    objects.append((arc,origin,order))
            return objects
        wavelength_blue,wavelength_red = (spacing*w/TRACK_SPACING for w in (.45,.65))
        angle_blue,angle_red = (pi/2-asin(w/spacing) for w in (wavelength_blue,wavelength_red))
        fan_blue = fronts(blue,wavelength_blue,angle_blue)
        fan_red = fronts(red,wavelength_red,angle_red)
        incident = [line("Incoming crest",[(-2.82,-1.4,.16),(2.82,-1.4,.16)],.012,white)
                    for _ in range(5)]
        rays = [line("Direction of aligned outgoing crests",
                     [(0,.18,.203),(2.8*cos(angle),.18+2.8*sin(angle),.203)],.012,col)
                for angle,col in ((angle_blue,blue),(angle_red,red))]
        for track in (-1,0,1):
            x = track*spacing
            tube("Light scattered by the track",(x,.18,.103),(x,.18,.187),.049,gold)
        def pose(t):
            p = t/duration
            for i,obj in enumerate(incident):
                y = (-1.31+(t*.31 + .28*i)%1.4)
                obj.location.y = y+1.4
                obj.hide_render = p > .25
            for group,angle,wave,start,ray in ((fan_blue,angle_blue,wavelength_blue,.23,rays[0]),
                                               (fan_red,angle_red,wavelength_red,.55,rays[1])):
                ray.hide_render = p < start
                for obj,origin,order in group:
                    d = .10+(order+(t*.81)%1)*wave
                    pts = [(origin[0]+d*cos(angle+k*.39),origin[1]+d*sin(angle+k*.39),.18)
                           for k in (-1,-.75,-.5,-.25,0,.25,.5,.75,1)]
                    update_line(obj,pts)
                    obj.hide_render = p < start or (start < .30 and .55 < p < .80)
            aim(camera,(0,-1.5,7.0),(.14,.42,.10),6.95-.45*smooth(p))
            scene["pitch"] = TRACK_SPACING
        return pose

    def spectrum_stage():
        colors = [paint("Visible spectrum", c, .96) for c in (
            (.22,.018,.72),BLUE,(.02,.7,.91),(.04,.79,.21),(1,.61,.022),(1,.19,.019),RED)]
        surface,phase = spectrum_material()
        cd = disc("Reference CD",(-2.0,.47,.24),surface,silver,poly)
        cd.rotation_euler = (.22,-.22,-.22)
        phase.outputs[0].default_value = .74
        card = shape("White projection card",(1.13,.16,.095),(3.1,1.87,.089),paper,.07)
        bars = []
        for row in range(2):
            for col,mat in enumerate(colors):
                start = -.19+col*.36
                width = .376 if row==0 else .095
                bar = shape("Projected spectrum band",(start,-.36+.88*row,.145),
                            (width,.30,.006),mat,0)
                bars.append((row,col,bar))
        lamp_body = shape("Lamp housing",(-2.25,-1.28,.33),(.79,.43,.37),metal,.061)
        beam = line("Incident white light",[(-2.26,-1.04,.35),(-1.86,.30,.40)],.018,white)
        def pose(t):
            p = t/duration
            for row,col,bar in bars:
                bar.hide_render = p < (.10 if row == 0 else .44) or (row==1 and col not in (0,2,5))
            aim(camera,(.5,-3.7,6.4),(-.12,.24,.22),6.8-.28*smooth(p))
        return pose

    def track_stage():
        plate = shape("Recording layer", (0,0,-.218),(7.18,2.84,.16),poly,.035)
        for k in (-2,-1,0,1,2):
            edges = tuple((a + .17*k,b + .17*k) for a,b in PITS)
            slot_surface(f"Turn {k}",k*.53,edges,silver,gold if k==0 else metal)
        pointer = tube("Spot on the chosen track",(0,0,.036),(0,0,.048),.095,white)
        edge_lines = []
        if name == "timing":
            for start,end in PITS:
                for x in (start,end):
                    edge_lines.append(line("Boundary becomes an event",
                                           [(x,0,.05),(x,-.98,.26),(x,-1.36,.26)],.009,gold))
            xs = [x for bounds in PITS for x in bounds]
            signal = [(-3.25,-1.71,.29)]
            for i,x in enumerate(xs):
                old = .28*(i%2); new = .28*((i+1)%2)
                signal.extend(((x,-1.71,.29+old),(x,-1.71,.29+new)))
            signal.append((3.32,-1.71,.29))
            trace = line("Sliced digital signal",signal,.021,gold)
        def pose(t):
            p = t/duration
            x = -3.1+6.2*max(0,min(1,(p-.09)/.79))
            pointer.location.x = x
            pointer.location.z = .042 - (.112 if any(a < x < b for a,b in PITS) else 0)
            pointer.hide_render = p < .07
            if name == "timing":
                for obj,edge in zip(edge_lines,(e for bounds in PITS for e in bounds),strict=True):
                    obj.hide_render = x < edge
                # The display is sliced at the same x coordinate as the spot.
                # The repeated vertices preserve the vertical transition at each boundary.
                update_line(trace,[(min(px,x),py,pz if px <= x else
                                    .29+.28*(sum(edge <= x for edge in xs)%2))
                                   for px,py,pz in signal])
                trace.hide_render = p < .09
                aim(camera,(.10,-5.2,5.9),(0,-.30,.01),7.75)
            else:
                q = smooth(p)
                aim(camera,(2-1.85*q,-4.9,5.9-3*q),(-.32+1.18*q,0,0),7.8-2.26*q)
            scene["read_x"] = x
        return pose

    def player_stage():
        base = shape("Sheet-steel deck",(0,.14,.13),(4.85,3.58,.17),metal,.082)
        body = shape("Upper steel cover",(0,.13,1.00),(4.84,3.51,.15),metal,.06)
        body.hide_render = name != "load"
        black = (name != "load")
        panels = []
        for label,location,size in (
            ("Front lower rail",(0,-1.65,.333),(4.83,.15,.22)),
            ("Front top rail",(0,-1.65,.927),(4.83,.15,.183)),
            ("Front left rail",(-2.17,-1.65,.64),(.47,.15,.52)),
            ("Front control panel",(1.69,-1.65,.64),(1.45,.15,.52)),
            ("Left case wall",(-2.33,.13,.58),(.14,3.48,.73)),
            ("Right case wall",(2.33,.13,.58),(.14,3.48,.73)),
        ):
            panels.append(shape(label,location,size,charcoal,.041))
        for panel in panels:
            panel.hide_render = black
        for x in (1.37,1.66,1.96):
            tube("Control button",(x,-1.81,.60),(x,-1.72,.60),.061,metal).hide_render = black
        shape("Display glass",(1.53,-1.75,.825),(1.28,.028,.154),poly,.027).hide_render = black
        for i in range(5):
            display = shape("Standby display segment",(1.06+i*.153,-1.769,.825),(.106,.01,.017),blue,.005)
            display.hide_render = black

        tray = joint("Straight sliding tray",(-.49,0,.59))
        annulus("Tray horseshoe support",.97,1.38,-.093,-.013,charcoal).parent = tray
        ring = annulus("Circular disc nest",1.202,1.295,-.013,.017,metal)
        ring.parent = tray
        shape("Drawer fascia",(0,-1.48,.043),(2.74,.17,.29),metal,.037).parent = tray
        surface,phase = spectrum_material()
        pressed = disc("Pressed 120 mm music disc",(-.49,0,.619),surface,
                       material("Blue-gray printed side",(.077,.143,.23),.19,.46),poly)
        pressed.rotation_euler.x = pi
        for i in range(4):
            annulus("Label-side registration ring",.38+i*.15,.39+i*.15,-.026,-.025,poly).parent = pressed
        phase.outputs[0].default_value = .46
        tube("Spindle seat",(-.49,0,.43),(-.49,0,.608),.228,metal)
        tube("Centering spindle",(-.49,0,.607),(-.49,0,.643),.149,silver)
        clamp = tube("Magnetic clamp",(-.49,0,.643),(-.49,0,.728),.26,charcoal)
        pickup = joint("Optical pickup sled",(.02,0,.37))
        shape("Optical block",(0,0,0),(.39,.39,.16),silver,.037).parent = pickup
        tube("Objective lens",(0,0,.083),(0,0,.117),.11,poly).parent = pickup
        source = tube("Illustrative infrared path",(0,0,.116),(0,0,.233),.024,red)
        source.parent = pickup
        for y in (-.35,.35):
            tube("Pickup guide shaft",(-.11,y,.35),(1.09,y,.35),.032,silver)
        if name == "pickup":
            for ch in tray.children:
                ch.hide_render = True
            source.hide_render = False

        def pose(t):
            p = t/duration
            if name == "load":
                motion = smooth((p-.13)/.54)
                tray.location.y = -2.77*(1-motion)
                pressed.location.y = tray.location.y
                clamp.location.z = .235*(1-smooth((p-.71)/.18))+.6855
                body.hide_render = p > .67
                source.hide_render = True
                aim(camera,(4.0,-7.1,5.2),(-.25,-1.06+.65*motion,.47),6.9-.91*motion)
                scene["tray_y"] = tray.location.y
            else:
                pickup.location.x = -.49 + INNER+(OUTER-INNER)*smooth((p-.25)/.68)
                pressed.rotation_euler.z = t*3.1
                aim(camera,(3.22,-6.4,.95),(-.12,-.12,.51),3.9-.36*smooth(p))
            scene["pickup_radius"] = pickup.location.x+.49
            scene["disc_angle"] = pressed.rotation_euler.z
        return pose

    def return_stage():
        # Strong and weak reflected power are qualitative here. Pit depth is enlarged.
        slot_surface("Section through one recorded track",.24,PITS,silver,gold,.38,depth=.12)
        shape("Substrate behind the optical cut",(0,.65,-.29),(7.14,.39,.56),poly,.041)
        lens = tube("Objective lens",(0,0,-.95),(0,0,-.83),.28,silver)
        incident_land = line("Incident light toward land",[(0,0,-.84),(0,0,0)],.019,red)
        incident_pit = line("Incident light toward pit",[(0,0,-.84),(0,0,.12)],.019,red)
        branch = line("Return from land",[(0,0,0),(0,-.12,-.83)],.018,blue)
        other = line("Return from pit",[(0,0,.12),(0,-.12,-.83)],.018,white)
        meter = shape("Relative reflected light",(0,1.07,.12),(.7,.07,.11),gold,.018)
        def pose(t):
            p = t/duration
            x = -2.99+5.21*smooth((p-.10)/.82)
            start,end = min(PITS,key=lambda bounds: min(abs(x-e) for e in bounds))
            edge = min((start,end),key=lambda e: abs(x-e))
            nearest = abs(x-edge)
            inside = any(a < x < b for a,b in PITS)
            split = nearest < .145
            sign = 1 if edge == start else -1
            land_x,pit_x = ((edge-.071*sign,edge+.071*sign) if split else (x,x))
            strength = (.43 if inside else .98)-(.25 if inside else .79)*(1-smooth(nearest/.20))
            lens.location.x = x
            for incident,returning,surface_x,height,hidden in (
                (incident_land,branch,land_x,0,inside and not split),
                (incident_pit,other,pit_x,.12,not inside and not split),
            ):
                update_line(incident,[(x,.06,-.83),(surface_x,.05,height)])
                update_line(returning,[(surface_x,.05,height),(x,-.11,-.83)])
                incident.hide_render = returning.hide_render = hidden
            meter.location.x = x
            meter.scale.x = strength
            aim(camera,(.75,-5.8,1.19),(0,.04,-.31),7.75-.32*smooth(p))
            scene["return_power"] = strength
            scene["reflection_x"] = x
        return pose

    def speed_stage():
        mount = disc("Spindle-centered disc",(0,0,.22),silver,silver,poly)
        mount.rotation_euler.x = pi
        lo,hi = .51,1.12
        for radius,mat in ((lo,blue),(hi,gold)):
            track = [(radius*cos(tau*i/120),radius*sin(tau*i/120),.265) for i in range(121)]
            line("Track at fixed radius",track,.014,mat)
        spoke = line("Disc angular reference",[(.21,0,-.054),(1.16,0,-.054)],.017,white)
        spoke.parent = mount
        mark = tube("Pickup position",(0,0,.285),(0,0,.33),.054,gold)
        for radius in (lo,hi):
            line("Radial distance from center",[(0,0,.272),(radius,0,.272)],.008,white)
        def pose(t):
            p = t/duration
            transition = min(1,max(0,(p-.41)/.23))
            radius = lo+(hi-lo)*transition
            mark.location.x = radius
            fully_inner = duration*.41
            time_in_transition = min(duration*.23,max(0,t-fully_inner))
            # Integrate omega = v/r over the linear radius change.
            from math import log1p
            slope = (hi-lo)/(duration*.23)
            angle = 1.61*(min(t,fully_inner)/lo+log1p(slope*time_in_transition/lo)/slope
                          +max(0,t-duration*.64)/hi)
            mount.rotation_euler.z = -angle
            aim(camera,(.56,-3.8,6.1),(0,.08,.22),3.86-.31*smooth(p))
            scene["pickup_radius"] = radius
            scene["angular_speed"] = 1.61/radius
            scene["linear_speed"] = 1.61
        return pose

    def speaker_stage():
        surface,phase = spectrum_material()
        cd = disc("Disc gleam in the room",(-1.36,.18,.48),surface,silver,poly)
        phase.outputs[0].default_value = .58
        speaker = joint("Loudspeaker",(1.23,.26,.22))
        shape("Speaker cabinet",(0,0,.81),(1.56,1.08,1.62),charcoal,.113).parent = speaker
        cone_rim = tube("Speaker mounting frame",(0,-.641,.77),(0,-.544,.77),.527,metal)
        cone_rim.parent = speaker
        cone = joint("Moving speaker diaphragm",(0,-.64,.77))
        cone.parent = speaker
        for i in range(22):
            r = .105+.387*i/22
            offset = .139*(1-r/.50)
            ring = annulus("Paper cone ring",max(.011,r-.014),r+.013,offset,offset+.018,metal)
            ring.rotation_euler.x = pi/2
            ring.parent = cone
        membrane = tube("Dust cap",(0,-.187,0),(0,-.090,0),.112,silver)
        membrane.parent = cone
        wave_points = [(-2.63+5.26*i/95,.05,1.91) for i in range(96)]
        waveform = line("Illustrative audio waveform",wave_points,.011,gold)
        dots = [tube("One sampled amplitude",(x,y,z-.011),(x,y,z+.011),.024,white)
                for x,y,z in wave_points[::6]]
        def pose(t):
            p = t/duration
            cd.rotation_euler = (.37+.14*sin(t*.43),-.41+.11*cos(t*.51),-.20)
            phase.outputs[0].default_value = .37+.40*sin(t*.58)
            v = .052*smooth(p*1.7)*sin(tau*2.5*t)
            if name == "coda":
                v = 0
                for onset, length, midi in CODA_NOTES:
                    age = t-onset
                    if 0 <= age < length:
                        envelope = smooth(age/.08)*smooth((length-age)/.18)
                        v += .084*envelope*sin(tau*(2+(midi-60)/8)*age)
            cone.location.y = -.64+v
            waveform.hide_render = name == "coda"
            pts = [(x,y,z+.23*sin(x*4-t*4)*(.66+.30*sin(x*2+t))*smooth(p*2))
                   for x,y,z in wave_points]
            update_line(waveform,pts)
            for dot,(x,y,z) in zip(dots,pts[::6],strict=True):
                dot.location.z = z-1.91
                dot.hide_render = name == "coda" or p>.83
            aim(camera,(2.10-.73*smooth(p),-5.0,3.14),(-.07,.11,.92),5.66-.31*smooth(p))
            scene["speaker_displacement"] = v
            scene["coda_sound"] = float(any(onset <= t < onset+length
                                            for onset,length,_ in CODA_NOTES))
        return pose

    builders = {
        "window": window_stage, "spiral": spiral_stage, "interference": interference_stage,
        "spectrum": spectrum_stage, "along": track_stage, "load": player_stage,
        "pickup": player_stage, "return": return_stage, "timing": track_stage,
        "speed": speed_stage, "samples": speaker_stage, "coda": speaker_stage,
    }
    update = builders[name]()

    def pose(t):
        scene["progress"] = t
        scene["shot_name"] = name
        update(t)
    return scene, pose


def render():
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene,pose = build(args.shot,count)
    verify = globals().get("check_mechanics")
    if verify and verify(scene, pose, count, lambda _: {"progress": scene["progress"]},
                         model=lambda _: None):
        return

    target = args.directory/f"shot-{args.shot}"
    target.mkdir(parents=True,exist_ok=True)
    scene.render.resolution_percentage = 42 if args.preview else 100
    # Episode quality settings are applied by the shared Blender bootstrap.
    step = 5 if args.preview else 1
    for frame in range(0, count, step):
        path = target/f"{frame:05d}.jpg"
        if not path.exists():
            pose(frame/30)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render()
