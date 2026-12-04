"""Independent measurements on the rendered contact and playback assemblies."""
from math import sqrt

from episode_mechanics import require_range


def point(scene, graph, name):
    return scene.objects[name].evaluated_get(graph).matrix_world.translation


def groove(scene, graph):
    def sample(depsgraph):
        center = point(scene, depsgraph, 'Diamond contact sphere')
        wall_points = []
        for side, name in ((-1, 'Blue groove wall'), (1, 'Amber groove wall')):
            wall = scene.objects[name].evaluated_get(depsgraph)
            bottom, rim = (wall.matrix_world @ wall.data.vertices[index].co
                           for index in (200, 201))
            rise = rim.z - bottom.z
            run = rim.x - bottom.x
            require_range('45-degree wall', rise / run * side, .999, 1.001)
            distance = (center.z - bottom.z - side*(center.x - bottom.x)) / sqrt(2)
            require_range('Stylus tangency on both walls', distance, .219, .221)
            wall_points.append(bottom)
        require_range('Common section vertex', (wall_points[0] - wall_points[1]).length, 0, .001)
        dx = center.x
        dz = center.z - .10 - .22*sqrt(2)
        return {'dx': dx, 'dz': dz, 'left': (dx+dz)/sqrt(2), 'right': (dx-dz)/sqrt(2)}
    return sample


def pickup(scene, graph):
    pivot = point(scene, graph, 'Cantilever pivot')
    magnet_names = ('Moving magnet blue', 'Moving magnet amber')
    coil_names = ('Fixed coil blue', 'Fixed coil amber')
    resting_magnets = [point(scene, graph, name).copy() for name in magnet_names]
    radii = [(magnet-pivot).length for magnet in resting_magnets]
    coils = [point(scene, graph, name).copy() for name in coil_names]
    stylus_origin = point(scene, graph, 'Mounted diamond').copy()

    def sample(depsgraph):
        stylus = point(scene, depsgraph, 'Mounted diamond')
        for i, name in enumerate(magnet_names):
            magnet = point(scene, depsgraph, name)
            require_range('Magnet stays on cantilever pivot',
                          (magnet-pivot).length-radii[i], -.001, .001)
            require_range('Stationary coil',
                          (point(scene, depsgraph, coil_names[i])-coils[i]).length, 0, .001)
            shift = stylus - stylus_origin
            if shift.x * (magnet.x - resting_magnets[i].x) > .0003:
                raise ValueError('Magnetic end moves in the same direction as needle')
        return {'travel': (stylus-stylus_origin).length}
    return sample


def playback(scene, graph):
    def sample(depsgraph):
        needle = point(scene, depsgraph, 'Playing stylus')
        height = needle.z - .017
        require_range('Stylus is above or tangent to the record', height, .1385, .197)
        require_range('Stylus stays in the recorded band', needle.xy.length, .70, 1.66)
        return {'contact': int(height < .142)}
    return sample


RELATIONS = {'groove': groove, 'pickup': pickup, 'playback': playback}
