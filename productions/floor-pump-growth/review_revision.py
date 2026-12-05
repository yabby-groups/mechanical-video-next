"""Re-cut the floor pump film using the audience review and original motion."""
from copy import deepcopy
import json
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent

# Output length and original source start, at 30 frames per second.
CUTS = {'use': (105, 0), 'pressure': (219, 72), 'result': (198, 63)}
SPEECH = {
    'use': [(3, 102, '自行车打气，怎么越打越费劲？')],
    'pressure': [(3, 83, '同样往下压，先看左边的出口。'),
                 (83, 216, '右边胎压高，得再压一段，出口才打开。')],
    'threshold': [(3, 105, '刚开始压，出口还是关着的。'),
                  (105, 267, '阀一打开，蓝点就沿着出口进了轮胎。')],
    'result': [(14, 168, '手感只能当个提示，打到多少，看表。')],
}
LABELS = {
    'use': [[.12, 3.42, '自行车落地打气筒']],
    'pressure': [[.07, 1.99, '左 低胎压　｜　右 高胎压'],
                 [2.00, 3.77, '左 开始送气　｜　右 出口还关着'],
                 [3.80, 7.22, '筒压高过胎压，压差够了才开阀']],
    'bore': [[.10, 6.75, '左 细筒　｜　右 粗筒　｜　浅蓝表示扫过的空间'],
             [6.80, 11.90, '左 细筒　｜　右 粗筒　｜　同压差下，箭头表示阻力']],
    'result': [[.12, 6.48, '胎压表　｜　读数示意']],
}


def read(name):
    return json.loads((HERE / name).read_text())


def build():
    edit = read('edit.json')
    source = read('timeline.json')
    revised = deepcopy(source)
    plan = revised['plan']
    plan['narration'] = []
    treatment = read('treatment.json')
    sections = {row['discovery']: row for row in treatment['sections']}
    mechanics = read('mechanics-plan.json')
    start = 0
    for index, (cut, shot, action, original) in enumerate(zip(
            edit['shots'], plan['shots'], plan['actions'], source['plan']['shots'], strict=True)):
        sid = cut['id']
        prior_start, prior_end = original['start_frame'], original['end_frame']
        original_speech = [row for row in source['plan']['narration'] if sid in row['knowledge_ids']]
        original_text = '\n'.join(row['text'] for row in original_speech)
        old_key = shot_signature(HERE, dict(cut, source_start_frame=0), index, original_text)
        length, offset = CUTS.get(sid, (prior_end - prior_start, 0))
        cut['frames'] = length
        cut['labels'] = LABELS.get(sid, cut['labels'])
        end = start + length
        shot.update(start_frame=start, end_frame=end, source_start_frame=offset, action_views={sid: offset})
        action.update(start_frame=start, end_frame=end, source_start_frame=offset)
        speech = SPEECH.get(sid, [(row['start_frame'] - prior_start,
                                   row['deadline_frame'] - prior_start, row['text'])
                                  for row in original_speech])
        for number, (first, last, line) in enumerate(speech, 1):
            plan['narration'].append(dict(id=f'{sid}-{number}', text=line, knowledge_ids=[sid],
                                           start_frame=start + first, deadline_frame=start + last))
        text = '\n'.join(line for _, _, line in speech)
        key = shot_signature(HERE, dict(cut, source_start_frame=offset), index, text)
        mechanics['shots'][key] = deepcopy(mechanics['shots'][old_key])
        for row in revised['pacing'][sid]['observation']:
            row['frames'] = [start, end]
        if sid in sections:
            reveal = sections[sid]['reveal']
            reveal['frames'] = [start + 30, end - 5]
        start = end
    plan['frame_count'] = start
    plan['actions'][0]['end_state'] = '车轮持续接在气筒软管上，手柄已经压到底。'
    revised['pacing']['use']['mechanical_event'] = plan['actions'][0]['end_state']
    revised['pacing']['use']['observation'][0]['evidence'] = plan['actions'][0]['end_state']
    sections['pressure']['reveal']['frames'] = [plan['shots'][1]['start_frame'] + 63,
                                               plan['shots'][1]['start_frame'] + 132]
    sections['pressure']['connection'] = '先解释右侧需要压到更高压力，再进入筒内看压缩如何发生。'
    sections['threshold']['connection'] = '气顺出口进胎，随后切到回程看它为什么回不来。'
    sections['result']['reveal'].update(target='连接车轮的气筒底座和胎压表',
                                        action='视线进入表盘，下一次下压时表针上移后停住。')
    plan['actions'][-1]['start_state'] = '手柄正下压，胎压表随镜头靠近进入视线。'
    plan['actions'][-1]['end_state'] = sections['result']['reveal']['action']
    treatment_path = HERE / 'review-treatment.json'
    writejson(treatment_path, treatment)
    creative = revised['creative']
    creative['treatment'] = dict(path=treatment_path.name, sha256=filehash(treatment_path))
    creative['decision'] = '第一下按压就提出手感问题。早出左右送气差异，接着追入筒底和回程。粗细筒保留各自标签，结尾交给表针。'
    edit.update(output='自行车打气筒为什么越打越费劲-优化版.mp4', timeline='review-timeline.json')
    writejson(HERE / 'review-edit.json', edit)
    writejson(HERE / edit['timeline'], revised)
    writejson(HERE / 'mechanics-plan.json', mechanics)
    (HERE / 'review-narration.txt').write_text(
        '\n'.join(row['text'] for row in plan['narration']) + '\n', encoding='utf-8')


if __name__ == '__main__':
    build()
