"""Apply local camera edits to the DT350 experiment using detected music accents."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from encode import frames, picture_filter
from music import digest, save


EDITS = {
    '08 Guide splines': (40, 'Use the recurring low-frequency bar accent after the springs have separated.'),
    '10 Hub side seating': (56, 'Reveal the seat on the next strong bar accent while the spring is still moving.'),
    '11 Freehub side seating': (62, 'Choose the later of the two nearest frames to allow the left ring to seat.'),
    '12 Carrier slides on': (68, 'Stay on the right ring through seating and cut on the buildup accent as axial travel begins.'),
    '17 Locked in drive': (88, 'Use the measured bass and broadband accent in the encoded soundtrack.'),
    '22 Rear wheel running': (112, 'Use the detected bass attack after the cassette has seated.'),
}

RETIMED = {'07 Conical spring', '08 Guide splines', '09 Axial stack', '10 Hub side seating',
           '12 Carrier slides on'}


def prepare(base, output):
    original_path = base/'visual-timeline.json'
    original = json.loads(original_path.read_text())
    audited = json.loads((output/'audit-v1.json').read_text())
    if audited['sha256'] != digest(base/'final-1080p.mp4'):
        raise ValueError('The V1 audit refers to a different MP4')
    if audited['timeline_sha256'] != digest(original_path):
        raise ValueError('The V1 audit refers to a different timeline')
    timeline = deepcopy(original)
    fps = timeline['fps']
    beats = {row['beat']:row['music_time'] for row in timeline['events'] if row['type']=='Beat Event'}
    decisions = []
    for shot in timeline['shots']:
        if shot['name'] not in EDITS:
            continue
        beat, reason = EDITS[shot['name']]
        old = next(row for row in audited['actual_cuts'] if row['frame'] == shot['frame'])
        targets = [row for row in audited['accents'] if row['kind'] == 'strong_pulse'
                   and abs(row['time']-beats[beat]) <= .12]
        if not targets:
            raise ValueError(f'No measured strong accent near the editorial cue for {shot["name"]}')
        target = min(targets,key=lambda row:abs(row['time']-beats[beat]))
        stamp = target['time']
        # Round half a frame forward to preserve the outgoing mechanical action.
        new_frame = int(stamp*fps+.50000001)
        plan = next(row for row in timeline['events'] if
                    row['type']=='Cut Event' and row['object']==shot['name'])
        plan.update(frame=new_frame, start_frame=new_frame, end_frame=new_frame,
                    music_time=stamp, start_time=stamp, end_time=stamp,
                    beat=beat, reason=reason)
        decisions.append(dict(name=shot['name'], old_frame=shot['frame'], new_frame=new_frame,
                              target=target, v1_actual_time=old['time'], reason=reason))
        shot.update(time=stamp, frame=new_frame)

    reveal = next(row for row in timeline['events'] if row['object']=='Cutaway housing')
    cut = next(row for row in timeline['events'] if row['object']=='10 Hub side seating')
    for name in ('frame','start_frame','end_frame','music_time','start_time','end_time','beat','reason'):
        reveal[name] = cut[name]

    for shot, old, end in zip(timeline['shots'], original['shots'],
                              [row['frame'] for row in timeline['shots'][1:]]+[timeline['frames']], strict=True):
        shot['end_frame'] = end
        if shot['frame'] >= end:
            raise ValueError('Invalid local edit boundaries')
        if shot['name'] not in RETIMED:
            shot['camera_frame'] = old['frame']
            shot['camera_end_frame'] = old['end_frame']

    def path_signature(shot):
        return (shot['name'], shot.get('camera_frame',shot['frame']),
                shot.get('camera_end_frame',shot['end_frame']))

    def frame_signatures(data):
        return [path_signature(shot) for shot in data['shots']
                for _ in range(shot['frame'],shot['end_frame'])]

    changed = [frame for frame,(a,b) in enumerate(zip(frame_signatures(original),
                                                      frame_signatures(timeline),strict=True)) if a != b]
    assert timeline['tracks'] == original['tracks'] and timeline['frames'] == original['frames']
    timeline['events'].sort(key=lambda row: row['music_time'])
    save(output/'visual-timeline.json',timeline)
    save(output/'polish-edits.json',dict(cuts=decisions, rendered_frames=changed,
                                      v1_sha256=audited['sha256']))
    print(len(changed), 'frames require rendering')


def compose(base, output):
    timeline = json.loads((output/'visual-timeline.json').read_text())
    edits = json.loads((output/'polish-edits.json').read_text())
    source = base/'final-1080p.mp4'
    if digest(source) != edits['v1_sha256']:
        raise ValueError('The V1 MP4 changed since audit')
    changed = set(edits['rendered_frames'])
    composite = output/'assembled-frames'
    composite.mkdir(exist_ok=True)
    for index in range(timeline['frames']):
        name = f'{index:05}.jpg'
        origin = (output if index in changed else base)/'final'/name
        link = composite/name
        if link.exists():
            if not link.samefile(origin):
                raise ValueError(f'Existing composite frame differs from its intended source: {link}')
        else:
            os.link(origin,link)
    temporary = output/'final-1080p-v2.part.mp4'
    target = output/'final-1080p-v2.mp4'
    subprocess.run([
        'ffmpeg','-v','error','-xerror','-y',*frames(composite,timeline['fps']),'-i',str(source),
        '-map','0:v:0','-map','1:a:0','-vf',picture_filter(timeline),'-c:v','libx264',
        '-crf','15','-preset','fast','-color_primaries','bt709','-color_trc','bt709',
        '-colorspace','bt709','-color_range','tv','-c:a','copy','-movflags','+faststart',
        str(temporary),
    ],check=True)
    temporary.replace(target)
    print(target)


def comparison_video(base, output):
    original = base/'final-1080p.mp4'
    revised = output/'final-1080p-v2.mp4'
    edit = json.loads((output/'polish-edits.json').read_text())
    if digest(original) != edit['v1_sha256']:
        raise ValueError('Unexpected source for A/B')
    windows = [(min(row['old_frame'],row['new_frame'])-18,
                max(row['old_frame'],row['new_frame'])+23, row['name'])
               for row in edit['cuts']]
    preserved = {'18 Overrun from above', '20 Full housing', '21 Cassette slides home'}
    decisions = json.loads((output/'audit-v1.json').read_text())['actual_cuts']
    for row in decisions:
        name = row['plan']['object'] if row['plan'] else None
        if name in preserved:
            windows.append((row['frame']-18,row['frame']+23,name))
    windows.sort()
    font = '/System/Library/Fonts/HelveticaNeue.ttc'
    with TemporaryDirectory(dir=output,prefix='comparison-') as scratch:
        directory = Path(scratch)
        inputs = []
        for index,(first,last,_) in enumerate(windows):
            start = first/30
            duration = (last-first)/30
            path = directory/f'take-{index:02}.mp4'
            inputs.append(path)
            graph = (
                f"[0:v]scale=960:540,drawtext=fontfile={font}:text='V1  |  {start:.2f} s':"
                "x=32:y=h-48:fontcolor=white:fontsize=23:box=1:boxcolor=black@0.65[left];"
                f"[1:v]scale=960:540,drawtext=fontfile={font}:text='V2  |  {start:.2f} s':"
                "x=32:y=h-48:fontcolor=white:fontsize=23:box=1:boxcolor=black@0.65[right];"
                "[left][right]hstack=shortest=1[v]"
            )
            subprocess.run([
                'ffmpeg','-v','error','-y','-ss',str(start),'-i',str(original),
                '-ss',str(start),'-i',str(revised),'-filter_complex',graph,
                '-map','[v]','-map','0:a:0','-t',str(duration),
                '-af',f'afade=t=in:d=0.02,afade=t=out:st={duration-.04}:d=0.04',
                '-c:v','libx264','-crf','17','-c:a','aac','-b:a','192k',str(path),
            ],check=True)
        # Concat picture and PCM timestamps together, then encode once for an
        # uninterrupted output clock across the separate review windows.
        graph = ''.join(f'[{i}:v][{i}:a]' for i in range(len(inputs)))
        graph += f'concat=n={len(inputs)}:v=1:a=1[v][a]'
        target = output/'beat-polish-ab.mp4'
        temporary = output/'beat-polish-ab.part.mp4'
        subprocess.run([
            'ffmpeg','-v','error','-y',*[arg for path in inputs for arg in ('-i',str(path))],
            '-filter_complex',graph,'-map','[v]','-map','[a]',
            '-c:v','libx264','-crf','17','-c:a','aac','-b:a','192k',
            '-movflags','+faststart',str(temporary),
        ],check=True)
        temporary.replace(target)
    save(output/'ab-windows.json',dict(v1_sha256=digest(original),v2_sha256=digest(revised),
         ab_sha256=digest(target),source_windows=[dict(first=first,end=last,shot=name)
         for first,last,name in windows],fps=30,single_audio_track='V1 AAC decoded and trimmed by interval'))
    print(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('mode',choices=('prepare','compose','ab'))
    args=parser.parse_args()
    if args.mode == 'prepare':
        prepare(args.base,args.output)
    elif args.mode == 'compose':
        compose(args.base,args.output)
    else:
        comparison_video(args.base,args.output)


if __name__ == '__main__':
    main()
