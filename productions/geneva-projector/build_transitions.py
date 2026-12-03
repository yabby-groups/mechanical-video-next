"""Bind the transition revision to the original narration and source research."""
import json
from copy import deepcopy
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_text())


edit = load('edit.json')
timeline = load('timeline.json')
mechanics = load('mechanics-plan.json')
edit['output'] = '放映机为什么要让胶片停一下-转场修复版.mp4'
edit['timeline'] = 'timeline-transitions.json'
timeline['creative']['decision'] += '。切点延续同一主动盘角度和观察机位，沿抽出送片层的动作看见槽轮。'
scene = 'scene_transitions.py'
kinematics = 'transition_motion.py'
for index, shot in enumerate(edit['shots']):
    if index == 0:
        continue
    slot = timeline['plan']['shots'][index]
    start, end = slot['start_frame'], slot['end_frame']
    words = '\n'.join(row['text'] for row in timeline['plan']['narration']
                      if start <= row['start_frame'] < end)
    previous = shot_signature(HERE, dict(shot, source_start_frame=0), index, words)
    shot['scene'] = scene
    shot['scene_inputs'] += ['scene.py', kinematics]
    key = shot_signature(HERE, dict(shot, source_start_frame=0), index, words)
    entry = deepcopy(mechanics['shots'][previous])
    if shot['id'] == 'parts':
        entry['basis'] = '分层拆解用于定位片齿轮、槽轮和白销。沿用开场的停歇状态，再暂停输入用于观察。'
    else:
        action = next(row for row in timeline['plan']['actions'] if row['id'] == shot['id'])
        action['source'] = {'path': scene, 'sha256': filehash(HERE / scene)}
        action['curve'] = '延续相邻镜头的主动盘角度。槽轮角度与胶片位移由同一驱动相位计算。'
        if shot['id'] == 'lock':
            entry['relations']['linkage']['source_events'] = [
                {'ranges': {'active': [0, 0]}, 'hold_frames': 2}
            ]
    mechanics['shots'][key] = entry

writejson(HERE / 'edit-transitions.json', edit)
writejson(HERE / 'timeline-transitions.json', timeline)
writejson(HERE / 'mechanics-plan.json', mechanics)
