"""Measure the original pneumatic cycle and the independent bore comparison."""
from pathlib import Path
import runpy

from episode_mechanics import require_range

baseline = runpy.run_path(Path(__file__).resolve().parents[1] / 'floor-pump/mechanics_review.py')


def bore(scene, graph):
    narrow = scene.objects['Narrow piston']
    wide = scene.objects['Wide piston']
    narrow_arrow = scene.objects['Narrow force shaft']
    wide_arrow = scene.objects['Wide force shaft']
    area_ratio = (wide.dimensions.x / narrow.dimensions.x) ** 2
    require_range('The wide piston has the reviewed area ratio', area_ratio, 2.249, 2.251)
    require_range('Pressure force arrows follow the area ratio',
                  wide_arrow.dimensions.z / narrow_arrow.dimensions.z, 2.249, 2.251)
    for label, shaft in (('Narrow', narrow_arrow), ('Wide', wide_arrow)):
        tip = scene.objects[label + ' force tip']
        tip_bounds = [v.co for v in tip.data.vertices]
        assert max(v.xy.length for v in tip_bounds if v.z > 0) < .0001, 'Resistance points up'
        assert tip.location.z > shaft.dimensions.z, 'Arrow tip is above the shaft'

    def sample(graph):
        left_z = narrow.evaluated_get(graph).matrix_world.translation.z
        right_z = wide.evaluated_get(graph).matrix_world.translation.z
        require_range('Pistons sweep equal stroke lengths', left_z - right_z, -.0001, .0001)
        require_range('Pistons remain inside the barrels', left_z, 2.059, 4.511)
        return {'piston_z': left_z, 'area_ratio': area_ratio}

    return sample


RELATIONS = {**baseline['RELATIONS'], 'bore': bore}
