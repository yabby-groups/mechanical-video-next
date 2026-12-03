"""Play the scored demonstration on copies of the existing action."""
import argparse
import json
from math import exp
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from performance import CUT, FPS, KEYS, NOTES, PEDAL_DOWN, PEDAL_UP

piano = runpy.run_path(str(Path(__file__).with_name('scene.py')))
bpy = piano['bpy']
move, segment, block, group, pipe = (
    piano[name] for name in ('move', 'segment', 'block', 'group', 'pipe')
)
Z = piano['STRING_HEIGHT']


def build(index):
    scene, _, _ = piano['build'](0 if index == 0 else 3)
    camera = scene.camera
    if index == 0:
        repeated = scene.objects['Repeated white key']

        def pose(time):
            travel = move(time, 0., 2.1)
            piano['camera'](camera, (-.8-1.9*travel, 0, 4.1+.20*travel),
                            (-.85, -.95, .54+.34*travel), 17-6.3*travel)

        def measure(graph):
            return {'key_height': repeated.evaluated_get(graph).matrix_world.translation.z}

        return scene, pose, measure

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    finishes = piano['surfaces']()
    finishes['steel'] = piano['material']('Phrase strings', (.18,.24,.31), .24, .43)
    finishes['mark'] = piano['material']('Phrase vibration', (.015,.43,.64), .06, .45, glow=.22)
    parts = []
    for column, midi in enumerate(KEYS):
        y = (column-2)*.61
        part = piano['create_action'](f'Phrase action {midi}', (0, y, 0), finishes)
        key_face = next(obj for obj in part['key'].children if obj.name.startswith('White key face'))
        key_face.scale.y = 1.54
        part['pulse'].hide_render = True
        part['trace'].location.y = .215
        part['trace'].data.bevel_depth = .028
        if midi in (60, 62, 65):
            block('Black key', (-2.85,.30,.68), (.91,.26,.15), finishes['black'], part['root'], edge=.021)
        parts.append(part)
    lift = group('Common damper lift witness', (-1.46, 0, .83))
    block('Common damper lift rail', (0,0,0), (.26,3.16,.11), finishes['bronze'], lift)
    pipe('Damper lift input', [(0,-1.48,-2.05),(0,-1.48,0)], .047, finishes['bronze'], lift)
    center = (-.77, 0, 1.68)
    piano['product_stage'](scene, 'inspection', center, 2.1, floor=-1.1)
    camera = bpy.data.objects.new('Phrase observation', bpy.data.cameras.new('Phrase observation'))
    scene.collection.objects.link(camera)
    camera.data.type = 'ORTHO'
    scene.camera = camera

    def pose(time):
        frame = time*FPS + CUT
        travel = move(frame, CUT, 100)
        piano['camera'](camera, (-.94+.22*travel, 0, 1.54+.22*travel),
                        (-.60+.22*travel, -1, .71-.09*travel), 8.65-.4*travel)
        pedal = move(frame, *PEDAL_DOWN)*(1-move(frame, *PEDAL_UP))
        lift.location.z = .83 + .31*pedal
        for midi, part in zip(KEYS, parts, strict=True):
            strikes = [strike for pitch, strike, *_ in NOTES if midi == pitch]
            key, angle, withdrawn = 0., 0., 0.
            for strike in strikes:
                repeated = strike == NOTES[0][1]
                follows_partial_release = strike == NOTES[1][1]
                release_frame = strike+5 if repeated else strike+7
                pressed = segment(frame, ((strike-3,.39 if follows_partial_release else 0.),
                    (strike-1,.88),(strike,1.),(strike+2,1.),(release_frame,.39 if repeated else 0.)))
                if frame >= strike-3:
                    key = pressed
                    angle = segment(frame, ((strike-3,.085 if follows_partial_release else 0.),
                        (strike-1,.158),(strike,piano['STRIKE_ANGLE']),(strike+2,.115),
                        (release_frame,.085 if repeated else 0.)))
                    withdrawn = 1. if strike-1 <= frame < strike+4 else 0.
            damping = max(key, pedal)
            piano['pose_action'](part, 'opening', 0.)
            part['key'].rotation_euler.y = -.204*key
            part['hammer'].rotation_euler.y = angle
            part['head'].rotation_euler.y = -angle
            part['wippen'].rotation_euler.y = .253*key
            roll_x, roll_z = piano['shifted'](piano['rotate'](piano['KNUCKLE'], angle), piano['HAMMER'])
            jack_x, jack_z = piano['shifted'](piano['rotate'](part['jack_pivot'], .253*key),
                                              part['wippen_origin'])
            part['jack'].rotation_euler.y = piano['atan2'](roll_x-jack_x, roll_z-.168-jack_z) - .253*key + .46*withdrawn
            part['repetition'].rotation_euler.y = -.25*key + .084*float(midi == 60 and 108 <= frame <= 111)
            part['damper'].location.z = Z+.113+.31*damping
            played = [strike for strike in strikes if strike <= frame]
            energy = exp(-(frame-played[-1])/80) if played else 0.
            part['pulse'].hide_render = not any(strike <= frame < strike+2 for strike in strikes)
            trace = part['trace']
            trace.hide_render = damping*energy < .07
            for i, point in enumerate(trace.data.splines[0].points):
                f = i/30
                point.co.z = Z + .19*damping*energy*piano['sin'](f*piano['pi'])*piano['sin'](
                    f*3*piano['tau'] - frame*.83 + midi)

    def measure(graph):
        return {'hammer_height': parts[0]['head'].evaluated_get(graph).matrix_world.translation.z}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build(args.shot)
    pose(0.)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _: None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True, parents=True)
    # This score needs all attack frames even at preview resolution.
    for frame in range(count):
        destination = folder / f'{frame:05}.jpg'
        if destination.exists():
            continue
        pose(frame / FPS)
        scene.render.filepath = str(destination)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
