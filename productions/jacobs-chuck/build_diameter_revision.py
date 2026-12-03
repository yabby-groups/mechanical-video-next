"""Bind the revised drill change while retaining the original timeline and narration."""
from copy import deepcopy
import json
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
SCENE = 'scene_diameter_revision.py'


def load(name):
    return json.loads((HERE / name).read_text())


def main():
    edit = load('edit.json')
    timeline = load('timeline.json')
    mechanics = load('mechanics-plan.json')
    index = next(i for i, shot in enumerate(edit['shots']) if shot['id'] == 'diameters')
    shot = edit['shots'][index]
    slot = timeline['plan']['shots'][index]
    start, end = slot['start_frame'], slot['end_frame']
    words = '\n'.join(row['text'] for row in timeline['plan']['narration']
                      if start <= row['start_frame'] < end)
    previous = shot_signature(HERE, dict(shot, source_start_frame=0), index, words)
    shot['scene'] = SCENE
    signature = shot_signature(HERE, dict(shot, source_start_frame=0), index, words)
    mechanics['shots'][signature] = deepcopy(mechanics['shots'][previous])

    action = next(row for row in timeline['plan']['actions'] if row['id'] == 'diameters')
    action['source'] = {'path': SCENE, 'sha256': filehash(HERE / SCENE)}
    action['curve'] = '三爪张开，粗钻头沿主轴退出，细钻头沿同一主轴插入，三爪继续合拢。'
    pacing = timeline['pacing']['diameters']
    pacing['camera_reason'] = '正视比较粗细钻柄的中心。换钻时短暂转到斜侧视角，看到实际拔插。'
    timeline['creative']['decision'] += ' 粗细钻柄用同机位正面对照，换钻时转到斜侧看出入。'
    edit['timeline'] = 'timeline-diameter-revision.json'
    edit['output'] = '三个夹爪怎么把钻头夹在正中心-换钻镜头优化版.mp4'
    writejson(HERE / 'edit-diameter-revision.json', edit)
    writejson(HERE / edit['timeline'], timeline)
    writejson(HERE / 'mechanics-plan.json', mechanics)


if __name__ == '__main__':
    main()
