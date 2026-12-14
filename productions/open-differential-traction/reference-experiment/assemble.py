"""Assemble short V2 / experimental comparisons from already rendered frames."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / 'work/reference-experiment-revision'
V2 = ROOT / 'output/open-differential-traction/一只轮子拼命转，车怎么还不走-V2.mp4'
OUTPUT = ROOT / 'output/reference-experiment/differential-road-revision-ab.mp4'

parts = []
for mode, start in [('corner', 36), ('brake', 79)]:
    for version in ('v2', 'revision'):
        out = WORK / f'{mode}-{version}.mp4'
        parts.append(out)
        if version == 'v2':
            inputs = ['-ss', str(start), '-i', str(V2), '-vf', 'scale=1280:720,fps=15']
        else:
            inputs = ['-framerate', '15', '-i', str(WORK / mode / 'frame-%04d.png'),
                      '-ss', str(start), '-i', str(V2), '-map', '0:v', '-map', '1:a']
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *inputs, '-t', '4',
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(out)], check=True)

manifest = WORK / 'concat.txt'
manifest.write_text(''.join(f"file '{p.as_posix()}'\n" for p in parts))
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0',
                '-i', str(manifest), '-c', 'copy', str(OUTPUT)], check=True)
