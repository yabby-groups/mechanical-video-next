"""Compile the authored script and its observation intervals into an episode."""
import json
from math import ceil
from pathlib import Path
import re
import sys

from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = '灯塔的油灯一直亮着，海上的人为什么只看见它闪？'
NPS = 'https://www.nps.gov/pore/learn/historyculture/stories_maritime_lighthouse.htm'
OPTICS = 'https://www.rp-photonics.com/fresnel_lenses.html'
SHOTS = (
    ('coast', '1870 年雷耶斯角灯塔 · 历史场景示意', '塔里的灯常亮，船在固定方位收到一束扫过的光', NPS, 'The Fresnel Lens', .25),
    ('bench', '光路示意 · 光源在焦点附近', '同一光源的光线经透镜后趋于平行，远处光斑收拢', OPTICS, 'Basic Principle', .64),
    ('steps', '同一口径的教学对照', '厚凸面切成环带，去除多余厚度，保留各段的折射斜面', OPTICS, 'Basic Principle', .60),
    ('voyage', '运输路线概略 · 1867–1870', '跨洋路线到达海岬，包装内的光学与机械装进灯塔', NPS, 'Construction of the Lighthouse', .40),
    ('wheel', '点光源与 24 束光 · 俯视示意', '24 个镜片扇区让光束等间隔扫过固定方向', NPS, 'The Fresnel Lens', .45),
    ('drive', '重锤钟机 · 传动原理重建', '重锤下降收放绳索，齿轮减速驱动透镜架', NPS, 'The Life of a Lighthouse Keeper', .30),
    ('return', '同一时钟 · 塔内常亮／船上间歇可见', '用真实五秒间隔回到船上，看到稳定发光与两次过境闪光', NPS, 'The Fresnel Lens', .69),
)
CORE = {
    'wheel': ('flashes', ['phase', 'count'], [{'count': [24, 24]}]),
    'drive': ('gearing', ['mass', 'cage_angle'], [{'mass': [.2, 1.2]}]),
    'return': ('flashes', ['phase', 'count'], [{'count': [24, 24]}]),
}


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(text, samples):
    fragments = [part for part in re.findall(r'[^，。？！]+[，。？！]?', text) if part]
    lines = []
    for fragment in fragments:
        if lines and len(lines[-1]) + len(fragment) <= 22:
            lines[-1] += fragment
        else:
            lines.append(fragment)
    position = 0
    result = []
    for line in lines:
        result.append(dict(text=line, offset_samples=round(position * samples / len(text))))
        position += len(line)
    return result


