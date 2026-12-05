"""Check evaluated seconds arbors, both gear meshes and the clock motor poses."""
from math import floor, pi, tau

from episode_mechanics import require_range


def near(name, observed, expected, tolerance=.0001):
    require_range(name, observed, expected-tolerance, expected+tolerance)


def angle(obj, graph):
    return obj.evaluated_get(graph).rotation_euler.z


def tick(scene, graph):
    obj = scene.objects['Seconds arbor']
    initial = angle(obj, graph)

    def sample(depgraph):
        now = (scene.frame_current+scene.frame_subframe)/30
        cycle = now+.16
        current = angle(obj, depgraph)-initial
        displacement = -current/(tau/60)
        whole = floor(cycle+1e-7)
        if cycle % 1 > .141:
            near('Seconds hand holds the completed tick', displacement, whole)
        else:
            require_range('Seconds hand crosses one index', displacement, whole-1.00001, whole+1e-5)
        return {'dial': current}
    return sample


def train(scene, graph):
    driver = scene.objects['Rotor drive arbor']
    transfer = scene.objects['Transfer arbor']
    output = scene.objects['Seconds drive arbor']
    dial = scene.objects['Seconds arbor']
    for name, teeth in (('Input pinion',10), ('First driven wheel',60),
                        ('Second pinion',12), ('Output wheel',60)):
        wheel = scene.objects[name]
        profile = next(child for child in wheel.children if child.type=='MESH'
                       and child.name.endswith('tooth profile'))
        near(name+' tooth count', len(profile.data.vertices)/12, teeth)
    near('First gear pitch center distance', (transfer.location-driver.location).length, 2.10)
    near('Second gear pitch center distance', (output.location-transfer.location).length, 2.052)
    near('First pair shares its tooth plane', scene.objects['Input pinion'].location.z,
         scene.objects['First driven wheel'].location.z)
    near('Second pair shares its tooth plane', scene.objects['Second pinion'].location.z,
         scene.objects['Output wheel'].location.z)
    initial = angle(dial, graph)
    output_initial = angle(output, graph)
    check_tick = tick(scene, graph)

    def sample(depgraph):
        positions = [angle(obj,depgraph) for obj in (driver,transfer,output)]
        near('First external mesh reverses and reduces sixfold', positions[0], -6*positions[1])
        near('Second external mesh reverses and reduces fivefold', positions[1], -5*positions[2])
        near('Actual face repeats the output angle', angle(dial,depgraph)-initial,
             positions[2]-output_initial)
        check_tick(depgraph)
        return dict(zip(('rotor','transfer','dial'),positions,strict=True))
    return sample


def stepper(scene, graph):
    rotor = scene.objects['Permanent magnet rotor']
    pos = scene.objects['Coil polarity +']
    neg = scene.objects['Coil polarity −']
    previous = angle(rotor, graph)

    def sample(depgraph):
        nonlocal previous
        current = angle(rotor, depgraph)
        plus = not pos.evaluated_get(depgraph).hide_render
        minus = not neg.evaluated_get(depgraph).hide_render
        require_range('Rotor motion is in one direction', current-previous, -.30, .00001)
        near('Coil diagram never applies both polarities', int(plus and minus), 0)
        if not (plus or minus):
            near('Rotor settles from the powered axis to the parking axis', (current+.22)/pi,
                 round((current+.22)/pi), .22/pi+.0001)
        previous = current
        return {'rotor':current, 'polarity':int(plus)-int(minus)}
    return sample


def compare(scene, graph):
    step = scene.objects['Seconds arbor']
    sweep = scene.objects['Seconds arbor.001']

    def sample(depgraph):
        a = (.21-angle(step,depgraph))/(tau/60)
        b = (.21-angle(sweep,depgraph))/(tau/60)
        near('Step clock points to a whole tick', a, round(a))
        near('Sweep model advances in eighths', 8*b, round(8*b))
        require_range('Both dials measure the same elapsed interval', b-a, -.0001, .876)
        return {'dial':a,'sweep':b}
    return sample


RELATIONS = {'tick':tick,'train':train,'stepper':stepper,'compare':compare}
