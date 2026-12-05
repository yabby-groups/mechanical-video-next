"""Local picture revisions using the original toilet and sewer models."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
base = runpy.run_path(str(HERE / 'scene.py'))
london = runpy.run_path(str(HERE / 'scene_london.py'))

bpy = base['bpy']
camera, ease, interpolate, Route, pipe, traces = (
    base[name] for name in ('camera', 'ease', 'interpolate', 'Route', 'pipe', 'traces')
)


def flush(shot, spec):
    scene, original_pose = base['build'](shot, spec)

    def pose(t):
        # Bring the first handle movement forward and converge on the original
        # clock before the low-water and refill events.
        original_pose(t + .46 * (1 - ease(t, .94, 2.70)))

    return scene, pose


def interceptor(shot, spec):
    scene, original_pose = london['build'](shot, spec)
    colors = bpy.data.materials
    # One illustrative local branch links the city scale to the generic house.
    branch = Route([(-.20, 1.53, .15), (-.20, 1.20, .10), (-.20, .82, .08),
                    (-.20, .42, -.02), (-.20, .18, -.22), (-.20, -.14, -.31)])
    line = pipe('Highlighted local sewer', [branch(i / 24) for i in range(25)],
                .13, colors['water'], None)
    pulse = traces('Local sewer joins interceptor', branch, 7, .073, colors['water pale'])

    def pose(t):
        original_pose(t)
        follow = ease(t, spec['duration'] - 3.05, spec['duration'] - .52)
        line.hide_render = follow < .12
        pulse(t * .65, gain=follow)
        if follow:
            camera(scene.camera, (.65 - .85 * follow, .10, .09 + .55 * follow),
                   (.65 - .90 * follow, -12, 2.87 + 2.1 * follow),
                   13.1 - 7.60 * follow)

    return scene, pose


def refill(shot, spec):
    scene, original_pose = base['build'](shot, spec)
    colors = bpy.data.materials
    # Project the teaching route just in front of the cut plane so it stays
    # visible through the cutaway tank and valve. Only its color is schematic.
    hose = Route([(.58, -.14, 2.76), (.58, -.14, 3.12), (.68, -.14, 3.23),
                  (.74, -.14, 3.13)])
    overflow = Route([(.74, -.14, 3.13), (.74, -.14, 2.10), (.59, -.14, 1.93),
                      (.23, -.14, 1.76), (-.17, -.14, 1.57), (-.76, -.14, 1.21)])
    hose_line = pipe('Refill hose highlight', [hose(i / 22) for i in range(23)],
                     .042, colors['water'], None)
    overflow_line = pipe('Overflow route highlight', [overflow(i / 30) for i in range(31)],
                         .039, colors['water'], None)
    hose_flow = traces('Water through the refill hose', hose, 5, .047, colors['water pale'])
    overflow_flow = traces('Water through the overflow to the bowl', overflow, 13,
                           .048, colors['water pale'])

    def pose(t):
        original_pose(t)
        close = ease(t, 2.72, 4.12) - ease(t, 6.03, 8.83)
        show_hose = 3.43 <= t < 8.95
        show_overflow = 5.21 <= t < 9.28
        hose_line.hide_render = not show_hose
        overflow_line.hide_render = not show_overflow
        hose_flow(t * 1.05, gain=float(show_hose))
        overflow_flow(t * .68, gain=float(show_overflow))
        if close:
            camera(scene.camera, (-.24 + .98 * close, 0, 1.86 + .94 * close),
                   (-.80 + .62 * close, -10, 1.10 - .62 * close),
                   7.1 - 4.14 * close)

    return scene, pose


def closing(shot, spec):
    scene, original_pose = base['build'](shot, spec)
    refill_at = spec['speech'][1] + .48
    beats = [0, 2.05, 2.90, 6.83, 7.83, refill_at, spec['duration']]
    source = [0, .64, 1.49, 3.35, 4.35, refill_at, spec['duration']]

    def pose(t):
        index = min(len(beats) - 2, base['bisect_right'](beats, t) - 1)
        fraction = (t - beats[index]) / (beats[index + 1] - beats[index])
        original_pose(interpolate(source[index], source[index + 1], fraction))

    return scene, pose


def build(shot, spec):
    return {'flush': flush, 'london': interceptor, 'refill': refill,
            'return': closing}[spec['id']](shot, spec)


if __name__ == '__main__':
    scene_globals = base['main'].__globals__
    scene_globals['build'] = build
    if 'check_mechanics' in globals():
        scene_globals['check_mechanics'] = globals()['check_mechanics']
    base['main']()