def build(measured=None, audition=False):
    research = bind('research.md') if not audition else dict(path='research.md')
    blocks = (HERE / 'narration.txt').read_text().strip().split('\n\n')
    plan = dict(shots=[], actions=[], narration=[])
    cuts, pacing, discoveries, beats, clock = [], {}, [], [], {}
    review = dict(evidence=research, shots={}, claims={
        'flashes': dict(source=NPS, quote='twenty-four vertical panels',
                        expectation='The LED proxy remains lit. Twenty-four evenly spaced sectors turn at one revolution per 120 seconds.'),
        'gearing': dict(source=NPS, quote='170-pound weight',
                        expectation='The modeled weight descends on the drum line while the meshing wheels move in opposite directions at their tooth ratio.'),
    })
    if not audition:
        review['verifier_sha256'] = filehash(HERE / 'mechanics_review.py')
    cursor = 0
    takes = {} if audition else json.loads((HERE / 'voice-takes.json').read_text())
    for index, (spec, block) in enumerate(zip(SHOTS, blocks, strict=True)):
        sid, label, change, source, locator, reveal = spec
        start = cursor + 5
        entries, starts = [], []
        for n, phrase in enumerate(block.splitlines(), 1):
            segment_id = f'{sid}-{n}'
            starts.append((start - cursor) / 30)
            samples = (measured[segment_id] if measured else round((.70 + .29 * len(phrase)) * 48000))
            buffer_frames = 9 if measured else 50
            deadline = start + ceil(samples / 1600) + buffer_frames
            plan['narration'].append(dict(id=segment_id, text=phrase, knowledge_ids=[sid],
                                           start_frame=start, deadline_frame=deadline,
                                           subtitles=captions(phrase, samples)))
            entry = dict(segment_id=segment_id)
            if sid in {'coast', 'steps', 'drive'} and n == 1:
                entry['emotion'] = 'curious'
            entries.append(dict(entry, **takes.get(segment_id, {})))
            start = deadline + 2
        beats.append(dict(story_purpose=change, segments=entries))
        end = start + (55 if sid == 'return' else 7)
        count = end - cursor
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        plan['shots'].append(slot)
        clock[str(index)] = dict(id=sid, duration=count / 30, speech=starts)
        cut = dict(id=sid, scene='scene.py', scene_shot=index, frames=count,
                   scene_inputs=['../../blender/cinematic.py', '../quarter-turn-faucet/scene.py',
                                 'visual-clock.json'],
                   labels=[[.15, count/30-.12, label]])
        if sid == 'bench':
            change_at = starts[1] + 1.1
            cut['labels'] = [[.15, change_at, '同一油灯 · 裸灯'],
                             [change_at, count/30-.12, '放入凸透镜 · 出射光束收拢']]
        if sid == 'steps':
            cut['labels'] = [[.15, starts[1], '大口径凸透镜 · 中心厚'],
                             [starts[1], count/30-.12, '菲涅尔透镜 · 环带保留折射斜度']]
        if sid in {'coast', 'steps', 'voyage'}:
            cut['scene'] = 'scene_revisions.py'
            cut['scene_inputs'].append('scene.py')
        if sid == 'voyage':
            cut['labels'] = [[.15, starts[1]+5.5, label],
                             [starts[1]+5.5, count/30-.12, '1870 年 · 部件抵达并在雷耶斯角点灯']]
        cuts.append(cut)
        if sid in CORE:
            claim, channels, events = CORE[sid]
            cut['mechanics'] = dict(evidence=research['path'])
            slot['action_views'] = {sid: 0}
            if not audition:
                plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end,
                                            source_start_frame=0, source=bind(cut['scene']),
                                            start_state='开始状态', end_state=change,
                                            curve='原理模型的连续旋转和下落', constraints='定轴转动、轴向均布和齿数比'))
                signature = (index, block)
                review['shots'][signature] = dict(kind='core', relations={claim: dict(
                    channels=channels,
                    source_events=[dict(ranges=bounds, hold_frames=2) for bounds in events])})
        elif not audition:
            signature = (index, block)
            review['shots'][signature] = dict(kind='auxiliary', basis='外观与工作状态定性说明，或独立科学及历史示意。')
        discoveries.append(dict(id=sid, discovery=change, relevance=change,
                                limitations='各教学模型、音源与产品依据详见研究记录。',
                                evidence=[dict(research, source=source, position=locator)]))
        pacing[sid] = dict(watch_task=change, camera_reason='保留该段输入与结果的空间参照。',
                           mechanical_event=change, exit_condition='结果留在画面中供观察。',
                           increments=[dict(id=f'{sid}-finding', knowledge_id=sid, discovery=change,
                                            evidence=f'{source} {locator}',
                                            frames=[cursor + round(count * reveal), end - 7],
                                            visual=dict(target=label, action=change, payoff=change))],
                           observation=[], events=[])
        cursor = end
    plan['frame_count'] = cursor
    if audition:
        for shot in plan['shots']:
            shot.pop('action_views', None)
    operations = '../../docs/plans/operations-growth-review-20261203.md'
    creative = dict(
        question=TITLE, phenomenon='油灯持续发光，一条航线上每五秒看到一次。',
        decision='沿船眼的闪光回到灯塔，用桌面光学和俯视扫光演示两个不同的约束。',
        research=research, treatment=bind('treatment.md') if not audition else research,
        discoveries=discoveries,
        topic_selection=dict(decision=dict(
            topic='point-reyes-light', mode='exploration', decided_at='2026-12-04T18:30:00+08:00',
            stock_hypothesis='放映机观众熟悉跟光路找到隐藏机构。',
            growth_hypothesis='海上闪、塔中恒亮的对照能为工程和航海题材建立独立入口。',
            verification='按抖音实际发布龄期核对两秒、五秒和归因关注。',
            uncertainty='尚无灯塔题材直接同龄表现。',
            compared=[
                dict(topic='point-reyes-light', content='稳定光源变航海暗号。',
                     feasibility='NPS 原站机械、历史资料及简化光路可互核。', disposition='制作'),
                dict(topic='spiral-escalator', content='曲线方向的梯级运动。',
                     feasibility='方向变化有趣，内部独有结构资料仍缺。', disposition='后移'),
                dict(topic='typeball', content='机械字球索引与同步。',
                     feasibility='可见机构与字形接力充分，具体结构仍待核。', disposition='后移'),
            ])),
        selection_domain=dict(primary='工程建筑', basis='折射、齿轮和航海灯质',
                              intended_audience='好奇航海与精密机械的观众'),
        operations=dict(observations=[dict(source=bind(operations), location='逐篇数据·胶片放映机',
            finding='抖音 5 秒完播 53.36%，采样时 1,047 播放及 1 个归因关注。',
            implication='用输入和输出同镜建立问题，再用实际声画验证。')],
            uncertainty='题材不同且缺灯塔直接数据。',
            hypothesis='灯塔与航线同镜能建立现象辨识。',
            verification='发布后按同龄快照复查留存与关注。',
            shot_ids=['coast', 'wheel', 'return']))
    direction = plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE)
    if audition:
        output = Path('work/point-reyes-light/voice')
        output.mkdir(parents=True, exist_ok=True)
        writejson(output / 'plan.json', plan)
        writejson(output / 'direction.json', direction)
        return
    writejson(HERE / 'visual-clock.json', clock)
    review['shots'] = {
        shot_signature(HERE, dict(cuts[index], source_start_frame=0), index, block): row
        for (index, block), row in review['shots'].items()
    }
    writejson(HERE / 'voice_direction.json', direction)
    writejson(HERE / 'timeline.json', dict(plan=plan, pacing=pacing, creative=creative))
    writejson(HERE / 'edit.json', dict(title=TITLE, output='灯塔的油灯一直亮着为什么会闪.mp4',
              composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav',
              timeline='timeline.json', voice_direction='voice_direction.json', preview_step=5, shots=cuts))
    writejson(HERE / 'mechanics-plan.json', review)


if __name__ == '__main__':
    if '--audition' in sys.argv:
        build(audition=True)
    else:
        receipt = json.loads((HERE / 'speech-samples.json').read_text())
        build(receipt)
