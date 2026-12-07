"""Visual annotations for the audience-review cut of the scissor jack."""
import argparse
import json
from math import cos, sin, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene as original

BAR_MAGNIFICATION = 9
GUIDE_DEPTH = -1.03
BAR_HEIGHT = -.62


def marks_for_spacing(scene, blue, dim):
    """Display the change in pin spacing, with a common magnified scale."""
    rows = []
    old_guides = [obj for obj in scene.objects
                  if 'screw spacing' in obj.name or 'spacing tick' in obj.name]
    for prefix in ('Left', 'Right'):
        left = scene.objects[f'{prefix} left']
        right = scene.objects[f'{prefix} right']
        width = right.location.x - left.location.x
        center = (left.location.x + right.location.x) / 2
        length = original.LEAD * BAR_MAGNIFICATION
        start = center - length / 2
        end = start + length
        original.box(f'{prefix} travel baseline',
                     (center, GUIDE_DEPTH + .07, BAR_HEIGHT), (length, .05, .052), dim)
        for x in (start, end):
            original.box(f'{prefix} travel endpoint',
                         (x, GUIDE_DEPTH + .015, BAR_HEIGHT), (.040, .038, .21), dim)
        bar = original.box(f'{prefix} measured horizontal travel',
                           (start, GUIDE_DEPTH, BAR_HEIGHT), (1., .06, .126), blue)
        rows.append((left, right, width, start, bar))

    def update(_):
        for left, right, width, start, bar in rows:
            closure = width - (right.location.x - left.location.x)
            travel = closure * BAR_MAGNIFICATION
            bar.scale.x = max(.002, travel)
            bar.location.x = start + travel / 2
            bar.hide_render = travel < .005
        for obj in old_guides:
            obj.hide_render = True

    return update


def marks_for_drive(scene, cyan):
    rings = []
    for name, pin, radius, depth, first, last in (
        ('Collar', 'Left right', .161, -.49, 1.76, 4.04),
        ('Nut', 'Left left', .178, -.52, 4.04, 6.20),
    ):
        marker = original.tube_curve(
            f'{name} locator',
            [(radius * cos(i * tau / 48), 0, radius * sin(i * tau / 48))
             for i in range(49)],
            .022, cyan)
        rings.append((marker, scene.objects[pin], depth, first, last))

    def update(time):
        for marker, pin, depth, first, last in rings:
            marker.location = (pin.location.x, depth, pin.location.z)
            marker.hide_render = not first <= time < last

    return update


def mark_for_clearance(scene, amber):
    tire = scene.objects['Tire']
    marker = original.guide('Tire clearance', amber)
    ticks = [original.guide('Tire clearance tick', amber) for _ in range(2)]

    def update(time):
        gap = tire.location.z - .98
        x = tire.location.x + .05
        original.show_guide(marker, (x, .024), (x, gap - .012))
        for tick, level in zip(ticks, (.024, gap - .012), strict=True):
            original.show_guide(tick, (x - .11, level), (x + .11, level))
        for obj in (marker, *ticks):
            obj.location.y = -.33
            obj.hide_render = not .62 <= time < 2.90 or gap < .12

    return update


def build(spec):
    scene, apply_pose = original.build(spec)
    apply_pose(0.)
    cyan = original.guide_finish('Clear blue overlay', (.007, .47, 1.))
    if spec['id'] == 'compare':
        dim = original.guide_finish('Travel extent', (.23, .38, .52))
        update = marks_for_spacing(scene, cyan, dim)
    elif spec['id'] == 'drive':
        update = marks_for_drive(scene, cyan)
    else:
        amber = original.guide_finish('Clearance amber', (1., .54, .015))
        update = mark_for_clearance(scene, amber)

    def pose(time):
        apply_pose(time)
        update(time)

    return scene, pose


def frame_for_pose(frame, spec):
    first, last = (round(time * 30) for time in spec['motion'])
    if spec['id'] == 'drive' and frame < first:
        # Fixed geometry with three independently staged locator states.
        if frame >= 122:
            return 122
        if frame >= 53:
            return 53
        return 0
    return min(max(frame, first - 1), last + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    spec = json.loads((HERE / 'visual-clock.json').read_text())[str(args.shot)]
    scene, pose = build(spec)
    pose(0.)
    mechanics = globals().get('check_mechanics')
    if mechanics and mechanics(scene, pose, count, lambda _: {}, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    scene.eevee.taa_render_samples = 3 if args.preview else 8
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(parents=True, exist_ok=True)
    rendered = {}
    for frame in range(0, count, 4 if args.preview else 1):
        path = folder / f'{frame:05d}.jpg'
        state = frame_for_pose(frame, spec)
        if not path.exists():
            if state in rendered:
                path.hardlink_to(rendered[state])
            else:
                pose(state / 30)
                scene.render.filepath = str(path)
                original.bpy.ops.render.render(write_still=True)
        rendered[state] = path


if __name__ == '__main__':
    main()
