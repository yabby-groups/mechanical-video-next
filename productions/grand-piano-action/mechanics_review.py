"""Observe world-space contacts and common inputs on the evaluated piano models."""
from episode_mechanics import position, require_range


def action(scene, graph):
    roots = [obj for obj in scene.objects if obj.name in ('Primary action','Support-disabled action')]

    def member(root, name):
        return next(obj for obj in root.children_recursive if obj.name.split('.')[0] == name)

    def coordinates(root):
        return {key: member(root, name) for key,name in (
            ('key','Key pivot'), ('crown','Hammer crown felt'), ('string','Unison piano string'),
            ('damper','Damper felt'), ('jack','Jack tip'), ('roller','Leather knuckle'),
        )}

    if not roots:
        key = scene.objects['Repeated white key']
        pedal = next(obj for obj in scene.objects if obj.name == 'Pedal pivot')
        return lambda graph: dict(key=position(key,graph).z, pedal=pedal.evaluated_get(graph).rotation_euler.y)
    primary = coordinates(roots[0])
    secondary = coordinates(roots[1]) if len(roots) == 2 else None

    def sample(graph):
        def read(parts):
            string = position(parts['string'], graph).z + parts['string'].data.splines[0].points[0].co.z
            return dict(
                key=parts['key'].evaluated_get(graph).rotation_euler.y,
                strike_gap=string-position(parts['crown'],graph,(0,0,.157)).z,
                damper_gap=position(parts['damper'],graph,(0,0,-.054)).z-string,
                jack_offset=position(parts['jack'],graph).x-position(parts['roller'],graph).x,
            )
        current = read(primary)
        require_range('Hammer crown stays below the reference string plane', current['strike_gap'], -.001, .8)
        require_range('Damper stays at or above the string', current['damper_gap'], .015, .34)
        if secondary is not None:
            other = read(secondary)
            require_range('Comparison has the same key input', current['key']-other['key'], -.0001,.0001)
            current['other_gap'] = other['strike_gap']
        return current

    return sample


RELATIONS = {'action': action}


def performance(scene, graph):
    rail = scene.objects['Common damper lift witness']
    parts = {}
    for pitch in (60, 64, 67):
        root = scene.objects[f'Phrase action {pitch}']
        members = {item.name.split('.')[0]: item for item in reversed(root.children_recursive)}
        parts[pitch] = tuple(members[name] for name in
                             ('Key pivot', 'Hammer crown felt', 'Unison piano string', 'Damper felt'))

    def sample(graph):
        result = {'rail': position(rail, graph).z - .83}
        for pitch, (key, crown, string, felt) in parts.items():
            plane = position(string, graph).z + string.data.splines[0].points[0].co.z
            depth = key.evaluated_get(graph).rotation_euler.y
            gap = plane - position(crown, graph, (0,0,.157)).z
            damper = position(felt, graph, (0,0,-.054)).z-plane
            require_range('Hammer stays below its reference string', gap, -.001, .8)
            require_range('Damper follows key or common lift', damper,
                          .018 + max(-depth/.204*.31, result['rail'])-.001,
                          .018 + max(-depth/.204*.31, result['rail'])+.001)
            result.update({f'key{pitch}': depth, f'strike{pitch}': gap, f'damper{pitch}': damper})
        return result

    return sample


RELATIONS['performance'] = performance
