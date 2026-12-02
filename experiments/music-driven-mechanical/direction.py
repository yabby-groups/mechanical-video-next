"""Compile shot and motion choices against the measured soundtrack."""
import argparse
import json
from pathlib import Path

from music import save


def compile_timeline(beat_map, score):
    beats = beat_map['beats']
    fps = beat_map['fps']
    frames = round(beat_map['duration_seconds']*fps)

    def clock(mark):
        if 'beat' in mark:
            return beats[mark['beat']]['time'] + mark.get('offset', 0)
        return mark['time']

    shots, events, tracks = [], [], {}
    for shot in score['shots']:
        start = clock(shot['at'])
        shots.append(dict(shot, time=start, frame=round(start*fps)))
        if shots[-1]['frame']:
            events.append(dict(type='Cut Event', object=shot['name'], music_time=start,
                               beat=shot['at'].get('beat'), start_time=start, end_time=start,
                               frame=round(start*fps), reason=shot['reason']))
    for name, points in score['tracks'].items():
        tracks[name] = [[clock(mark), value] for mark, value in points]
        if any(b[0] <= a[0] for a, b in zip(tracks[name], tracks[name][1:])):
            raise ValueError(f'Unordered track {name}')
    for point in score['events']:
        time = clock(point['at'])
        events.append(dict(type=point['type'], object=point['object'],
                           music_time=time, frame=round(time*fps), beat=point['at'].get('beat'),
                           start_time=clock(point.get('start', point['at'])),
                           end_time=clock(point.get('end', point['at'])), reason=point['reason']))
    for beat in beats:
        events.append(dict(type='Beat Event', object='Soundtrack', music_time=beat['time'],
                           frame=beat['frame'], beat=beat['id'], start_time=beat['time'],
                           end_time=beat['time'], reason='Detected onset' if
                           beat['measured_onset'] is not None else 'Estimated grid position'))
    for shot, end in zip(shots, [s['frame'] for s in shots[1:]] + [frames]):
        shot['end_frame'] = end
        if end <= shot['frame']:
            raise ValueError('Empty or unordered shot')
    for event in events:
        for field in ('start', 'end'):
            event[field+'_frame'] = round(event[field+'_time']*fps)
        if not event['start_time'] <= event['music_time'] <= event['end_time']:
            raise ValueError(f'Unordered event {event}')
    labels = [dict(text=label['text'], first=round(clock(label['start'])*fps),
                   last=round(clock(label['end'])*fps)-1) for label in score.get('labels', [])]
    return dict(fps=fps, frames=frames, wav_sha256=beat_map['wav_sha256'], labels=labels,
                shots=shots, tracks=tracks, events=sorted(events, key=lambda item: item['music_time']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('beat_map', type=Path)
    parser.add_argument('score', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    save(args.output, compile_timeline(json.loads(args.beat_map.read_text()),
                                    json.loads(args.score.read_text())))


if __name__ == '__main__':
    main()
