"""One tracked plate, a wave model and a section through the turntable drive."""
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from creative_study_stage import aim, ball, joint, line, material, ramp, render, shape, stretch, studio, tube

POSITIONS = [(.0,.0),(.40,.1),(-.36,-.31),(.82,-.44),(-.85,.62),(.36,.92),(-.89,-.61),(.9,.55)]
HOT = [(.82,.5),(-.83,-.62),(.47,-.83),(-.61,.7)]


def exposure(x, y):
    return max(0, max(1-((x-hx)**2+(y-hy)**2)/.32 for hx,hy in HOT))


def wave_scene(duration):
    scene, camera = studio("Counterpropagating waves", (.052,.14,.18))
    panel = material("Wave study slate",(.035,.067,.088))
    grid = material("Grid",(.16,.25,.29))
    first = material("Incident component",(.04,.72,.96),emission=1.4)
    second = material("Reflected component",(1,.4,.07),emission=1.4)
    total = material("Wave sum",(.8,1,.76),emission=1.2)
    crest = material("Antinode guide",(.98,.58,.08),emission=.85)
    node = material("Node guide",(.035,.73,.79),emission=.85)
    shape("Field slate",(0,.37,2.28),(7.4,.2,4.9),panel,.08)
    xs = [-3 + 6*i/120 for i in range(121)]
    waveforms = []
    for z, mat in ((3.6,first),(2.47,second),(1.24,total)):
        line("Reference axis",[(-3.3,0,z),(3.3,0,z)],.010,grid)
        curve = line("Displacement field",[(x,-.15,z) for x in xs],.024,mat)
        waveforms.append((z,curve))
    for x in (-2.5,-1.5,-.5,.5,1.5,2.5):
        tube("Fixed nodes",(x,.0,.7),(x,.0,4.11),.011,grid,8)
    tube("Antinode at x=0",(0,.02,.70),(0,.02,4.11),.014,crest,12)
    tube("Node at x=.5",(.5,-.02,.70),(.5,-.02,4.11),.014,node,12)

    def pose(t):
        scene["progress"] = t
        phase = t*(3.25 if duration > 6 else 5.25)
        for index, (elevation, obj) in enumerate(waveforms):
            for x, point in zip(xs,obj.data.splines[0].points,strict=True):
                a, b = .36*cos(pi*x-phase), .36*cos(pi*x+phase)
                height = (a,b,a+b)[index]
                point.co = (x,-.15,elevation+height,1)
        aim(camera,(.12,-9,2.52),(0,0,2.37),8.0)

    return scene, pose


