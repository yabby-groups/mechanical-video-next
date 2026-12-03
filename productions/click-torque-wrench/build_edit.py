"""Build the authored episode on the default joint timeline."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

from .story import SHOTS

HERE = Path(__file__).resolve().parent
SOURCE = 'https://www.parktool.com/en-int/blog/repair-help/torque-wrench-use-and-care'
QUESTION = '扭矩扳手响了，怎么还能继续拧？'
GUIDE = '../../docs/plans/operations-growth-review-20261201.md'


def bind(path):
    return {'path': path, 'sha256': filehash(HERE / path)}


def build(*, repair=False, foley=False):
    suffix = '-局部复修' if repair else ''
    if foley:
        suffix = '-拟音版'
    edit = dict(title=QUESTION, output=f'扭矩扳手响了怎么还能继续拧{suffix}.mp4',
                composition='ffmpeg', timeline=f'timeline{suffix}.json',
                bgm='assets/audio/bgm/君哥拆机器-V7.wav', preview_step=5, shots=[])
    research = bind('research.md')
    creative = dict(
        phenomenon='固定套筒时，手柄偏后仍可加力。',
        question=QUESTION,
        decision='保留工具和套筒的方位，沿力路从偏转找到弹簧，再以并排实验说明设定差。',
        research=research,
        treatment=bind('treatment.md'),
        selection_domain=dict(primary='五金工具', basis='预载、机械脱扣与可见使用提示',
                              intended_audience='修自行车或对咔嗒声好奇的人'),
        topic_selection={'decision': {
            'topic': 'torque', 'mode': 'exploration', 'decided_at': '2026-12-03T09:40:00+08:00',
            'stock_hypothesis': '以旧棘轮的受众为参照，通过偏转接触展示一种新的使用问题。',
            'growth_hypothesis': '外观可辨与高低档同条件对照能让维修和日常工具观众理解并收藏。',
            'verification': '抖音 24、72、168 小时五秒及后段留存、收藏和归因关注。',
            'uncertainty': '当轮没有可用的同题粉丝响应分层数据。',
            'compared': [
                dict(topic='torque', content='响后还能加力，解释何时停手及预载造成的差别。',
                     feasibility='原厂使用依据与同类切面，尺寸和载荷定性。', disposition='制作。'),
                dict(topic='lockstitch', content='缝纫针上升时旋梭抓环。',
                     feasibility='同机全行程与软质线圈的接触待核。', disposition='延后。'),
                dict(topic='synchronizer', content='拨套接齿前要对转速。',
                     feasibility='维修来源需核同版锁环，差速器刚做完。', disposition='延后。'),
            ],
        }},
        operations=dict(observations=[dict(
            source=bind(GUIDE), location='12 月 1 日逐篇表现',
            finding='近期分纸和胡椒的五秒表现好于历史过线中位数，播放仍不足六百。',
            implication='尽早展示偏转，后段独立安排实用对照。')],
            hypothesis='在固定套筒旁展示偏转，再给可复述的设定对照。',
            verification='比较开场与对照位置的留存，记录收藏和归因关注。',
            shot_ids=['click', 'test', 'use']),
        discoveries=[],
    )
    document = dict(plan=dict(shots=[], narration=[], actions=[]), creative=creative, pacing={})
    verification = dict(evidence=research, verifier_sha256=filehash(HERE / 'mechanics_review.py'),
                        claims={'wrench': {
                            'source': SOURCE,
                            'quote': '偏转机构中，手柄调整使弹簧预压变化，扳手头可绕横向枢轴相对管身偏转。',
                            'expectation': '同一枢轴相对管身偏转，受限于管壁。增加预压使两档示意的触发先后有别。'
                        }}, shots={})
    dependencies = ['../quarter-turn-faucet/scene.py', '../../blender/observation_path.py',
                    '../../blender/product_visuals.py']
    start = 0
    for i, (sid, seconds, lines) in enumerate(SHOTS):
        repaired = (repair or foley) and i in (2, 4, 5)
        scene = 'scene_observation_repair.py' if repaired else 'scene.py'
        scene_inputs = dependencies + (['scene.py'] if repaired else [])
        if i == 5 and not (repair or foley):
            older = {'compare': '把两把扳手放到一起看。左边预压低，右边预压高。',
                     'result': '同时加力。左边先偏，继续加力，右边才动。'}
            lines = [(name, a, b, older.get(name, text), target, action)
                     for name, a, b, text, target, action in lines]
        frames = seconds * 30
        end = start + frames
        slot = dict(id=sid, start_frame=start, end_frame=end, source_start_frame=0, action_views={sid: 0})
        doc_plan = document['plan']
        doc_plan['shots'].append(slot)
        doc_plan['actions'].append(dict(
            id=sid, start_frame=start, end_frame=end, source_start_frame=0, source=bind(scene),
            start_state='可见起始装配或偏转位置', end_state='该段可见的末状态',
            curve='预载与偏转定性重建，按本镜动作时钟',
            constraints='横向枢轴、尾柄管壁间隙、推座和线圈长度。'))
        labels = ([[.2, 3.85, '咔嗒式扭矩扳手']] if i == 0 else
                  [[.22, 3.8, '结构原理示意']] if i in (1, 2, 3, 4) else
                  [[.28, 16.4, '上｜较高预压　　　下｜较低预压 · 定性对照'
                    if repair or foley else '左｜较低预压　　　右｜较高预压 · 定性对照']] if i == 5 else [])
        cut = dict(id=sid, frames=frames, scene=scene, scene_shot=i, labels=labels,
                   scene_inputs=scene_inputs, mechanics={'evidence': research['path']})
        edit['shots'].append(cut)
        increments, events = [], []
        for name, first, last, line, target, action in lines:
            a, b = start + round(first * 30), start + round(last * 30)
            doc_plan['narration'].append(dict(id=name, text=line, knowledge_ids=[name],
                                              start_frame=a, deadline_frame=b))
            creative['discoveries'].append(dict(
                id=name, discovery=line, relevance=target + '用于解释偏转提示与仍可继续施力的关系。',
                limitations='原厂使用与预载依据，同类可见机构定性重建，未测精确尺寸、声级与触发曲线。',
                evidence=[dict(research, source=SOURCE, position='Click Type / TW-5.2 use，加本集来源与边界')]))
            increments.append(dict(id=name, knowledge_id=name, discovery=line, evidence='research.md',
                frames=[a,b], speech_id=name, visual=dict(target=target, action=action,
                                                         action_id=sid, payoff=line)))
        requirements = {'channels': ['bend', 'stop_gap', 'spring_span', 'block_angle', 'high']}
        fixed = {'bend': [0, .003]}
        turned = {'bend': [.108, .111], 'stop_gap': [0, .004]}
        states = {0: [fixed, turned, fixed], 1: [fixed], 2: [fixed, turned, fixed],
                  3: [turned, fixed, turned, fixed], 4: [{'spring_span': [3.94, 4.1]},
                                                         {'spring_span': [3.32, 3.44]}],
                  5: [dict(turned, high=[0, .003]), dict(turned, high=[.108, .111])],
                  6: [fixed, turned, fixed]}
        requirements['source_events'] = [dict(ranges=values, hold_frames=2) for values in states[i]]
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), i,
                                   '\n'.join(line[3] for line in lines))
        verification['shots'][signature] = dict(kind='core', relations={'wrench': requirements})
        if i == 0:
            events.append(dict(id='first-deflection', kind='answer', description='固定套筒旁的手柄偏转',
                               frames=[73, 74], opening=True))
        document['pacing'][sid] = dict(watch_task=lines[0][4], camera_reason='跟随需观察的零件和相邻固定参照。',
            mechanical_event=lines[-1][5], exit_condition='下一处结构进入视野或可见状态稳定。',
            increments=increments, observation=[], events=events)
        start = end
    document['plan']['frame_count'] = start
    if foley:
        # At frames 72/73 the independently evaluated gap falls from .00778
        # to .00100 on the fixed socket demonstration. A short synthetic
        # mechanical cue stands in for the sound of that visualization.
        document['sounds'] = [dict(action_id='click', kind='latch', event='尾柄到达管壁附近的止挡',
                                   start_frame=73, end_frame=76,
                                   witness=dict(channel='review.wrench.stop_gap',
                                                previous_range=[.007,.009], range=[0,.002]))]
    if repair or foley:
        import json

        previous = json.loads((HERE / 'mechanics-plan.json').read_text())
        verification['shots'] = previous['shots'] | verification['shots']
    for name, data in ((f'edit{suffix}.json', edit), (f'timeline{suffix}.json', document),
                       ('mechanics-plan.json', verification)):
        writejson(HERE / name, data)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--repair', action='store_true')
    mode.add_argument('--foley', action='store_true')
    args = parser.parse_args()
    build(repair=args.repair, foley=args.foley)
