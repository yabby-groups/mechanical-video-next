"""Episode-specific camera and motion coverage for a Gates 38158 style tensioner.

The original, evidence-bounded accessory drive model is reused. The part is not
opened: spring geometry and force values are not documented for this instance.
"""
import argparse
import json
from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from observation_path import observation_path

base = runpy.run_path(str(ROOT / 'productions/belt-tensioner/scene.py'))


def build(shot=0, count=180):
    scene, action, measure = base['build']()
    camera = scene.camera
    roller = scene.objects['Free-running smooth roller']
    pivot = scene.objects['Fixed tensioner pivot']
    # Four authored observations of the same installation. The tensioner model
    # and belt remain in one coordinate system so every cut has a stable datum.
    views = {
      0: ((0.,(0,.35,.50),(.08,-.24,1),12.4,46,(.50,.55)),
          (12.,(0,.35,.50),(.08,-.24,1),12.4,46,(.50,.55))),
      1: ((0.,(.23,1.40,.45),(.10,-.36,1),8.1,48,(.52,.56)),
          (5.,(.23,1.40,.45),(.10,-.36,1),7.0,49,(.52,.56)),
          (12.,(.23,1.40,.45),(.10,-.36,1),7.0,49,(.52,.56))),
      2: ((0.,lambda: roller.matrix_world.translation,(.08,-.27,1),6.9,47,(.53,.57)),
          (5.,lambda: roller.matrix_world.translation,(.08,-.27,1),6.0,48,(.53,.57)),
          (12.,lambda: roller.matrix_world.translation,(.08,-.27,1),6.0,48,(.53,.57))),
      3: ((0.,(.18,1.72,.35),(.32,-.40,1),9.0,47,(.52,.56)),
          (6.,lambda: roller.matrix_world.translation,(.25,-.38,1),7.0,49,(.53,.57)),
          (12.,lambda: roller.matrix_world.translation,(.18,-.38,1),7.0,49,(.53,.57))),
    }
    camera_path = observation_path(camera, views[shot])
    # Each shot uses a different native interval of the tested 12-second
    # action. Scale the encoded timeline to this shot's real frame count.
    intervals = {0:(0.,12.), 1:(1.1,5.2), 2:(2.6,7.7), 3:(5.3,10.8)}
    start, end = intervals[shot]
    duration = max(1, count-1) / 30

    def pose(seconds):
        phase = max(0., min(1., seconds/duration))
        t = start + (end-start)*phase
        action(t)
        # Keep the local belt run against the smooth roller throughout the
        # qualitative push. The ends remain fixed at the two accessory hubs.
        center = roller.matrix_world.translation
        belt = scene.objects['Short belt run']
        for i in range(49):
            x = -3.25 + 6.73 * i / 48
            spread = ((x + 3.25) / (center.x + 3.25) if x <= center.x
                      else (3.48 - x) / (3.48 - center.x))
            y = .31 + (center.y - .63 - .31) * spread ** 2
            for j, (dy, z) in enumerate(((0, .46), (-.11, .46), (-.11, .83), (0, .83))):
                belt.data.vertices[4*i+j].co = (x, y+dy, z)
        belt.data.update()
        camera_path(t)
        scene.frame_set(round(seconds*30)+1)

    return scene, pose, measure


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--timing',type=Path,required=True)
    ap.add_argument('--directory',type=Path,required=True)
    ap.add_argument('--shot',type=int,required=True)
    ap.add_argument('--preview',action='store_true')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    count=json.loads(args.timing.read_text())[args.shot]
    scene,pose,measure=build(args.shot,count)
    pose(0)
    checker=globals().get('check_mechanics')
    if checker and checker(scene,pose,count,measure,model=lambda _:None): return
    scene.render.resolution_percentage=38 if args.preview else 100
    folder=args.directory/f'shot-{args.shot}'; folder.mkdir(parents=True,exist_ok=True)
    for i in range(0,count,5 if args.preview else 1):
        frame=folder/f'{i:05}.jpg'
        if frame.exists(): continue
        pose(i/30); scene.render.filepath=str(frame); bpy.ops.render.render(write_still=True)


if __name__=='__main__': main()
