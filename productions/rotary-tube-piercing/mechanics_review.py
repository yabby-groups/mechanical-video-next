"""Read the evaluated axial section and bite geometry from the finished scene."""
from bisect import bisect_left
from math import hypot

from mathutils import Vector


def roll_pass(scene, graph):
    stock = scene.objects['Moving billet with an observation cut']
    plug = scene.objects['Piercing plug held at a fixed axial location']
    rolls = [scene.objects[f'Skew roll {sign:+}'] for sign in (-1,1)]

    def radii(obj, graph, skip=1):
        rings = {}
        vertices = obj.evaluated_get(graph).data.vertices
        for index in range(0,len(vertices),skip):
            x,y,z = vertices[index].co
            rings.setdefault(round(x,5),[]).append(hypot(y,z))
        return {x:(min(r),max(r)) for x,r in rings.items()}

    def at_barrel(table, keys, x, column):
        index = bisect_left(keys,x)
        if index == 0:
            return table[keys[0]][column]
        if index == len(keys):
            return table[keys[-1]][column]
        a,b = keys[index-1:index+1]
        return table[a][column]+(table[b][column]-table[a][column])*(x-a)/(b-a)

    tip_profile = radii(plug,graph)
    plug_keys = sorted(tip_profile)
    tip = plug_keys[0]
    throat = rolls[0].location.y*-1 - max(r for _,r in radii(rolls[0],graph).values())
    previous = None

    def sample(graph):
        nonlocal previous
        section = radii(stock,graph,skip=13)
        keys = sorted(section)
        front = keys[-1]
        abscissae = sorted(set(keys+plug_keys))
        clearances = [at_barrel(section,keys,x,0)-at_barrel(tip_profile,plug_keys,x,1)
                      for x in abscissae if max(tip,keys[0])<=x<=min(front,plug_keys[-1])]
        bore = min(clearances,default=.01)
        touch = throat-at_barrel(section,keys,0,1) if keys[0]<0<front else 0.
        evaluated_tip = tip + plug.evaluated_get(graph).location.x
        feed_sign = min((roll.evaluated_get(graph).matrix_world.to_quaternion()
                         @ Vector((1,0,0))).cross(Vector((0,-sign,0))).x
                        for roll, sign in zip(rolls,(-1,1)))
        if (bore < -.018 or abs(touch)>.015 or abs(evaluated_tip-tip)>.0001
                or feed_sign <= .10 or previous is not None and front < previous-.0001):
            raise ValueError(f'Piercing geometry: front={front}, tip={evaluated_tip}, '
                             f'bore clearance={bore}, bite={touch}, feed vector={feed_sign}')
        previous = front
        return dict(front=front,tip=evaluated_tip,contact=touch,bore=bore,feed_sign=feed_sign)
    return sample


RELATIONS = {'pass':roll_pass}
