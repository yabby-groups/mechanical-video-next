"""Run the experiment through the existing production lock and Blender runner."""
import argparse
from pathlib import Path

from mechanical_video_next.blender_runtime import run_blender
from mechanical_video_next.workflow import lock

ROOT = Path(__file__).resolve().parents[2]

parser = argparse.ArgumentParser()
parser.add_argument('arguments', nargs=argparse.REMAINDER)
args = parser.parse_args()
with lock(ROOT/'work/production.lock', wait=True):
    receipt = run_blender(['--factory-startup', '--python-exit-code', '1', '--python',
                           Path(__file__).with_name('scene.py').resolve(), '--', *args.arguments],
                          name='music-freehub', timeout=7200, engine='BLENDER_EEVEE')
print(receipt['report'])
