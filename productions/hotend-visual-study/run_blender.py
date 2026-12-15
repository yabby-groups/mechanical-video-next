"""Serialize Blender with the project's production lock."""
import fcntl
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
with (root / 'work/production.lock').open('w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender', '-b', '-t', '4',
                    '--python', str(Path(__file__).with_name('scene.py')), '--', *sys.argv[1:]],
                   cwd=root, check=True)
