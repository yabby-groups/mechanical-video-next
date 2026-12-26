"""Independent observers. Read evaluated geometry, without importing the animation functions."""
from math import radians


def dial(scene,graph):
    index=scene.objects['Index triangle']
    handle=scene.objects['Scale rotation']
    def sample(graph):
        turn=handle.evaluated_get(graph).rotation_euler.x
        marker=index.evaluated_get(graph)
        if marker.hide_render or abs(marker.rotation_euler.x)>1e-6:
            raise ValueError('The pointer must be stationary and visible')
        return {'setting':3+turn/radians(53)}
    return sample


def seat(scene,graph):
    carrier=scene.objects['Stem carriage']
    rubber=scene.objects['Black EPDM poppet']
    fixed=scene.objects['Valve seat']
    spring=scene.objects['Valve return spring']
    flange=scene.objects['Spindle collar']
    axis=scene.objects['Valve pin']
    # Coaxial, local millimetres. The seat and the nose are separate surfaces.
    face=max(v.co.x for v in fixed.data.vertices)
    sealing=min(v.co.x for v in rubber.data.vertices)
    stop=min(v.co.x for v in flange.data.vertices)
    end=spring.data.splines[0].points[-1].co.x
    def sample(graph):
        a=carrier.evaluated_get(graph)
        disc=rubber.evaluated_get(graph)
        pin=axis.evaluated_get(graph)
        wire=spring.evaluated_get(graph)
        gap=a.location.x+disc.location.x+sealing-face-fixed.evaluated_get(graph).location.x
        length=wire.scale.x*end
        clearance=length/4.2-2*wire.data.bevel_depth
        spring_error=abs(wire.location.x+length-(a.location.x+stop))
        if not .61<=gap<=3.81 or spring_error>.01 or clearance<=.04:
            raise ValueError(f'Valve travel/return seat/coil clearance: {gap}, {spring_error}, {clearance}')
        if (pin.matrix_world.translation-disc.matrix_world.translation).length>.00001:
            raise ValueError('Poppet and spindle lost their common carriage')
        return dict(gap=gap,spring_length=length,contact_error=spring_error,coil_clearance=clearance)
    return sample


def bulb(scene,graph):
    bellows=scene.objects['Corrugated capsule']
    cap=scene.objects['Bellows end cap']
    carriage=scene.objects['Stem carriage']
    thrust=scene.objects['Bellow thrust plate']
    overload=scene.objects['Overload safety spring']
    tip=max(v.co.x for v in cap.data.vertices)
    plate=max(v.co.x for v in thrust.data.vertices)
    def sample(graph):
        a=bellows.evaluated_get(graph)
        x=carriage.evaluated_get(graph).location.x
        free=overload.evaluated_get(graph)
        error=abs(free.location.x-x-plate)
        end=a.location.x+tip*a.scale.x
        if error>.002 or abs(end-x-88.74)>.002:
            raise ValueError('Sensor capsule, safety spring and plunger are disconnected')
        return dict(span=tip*a.scale.x,rod=x,plate_error=error)
    return sample


def cloth(scene,graph):
    curtain=scene.objects['Heavy curtain']
    orig=curtain.data.shape_keys.key_blocks['Gathered'].data[5].co.y
    closed=curtain.data.shape_keys.key_blocks['Across window'].data[5].co.y
    def sample(graph):
        cloth=curtain.evaluated_get(graph)
        p=curtain.data.shape_keys.key_blocks['Across window'].value
        edge=orig+(closed-orig)*p
        if not 0<=p<=1 or cloth.hide_render:raise ValueError('Missing curtain')
        return dict(pulled=p,edge_y=edge)
    return sample


def airway(scene,graph):
    air=scene.objects['Room air']
    dial=scene.objects['Scale rotation']
    def sample(graph):
        tracer=air.evaluated_get(graph)
        head=dial.evaluated_get(graph)
        return dict(outer_air=tracer.data.splines[0].points[0].co.z,
                    setting=head.rotation_euler.x/radians(53)+3)
    return sample


RELATIONS={'dial':dial,'seat':seat,'bulb':bulb,'cloth':cloth,'airway':airway}
