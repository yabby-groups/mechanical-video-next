"""Show rotation counts and the low-traction torque limit next to the outputs."""
from math import tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_reveal import authored, build as reveal_build


def build(shot):
    scene, pose, measure = reveal_build(shot)
    white, blue, amber, floor = (
        authored.bpy.data.materials[name] for name in ('white', 'blue', 'amber', 'floor'))
    carrier = scene.objects['Carrier motion']
    if shot == 6:
        # Bench counters pulse at every completed revolution of their own shaft.
        rows = []
        for x, tone, count in ((-5.52, blue, 0), (0, amber, 1), (5.52, white, 2)):
            yy = -2.26
            authored.block('Bench count track', (x,yy,-2.23), (2.5,.41,.085), floor, edge=.025)
            tabs = [authored.block('Completed revolution', (x + .73*(index-.5),yy,-2.15),
                                  (.60,.32,.06), tone, edge=.025) for index in range(max(1,count))]
            rows.append(tabs)

        def demonstrate(t):
            pose(t)
            rotations = [scene.objects['Left output'].rotation_euler.x, carrier.rotation_euler.x,
                         scene.objects['Right output'].rotation_euler.x]
            for tabs, radians in zip(rows, rotations, strict=True):
                for index, tile in enumerate(tabs):
                    tile.hide_render = radians + .0001 < (index+1)*tau

    else:
        meters = []
        for x, tone in ((-5.52, blue), (5.52, amber)):
            authored.block('Illustrative torque range', (x,-2.40,-2.14), (.21,2.20,.07), floor, edge=.03)
            marker = authored.block('Available torque illustration', (x,-2.40,-2.08), (.29,1,.07), tone, edge=.03)
            meters.append(marker)

        def demonstrate(t):
            pose(t)
            # Both illustrative bars shrink together. No absolute torque is assigned.
            fraction = .88 - .62*authored.ease(t, 4.7, 8.8)
            for marker in meters:
                marker.scale.y = 2.05*fraction
                marker.location.y = -3.45 + marker.scale.y/2

    return scene, demonstrate, measure


if __name__ == '__main__':
    authored.build = build
    if 'check_mechanics' in globals():
        authored.check_mechanics = check_mechanics
    authored.main()
