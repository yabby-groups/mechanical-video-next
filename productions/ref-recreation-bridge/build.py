"""Re-edit the project's existing original bridge film as a focused study."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
source = root / 'output/3d-print-bridging/3d-print-bridging-candidate.mp4'
target = root / 'output/ref-recreation-bridge/bridge-study.mp4'
# Whole sentences and their original picture/audio remain together.
segments = [(0, 8.55), (16.067, 40.367), (53.467, 63.86), (81.8, 85.786)]
filters = []
for i, (start, end) in enumerate(segments):
    filters += [f'[0:v]trim=start={start}:end={end},setpts=PTS-STARTPTS[v{i}]',
                f'[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{i}]']
filters.append(''.join(f'[v{i}][a{i}]' for i in range(len(segments))) +
               f'concat=n={len(segments)}:v=1:a=1[v][a]')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(source),
                '-filter_complex', ';'.join(filters), '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', '18', '-preset', 'fast', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(target)], check=True)