def plate_scene(index, duration):
    scene, camera = studio("The same plate inside an oven", (.06,.12,.16))
    metal = material("Brushed enamel",(.40,.50,.56), .24, .36)
    trim = material("Graphite appliance",(.047,.067,.086),.31)
    cavity = material("Microwave cavity",(.18,.28,.33),.45,.32)
    dish = material("Ivory ceramic",(.78,.79,.70),.05,.23)
    glass = material("Smoky oven glass plate",(.17,.42,.50),.20,.24)
    controller = material("Display",(.17,.85,.63),emission=1.6)
    warm = material("Local hot field",(.67,.19,.061),emission=.54)
    cool = material("Cool food marker",(.18,.49,.62),roughness=.60)
    steaming = material("Warm food marker",(.97,.56,.19),roughness=.60)
    counter = material("Kitchen counter",(.24,.27,.26),roughness=.59)
    shelf = shape("Worktop",(0,.22,.21),(10,6,.30),counter,.10)
    parent = joint("Glass turntable spindle",(-.43,-.09,1.10))
    base = tube("Turntable glass",(0,0,-.03),(0,0,.034),1.37,glass,72)
    base.parent = parent
    plate = tube("Ceramic plate",(0,0,.095),(0,0,.17),1.21,dish,72)
    plate.parent = parent
    bpy = sys.modules["bpy"]
    bpy.ops.mesh.primitive_torus_add(major_radius=1.126,minor_radius=.043,major_segments=72,minor_segments=12,
                                     location=(0,0,.199))
    rim = bpy.context.object
    rim.name = "Raised ceramic rim"
    rim.data.materials.append(dish)
    rim.parent = parent
    oven_parts = []
    for name, position, size, mat in [
        ("Oven base",(0,.24,.67),(4.9,3.56,.52),metal),
        ("Metal cavity rear",(-.42,1.49,1.95),(3.66,.15,2.18),cavity),
        ("Left wall",(-2.26,.16,1.91),(.33,3.1,2.17),metal),
        ("Right wall and controls",(1.88,.14,1.93),(1.08,3.13,2.16),trim),
        ("Appliance top",(0,.15,3.03),(4.89,3.19,.25),metal),
        ("Clock display",(1.86,-1.45,2.52),(.73,.064,.30),controller),
        ("Door parked open left",(-2.95,-1.73,1.88),(.12,1.55,2.16),trim),
    ]:
        oven_parts.append(shape(name,position,size,mat,.07))
    for z in (1.4,1.70,2.0):
        oven_parts.append(tube("Control dial",(1.88,-1.55,z),(1.88,-1.4,z),.15,metal))
    foods = []
    for i,(x,y) in enumerate(POSITIONS):
        mat = material("Portion "+str(i+1),(.45,.34,.19),roughness=.55)
        foods.append(shape("Food portion", (x,y,.283),(.24,.24,.24),mat,.049))
        foods[-1].parent = parent
    pin_colors = [material("Center reference",(.024,.43,.57),emission=.7),
                  material("Outer reference",(.79,.20,.024),emission=.7)]
    pins = [ball("Tracked portion marker",(x,y,.423),(.058,.058,.019),pin_colors[n])
            for n,(x,y) in enumerate((POSITIONS[0],POSITIONS[3]))]
    for pin in pins:
        pin.parent = parent
    areas = [ball("Example stronger region",(-.43+x,-.09+y,1.371),(.23,.19,.028),warm) for x,y in HOT]
    paths = []
    for (x,y), mat in zip((POSITIONS[1], POSITIONS[3]), pin_colors, strict=True):
        radius, start = hypot(x,y), atan2(y,x)
        paths.append(line("Travel around the spindle", [
            (-.43+radius*cos(start+tau*n/96),-.09+radius*sin(start+tau*n/96),1.319)
            for n in range(97)
        ], .024, mat))
    turn_samples = []
    for x,y in POSITIONS:
        total = 0.
        history = [total]
        for n in range(1,121):
            angle = tau*n/120
            total += exposure(x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle))/120
            history.append(total)
        turn_samples.append(history)
    motor = tube("Gear motor",(-.43,-.09,.78),(-.43,-.09,.959),.24,trim)
    spindle = tube("Drive coupler",(-.43,-.09,.96),(-.43,-.09,1.096),.071,controller)
    rollers = []
    for n in range(3):
        a = tau*n/3
        center = (-.43+cos(a),-.09+sin(a),1.017)
        rollers.append(tube("Support roller",center,(center[0]+.09*cos(a),center[1]+.09*sin(a),1.017),.066,trim))
    magnetron = shape("Magnetron casing",(-.30,1.1,2.73),(1.39,.55,.39),trim)
    arrows = [line("Representative reflection path",[(-.3,1.11,2.62),(-1.98,-.7,1.7),(1.27,-.3,2.31),
                  (-.92,1.3,1.53)],.024*size, pin_colors[0]) for size in (1,)]
    fan = joint("Mode stirrer",(-.43,.28,2.72))
    for a in (0,pi/2):
        blade = shape("Mode stirrer vane",(0,0,0),(1.57,.17,.048),metal)
        blade.rotation_euler.z = a
        blade.parent = fan
    fan_blades = list(fan.children)
    slice_parts = []
    for layer in range(5):
        shade = tuple(w+(c-w)*layer/4 for w,c in zip((.96,.37,.12),(.22,.58,.72)))
        mat = material("Section temperature layer "+str(layer+1),shade)
        slice_parts.append(shape("Food slice layer",(0,0,2.03-layer*.17),(2.97,1.21,.169),mat,.043))
    spoon = joint("Serving spoon",(.37,-.32,0))
    ball("Spoon bowl",(0,0,1.54),(.25,.42,.074),metal).parent = spoon
    shape("Spoon handle",(0,-.51,1.55),(.106,.88,.044),metal,.021).parent = spoon
    steam_material = material("Steam in light",(.48,.58,.58),emission=.13)
    steam = [line("Warm vapor",[(.21*sin(i+k*.52),.02*i,1.57+k*.057) for k in range(9)],
                  .014,steam_material) for i in range(4)]

    def pose(t):
        scene["progress"] = t
        p = t/duration
        turn = tau*p if index in (5,6) else tau*p*.25 if index == 8 else 0
        parent.rotation_euler.z = turn
        parent.location.y = -.09-.75*ramp(p,.30,.73) if index in (0,9) else -.09
        for i, (obj,(x,y)) in enumerate(zip(foods,POSITIONS,strict=True)):
            if index in (0,9):
                heat = .22 if i%3 else .87
                if index == 9:
                    heat += (.48-heat)*ramp(p,.30,.80)
            elif index in (5,6):
                heat = min(1, 2*turn_samples[i][round(p*120)])
            else:
                heat = exposure(x,y)*ramp(p,.02,.55)
            pigment = tuple(a+(b-a)*heat for a,b in zip((.31,.39,.41),(.92,.47,.12)))
            obj.active_material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*pigment,1)
        for obj in areas:
            obj.hide_render = index not in (1,4,5,6)
        is_top = index in (1,4,5,6)
        for obj in oven_parts:
            obj.hide_render = index in (7,9) or (is_top and obj != oven_parts[0])
        for obj in pins:
            obj.hide_render = index not in (5,6)
        for n, path in enumerate(paths):
            path.hide_render = index != 6 and not (index == 5 and n == 1)
            path.data.bevel_factor_end = max(.015,p)
        for obj in (magnetron,*arrows):
            obj.hide_render = index != 2
        for obj in arrows:
            obj.data.bevel_factor_end = ramp(p,.17,.76)
        for obj in (motor,spindle,*rollers,*fan_blades):
            obj.hide_render = index != 8
        fan.rotation_euler.z = 3*t
        for obj in slice_parts:
            obj.hide_render = index != 7
            obj.location.y = ramp(p,.30,.69)*(2.03-obj.location.z)*1.8
        for obj in (base,plate,rim,*foods):
            obj.hide_render = index == 7
        for i,obj in enumerate(steam):
            obj.hide_render = index not in (0,9)
            obj.location = (-.96+i*.31,parent.location.y-.40,.11*sin(t*3+i))
        for obj in spoon.children:
            obj.hide_render = index != 9
        spoon.rotation_euler.z = -.2+1.2*ramp(p,.29,.72)
        if is_top:
            aim(camera,(-.43,-.84,8.8),(-.43,-.1,1.1),4.25)
        elif index == 7:
            aim(camera,(3.1,-6.8,4.27),(0,.17,1.70),5.47)
        elif index == 9:
            aim(camera,(3.1,-6.8,4.8),(-.42,-.54,1.1),4.44)
        elif index == 8:
            oven_parts[4].hide_render = oven_parts[3].hide_render = True
            aim(camera,(5.2,-6.84,4.9),(-.24,.10,1.63),6.14)
        else:
            if index == 2:
                oven_parts[4].hide_render = True
            aim(camera,(5.55,-7.58,4.62),(-.12,0,1.77),6.74)

    return scene, pose


def build(index, frames):
    return wave_scene(frames/30) if index == 3 else plate_scene(index,frames/30)


if __name__ == "__main__":
    render(build)
