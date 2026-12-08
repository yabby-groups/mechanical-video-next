"""Original cutaway and score model of a pinned-cylinder musical movement."""
from math import cos, exp, pi, sin, tau
from pathlib import Path
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import aim, area, joint, line, material, render, setup, shape, smooth, tube

# The same note events author the drum pin positions, release witnesses and foley.
MELODY = tuple((frame / 30, tooth) for frame, tooth in
               ((10, 0), (25, 2), (37, 4), (55, 3), (80, 1), (101, 0), (101, 4)))
FREQUENCIES = (523.251, 587.330, 659.255, 698.456, 783.991)
CASES = (
    (0, 0, MELODY, 1),
    (0, 0, ((5.6, 2),), .29),
    (0, 0, ((7.2, 0), (8.3, 4)), .35),
    (0, 0, MELODY, 1),
    (0, 0, MELODY, .72),
    (0, 0, MELODY, 1),
)
CENTER = 1.24
RADIUS = .64
RELEASE_ANGLE = .43
TOOTH_X = (-1.16, -.58, 0, .58, 1.16)
TOOTH_Y = -.292
TOOTH_Z = CENTER + RADIUS*cos(RELEASE_ANGLE) - .055


def gear(name, x, y, z, r, teeth, mat, parent=None, axis="X"):
    vertices = []
    for depth in (-.041, .041):
        for i in range(teeth*4):
            a = tau*i/(teeth*4)
            radius = r if i % 4 in (1, 2) else r*.86
            vertices.append((depth, radius*cos(a), radius*sin(a)))
    side_count = len(vertices)//2
    faces = [tuple(reversed(range(side_count))), tuple(range(side_count,side_count*2))]
    faces.extend((i, (i+1)%side_count, (i+1)%side_count+side_count, i+side_count)
                 for i in range(side_count))
    from stage import mesh
    obj = mesh(name, vertices, faces, mat)
    obj.parent = parent
    obj.location = (x,y,z)
    if axis == "Z":
        obj.rotation_euler.y = -pi/2
    return obj


