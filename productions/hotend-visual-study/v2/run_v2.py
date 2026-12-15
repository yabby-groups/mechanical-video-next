"""Run the V2 scene under the shared Blender production lock."""
import fcntl
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parents[3]
with (root/'work/production.lock').open('w') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender','-b','-t','4',
                    '--python',str(Path(__file__).with_name('scene_v2.py')),'--',*sys.argv[1:]],cwd=root,check=True)
