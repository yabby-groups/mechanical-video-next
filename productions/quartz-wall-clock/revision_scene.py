"""Two localized clock animation revisions using the original evaluated geometry."""
import argparse
import json
from math import floor, tau
from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
base = runpy.run_path(str(HERE/'scene.py'))
setup, palette, camera = (base[key] for key in ('setup', 'palette', 'camera'))
clock_angle, ease = (base[key] for key in ('clock_angle', 'ease'))


def see_the_rotor(shot):
    scene, cam = setup(1)
    finishes = palette()
    original_pose = base['gears'](finishes, cam, True, shot['speech'])
    rotor = scene.objects['Rotor drive arbor']
    dial = scene.objects['Seconds arbor']
    base['block']('Rotor half-turn witness', (-.395, 0, .245), (.13, .11, .026),
                  finishes['white'], rotor, edge=.015)
    existing_angles = [scene.objects[name] for name in ('180°', '6°')]
    for label in existing_angles:
        label.hide_render = True
    base['text']('180°', -2.37, -.58, 1.08, .33, finishes['white'])
    base['text']('6°', 3.20, -.10, .58, .24, finishes['red'])

    def pose(seconds):
        original_pose(seconds)
        dial.rotation_euler.z -= tau/60  # Preserve the dial position after the first visible tick.
        if seconds < shot['board']:
            camera(cam, (.31,.43,.2), (.06,-.12,1), 9.10)
        else:
            camera(cam, (-2.31,-.37,.25), (.13,-.18,1), 4.28)
    return scene, pose


def compare_seconds(shot):
    scene, cam = setup(8)
    finishes = palette()
    finishes['blue'] = base['material']('High contrast sweep indicator',
                                      (.022,.14,.50), .12, .37, .08)
    first = base['sweep'](finishes, cam, [shot['start']-.3])
    camera(cam, (0,.19,0), (0,-.06,1), 9.90)
    return scene, first


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True, choices=(1, 8))
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    shot = json.loads((HERE/'revision-clock.json').read_text())[str(args.shot)]
    scene, pose = (see_the_rotor if args.shot == 1 else compare_seconds)(shot)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(
            scene, pose, count, lambda _: {}, model=lambda _: None):
        return
    if args.preview:
        scene.render.resolution_percentage = 38
        scene.eevee.taa_render_samples = 3
    directory = args.directory/f'shot-{args.shot}'
    directory.mkdir(parents=True, exist_ok=True)
    states = {}
    for frame in range(0, count, 5 if args.preview else 1):
        seconds = frame/30
        if args.shot == 1:
            state = (round(clock_angle(seconds),6), seconds >= shot['board'],
                     (seconds+.16)%1 > .19)
        else:
            state = min(24, floor(max(0, seconds-shot['start'])*8+.0001))
        path = directory/f'{frame:05d}.jpg'
        if not path.exists():
            if state in states:
                path.hardlink_to(states[state])
            else:
                pose(seconds)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        states[state] = path


if __name__ == '__main__':
    main()