def build(index, count):
    scene, camera = setup("Cylinder music box", (.28,.40,.46), .47)
    brass = material("Burnished brass", (.65,.325,.073), .72, .29)
    pin_mat = material("Copper pin", (.90,.43,.13), .44, .31)
    steel = material("Blue-grey spring steel", (.42,.63,.72), .63, .28)
    ring_metal = material("Blued machined metal", (.069,.18,.23), .58, .33)
    wood = material("Walnut case", (.23,.071,.039), .08, .38)
    felt = material("Deep green felt", (.027,.15,.11), roughness=.77)
    gold_line = material("Pale inlay", (.82,.51,.18), .48, .27)
    guide = material("Read head highlight", (.99,.48,.12), emission=1.7)
    stroke = material("Faint score rules", (.09,.23,.29), emission=.35)
    air = material("Governor airflow", (.25,.72,.9), emission=1.1)
    scene["shot_index"] = index
    area(scene,"Warm softbox",(-3,-4,7),(0,0,1),780,6,(1,.84,.63))
    area(scene,"Turquoise rim",(2,4,5),(0,0,1),950,4,(.58,.8,1))
    area(scene,"Contact fill",(0,-4,2),(0,0,1),210,3,(.82,.92,1))
    for label, x in (("Left", -2.08), ("Right", 2.08)):
        shape(f"{label} walnut wall",(x,0,.55),(.16,4.02,.70),wood,.048)
        shape(f"{label} brass inlay",(x,0,.91),(.038,3.88,.018),gold_line,.004)
    for label, y in (("Front", -1.96), ("Rear", 1.96)):
        shape(f"{label} walnut wall",(0,y,.55),(4.19,.16,.70),wood,.048)
        shape(f"{label} brass inlay",(0,y,.91),(4.08,.037,.018),gold_line,.003)
    shape("Walnut box base",(0,0,.16),(4.37,4.13,.30),wood,.09)
    shape("Felt lining",(0,0,.351),(4,3.72,.085),felt,.025)
    lid = joint("Lid hinge", (0,1.96,.90))
    for name, loc, dim, mat in [
        ("Solid walnut lid",(0,.04,1.94),(4.37,.17,3.96),wood),
        ("Lid inset",(0,-.056,1.94),(4.08,.045,3.67),felt),
        ("Lower border inlay",(0,-.09,.26),(3.92,.017,.025),gold_line),
        ("Upper border inlay",(0,-.09,3.62),(3.92,.017,.025),gold_line),
    ]:
        obj=shape(name,loc,dim,mat,.026)
        obj.parent=lid
    lid.rotation_euler.x = .38
    for x in (-1.36,1.36):
        shape("Pressed brass hinge",(x,1.89,.90),(.31,.24,.11),brass,.022)
    shape("Movement mounting plate",(0,-.05,.49),(3.52,3.08,.18),ring_metal,.055)
    for x in (-1.54,1.54):
        shape("Shaft bearing upright",(x,.01,.90),(.17,.61,.89),ring_metal,.025)
        tube("Mounting screw",(x,-1.26,.58),(x,-1.26,.66),.105,steel,24)
    rotor = joint("Cylinder spindle", (0, 0, CENTER))
    tube("Through axle",(-1.68,0,CENTER),(1.72,0,CENTER),.093,steel)
    drum=tube("Pinned cylinder",(-1.37,0,0),(1.37,0,0),.565,brass,80)
    drum.parent=rotor
    for x in (-1.38, 1.38):
        end=tube("Turned cylinder rim",(x-.03,0,0),(x+.03,0,0),.585,ring_metal,80)
        end.parent=rotor
    speed = tau/5.6 * CASES[index][3]
    events = CASES[index][2]
    render_at = {0:0, 1:0, 2:0, 3:6, 4:0, 5:(count-131)/30}
    delay = render_at[index]
    pins = []
    for i, (when, column) in enumerate(events):
        angle = RELEASE_ANGLE + speed*when
        start = (TOOTH_X[column], -.555*sin(angle), .555*cos(angle))
        tip = (TOOTH_X[column], -RADIUS*sin(angle), RADIUS*cos(angle))
        pin = tube(f"Melody pin {i:02}",start,tip,.044,pin_mat,12)
        pin.parent = rotor
        pins.append(pin)

    tines = []
    for i, x in enumerate(TOOTH_X):
        length = 1.38 - .113*i
        toe = shape(f"Spring comb tooth {i}",(0,length/2,0),(.22,length,.085),steel,.012)
        hinge = joint(f"Tooth {i} flex visualization", (x,TOOTH_Y-length,TOOTH_Z))
        toe.parent = hinge
        tines.append(hinge)
        shape("Bolted comb back", (x,TOOTH_Y-length-.085,TOOTH_Z-.018),(.56,.23,.16),ring_metal,.012)
        support_height=TOOTH_Z-.49
        shape("Comb bed",
              (x,TOOTH_Y-length-.09,.49+support_height/2),(.55,.32,support_height),ring_metal,.019)
    spring=tube("Spring housing", (1.69,.79,.57),(1.69,.79,1.065),.36,brass,48)
    big=gear("Cylinder drive gear",1.47,0,CENTER,.50,26,brass)
    small=gear("Governor train gear",1.47,.66,CENTER,.23,12,steel)
    next_gear=gear("Governor speed multiplying gear",1.63,1.09,CENTER,.24,16,brass)
    fly=joint("Air governor", (1.63,1.31,1.40))
    tube("Governor spindle", (0,0,-.21),(0,0,.20),.036,steel).parent=fly
    for side in (-1,1):
        blade=shape("Air governor blade",(side*.17,0,0),(.32,.135,.026),steel,.007)
        blade.rotation_euler.x = side*.27
        blade.parent=fly
    spring.name = "Closed winding spring drum"
    arrow = []
    if index==4:
        for height in (1.51,1.58):
            arrow.append(line("Schematic airflow",
                [(1.63+.42*cos(i*.12),1.31+.35*sin(i*.12),height) for i in range(43)],
                .014,air))

    cursor = None
    if index == 3:
        shape("Unwrapped cylinder score",(0,-2.98,.50),(3.32,1.80,.10),ring_metal,.06)
        for x in TOOTH_X:
            line("Score lane",[(x,-3.78,.56),(x,-2.18,.56)],.017,stroke)
        for when,column in events:
            x=TOOTH_X[column]
            y=-3.73+.43*when
            tube("Unwrapped note location",(x,y,.55),(x,y,.605),.083,pin_mat,24)
        cursor=line("Score playhead",[(-1.52,0,.592),(1.52,0,.592)],.022,guide)
    glow = material("Highlighted tooth", (.28,.85,.8), .34, .28, .35)
    views = (
        ((5,-8,6),(0,0,1.35),6.25),
        ((-1.5,-2.35,3.55),(0,-.29,1.89),2.08),
        ((1.15,-4.35,4.55),(0,-.66,1.64),3.95),
        ((0,-4.0,16),(0,-1.74,1.05),8.40),
        ((5.3,-.64,5.0),(1.40,.64,1.29),2.85),
        ((1.55,-5.4,5.15),(0,-.22,1.40),4.70),
    )
    eye, focus, width=views[index]
    scene["note_count"] = len(pins)
    scene["release_times"] = [delay+when for when,_ in events]

    def pose(time):
        fraction=time/max(count/30, 1/30)
        rotation=speed*min(max(0,time-delay), 4.25 if index in (0, 3, 5) else 11.8)
        rotor.rotation_euler.x=-rotation
        big.rotation_euler.x=-rotation
        small.rotation_euler.x=rotation*26/12
        next_gear.rotation_euler.x=-rotation*3.7
        fly.rotation_euler.z=rotation*13
        # The flex is deliberately enlarged. Ring-down starts at the shared release time.
        nearest=[99.0]*len(tines)
        for when, column in events:
            elapsed=time-delay-when
            if abs(elapsed)<abs(nearest[column]):
                nearest[column]=elapsed
        for i, (hinge, elapsed) in enumerate(zip(tines, nearest, strict=True)):
            bend = 0
            lead = .116/speed
            if -lead <= elapsed < 0:
                bend=.072*smooth((elapsed+lead)/lead)
            elif 0 <= elapsed < .32:
                bend=.051*exp(-13*elapsed)*cos(tau*(15+2*i)*elapsed)
            hinge.rotation_euler.x=bend
            hinge.children[0].data.materials[0]=glow if abs(elapsed)<.14 else steel
        if cursor:
            cursor.location.y=-3.73+.43*min(MELODY[-1][0],max(0,time-delay))
        for airflow in arrow:
            airflow.rotation_euler.z = 0
        camera_offset=Vector((.22,.36,.14))*smooth(fraction)
        if index==0:
            camera_offset += Vector((-.36,.4,.23))*smooth(time/3.8)
        aim(camera, Vector(eye)+camera_offset, focus, width)
        scene["progress"]=fraction
        scene["event_clock"]=time-delay
    return scene, pose


if __name__ == "__main__":
    render(build)
