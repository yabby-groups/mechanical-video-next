"""Encode the actual image sequence against the conformed music clock."""
import argparse
import json
from pathlib import Path
import subprocess

from music import digest


def picture_filter(timeline):
    filters = ['scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',
               'format=yuv420p', 'setsar=1']
    for label in timeline.get('labels', []):
        filters.append(
            "drawtext=fontfile='/System/Library/Fonts/HelveticaNeue.ttc':"
            f"text='{label['text']}':fontsize=h/34:fontcolor=0xd4e4f1:"
            f"x=w-tw-w*.055:y=h-th-h*.095:enable='between(n,{label['first']},{label['last']})'"
        )
    return ','.join(filters)


def frames(directory, fps):
    return ['-framerate', str(fps), '-start_number', '0', '-i', str(directory/'%05d.jpg')]


def encode(directory, tier, timeline):
    source_frames = directory/tier
    count = timeline['frames']
    if missing := [index for index in range(count) if not (source_frames/f'{index:05}.jpg').is_file()]:
        raise ValueError(f'Missing {len(missing)} frames. First missing frame is {missing[0]}')
    wav = directory/'extended-music.wav'
    if digest(wav) != timeline['wav_sha256']:
        raise ValueError('The WAV differs from the timeline-bound audio')
    basename = 'full-workprint' if tier == 'preview' else 'final-1080p'
    temporary = directory/f'{basename}.part.mp4'
    target = directory/f'{basename}.mp4'
    command = ['ffmpeg', '-v', 'error', '-y', *frames(source_frames, timeline['fps']),
               '-i', str(wav), '-map', '0:v:0', '-map', '1:a:0',
               '-vf', picture_filter(timeline), '-c:v', 'libx264', '-crf', '15' if tier=='final' else '18',
               '-preset', 'fast', '-color_primaries', 'bt709', '-color_trc', 'bt709',
               '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k',
               '-movflags', '+faststart', str(temporary)]
    subprocess.run(command, check=True)
    temporary.replace(target)
    return target



def excerpt(directory, timeline, start, end):
    """Make a highlight from the actual encoded master using frame bounds."""
    fps = timeline['fps']
    if not 0 <= start < end <= timeline['frames']:
        raise ValueError('Highlight bounds must be inside the final render')
    length = (end-start)/fps
    fade_start = max(0, length-.12)
    source = directory/'final-1080p.mp4'
    temporary = directory/'highlight.part.mp4'
    target = directory/'highlight.mp4'
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', '-ss', str(start/fps), '-i', str(source),
        '-t', str(length), '-map', '0:v:0', '-map', '0:a:0',
        '-af', f'afade=t=out:st={fade_start}:d=0.12', '-c:v', 'libx264', '-crf', '16',
        '-preset', 'fast', '-c:a', 'aac', '-b:a', '256k',
        '-movflags', '+faststart', str(temporary),
    ], check=True)
    temporary.replace(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('tier', choices=('preview','final','highlight'))
    parser.add_argument('--frames', type=int, nargs=2, metavar=('START', 'END'))
    args = parser.parse_args()
    timeline = json.loads((args.directory/'visual-timeline.json').read_text())
    if args.tier == 'highlight':
        if not args.frames:
            parser.error('highlight requires --frames START END')
        print(excerpt(args.directory, timeline, *args.frames))
    else:
        print(encode(args.directory, args.tier, timeline))


if __name__ == '__main__':
    main()
