"""Show the two drill bits entering and leaving the same spindle axis."""
from pathlib import Path
import runpy

source = runpy.run_path(str(Path(__file__).with_name('scene.py')))
build_original = source['build']
ease = source['ease']
observe = source['observe']


def build(index):
    scene, pose_original, measure = build_original(index)
    thick = scene.objects['Larger drill']
    thin = scene.objects['Smaller drill']

    def pose(seconds):
        pose_original(seconds)
        # Keep the two end views identical so the viewer can compare the axis.
        side_view = ease(seconds, 2.65, 3.36) * (1 - ease(seconds, 5.40, 6.50))
        if side_view:
            observe(scene.camera, (0, 0, -2.18 + .32 * side_view),
                    (0, -.001 - 2.3 * side_view, -1), 11.25 + .85 * side_view, 50,
                    screen=(.52, .57 + .08 * side_view))

        # The thick bit leaves the opening before the thin bit comes into view.
        thick.location.z = 7.8 * ease(seconds, 3.34, 4.25)
        thin.location.z = 7.8 * (1 - ease(seconds, 4.66, 5.51))
        for drill, hidden in ((thick, seconds >= 4.25), (thin, seconds < 4.66)):
            drill.hide_render = hidden
            for mesh in drill.children:
                mesh.hide_render = hidden

    return scene, pose, measure


if __name__ == '__main__':
    main = source['main']
    main.__globals__['build'] = build
    if 'check_mechanics' in globals():
        main.__globals__['check_mechanics'] = check_mechanics
    main()
