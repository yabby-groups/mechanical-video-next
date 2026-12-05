"""Place the authored clock story and measured speech on the joint timeline."""
import json
from math import ceil
from pathlib import Path
import re
import sys

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = '石英钟的秒针，为什么每秒跳一次？'
TEARDOWN = 'https://www.explainthatstuff.com/quartzclockwatch.html'
SEIKO = 'https://www.seikowatches.com/global-en/special/heritage/'
EPSON = 'https://www.epsondevice.com/crystal/en/products/crystal-unit/'
MOTOR = 'https://handwiki.org/wiki/Engineering:Lavet-type_stepping_motor'
YOUNG = 'https://www.youngtownco.com/en/product-493625/Continuous-Sweep-Clock-Movement-12888ST.html'
OPS = '../../docs/plans/operations-growth-review-20261204.md'
CHECK = '抖音按实际发布龄期记录约 24、72 小时和 7 天的归因关注及千播归因关注，同时观察非粉丝观看、2 秒跳出、5 秒留存和主页访问。'

SHOTS = (
    ('dial', '家用跳秒石英钟', '表盘上的秒针停一下，随后跳一格', TEARDOWN, 'How does a quartz clock work?', 0.9),
    ('reveal', '家用跳秒机芯 · 工作示意', '同一脉冲让小转子转半圈，表盘只前进一格', TEARDOWN, 'How does the motor work?', 0.9),
    ('radio', '1959 年广播用钟 → 1969 年石英腕表 · 示意', '从机柜经过尺寸变化切到能佩戴的石英表', SEIKO, 'The quartz revolution', 6.0),
    ('fork', '音叉共振 · 动作放大及放慢', '日常音叉与微型石英叉共享双齿振动方式', EPSON, 'Tuning Fork Crystal Units', 5.0),
    ('feedback', '压电反馈 · 变形放大', '交替显示电压引起变形和形变引起信号', TEARDOWN, 'How does the quartz crystal work?', 3.2),
    ('divider', '分频示意 · 每一级减半', '指示灯显示前三级翻转，把 32768 级进到 1 Hz', TEARDOWN, 'Binary divider / 32768 Hz', 4.5),
    ('motor', '单线圈步进电机 · 放慢示意', '线圈换向两次，两极转子同向各转半圈', MOTOR, 'Magnetic detent and alternating polarity', 4.2),
    ('gears', '减速比教学模型 · 6 × 5 = 30', '两级共减速三十倍，秒轴转六度', TEARDOWN, 'Photo with gears installed and seconds shaft', 3.2),
    ('sweep', '等时对照 · 跳秒／扫秒', '两秒针在同一三秒中以不同分步方式走完三格', YOUNG, 'Continuous Sweep movement specifications', 5.0),
    ('return', '秒针 1 格 · 石英 32,768 次振动', '回到熟悉的整钟，让下一跳落在尾句之后', TEARDOWN, 'Quartz oscillator and ticking movement', 1.0),
)

CORE = {'dial': 'tick', 'reveal': 'train', 'motor': 'stepper', 'gears': 'train',
        'sweep': 'compare', 'return': 'tick'}
CHANNELS = {'tick': ['dial'], 'train': ['rotor', 'transfer', 'dial'],
            'stepper': ['rotor', 'polarity'], 'compare': ['dial', 'sweep']}
CLAIMS = {
    'tick': (TEARDOWN, 'Seconds hand driven by gears', '秒针每个一秒周期前进一格，整格间有停留。'),
    'train': (TEARDOWN, 'Stepping motor drives gears which move the hands', '输入、复合轴和秒针同轴轮满足两级 6 × 5 比例及外啮合反向。'),
    'stepper': (MOTOR, 'Alternating pulses and asymmetrical stator', '定子保留永久磁铁的停车偏角，两个不同极性的通电状态保持一一对应的同向步进。'),
    'compare': (YOUNG, 'Second Hand Motion:Sweep', '三秒同框，两针都前进三格，右侧逐小步前进。'),
}


def bind(path):
    return dict(path=path, sha256=filehash(HERE / path))


def captions(text, samples):
    lines = []
    for part in re.findall(r'[^，。？！]+[，。？！]?', text):
        if lines and len(lines[-1]) + len(part) <= 22:
            lines[-1] += part
        else:
            lines.extend(part[i:i+22] for i in range(0, len(part), 22))
    offset = 0
    result = []
    for line in lines:
        result.append(dict(text=line, offset_samples=round(samples * offset / len(text))))
        offset += len(line)
    return result


def build(measured=None):
    audition = measured is None
    research = bind('research.md') if not audition else dict(path='research.md')
    takes_path = HERE / 'voice-takes.json'
    takes = json.loads(takes_path.read_text()) if takes_path.is_file() else {}
    blocks = (HERE / 'narration.txt').read_text().strip().split('\n\n')
    lines = [[(f'{spec[0]}-{number}', sentence)
              for number, sentence in enumerate(block.splitlines(), 1)]
             for spec, block in zip(SHOTS, blocks, strict=True)]
    # Carry the second sentence across the first cut while retaining its take.
    lines[1].insert(0, lines[0].pop())
    blocks = ['\n'.join(sentence for _, sentence in block) for block in lines]
    plan = dict(shots=[], narration=[], actions=[])
    cuts, beats, clock, pacing, discoveries, reviews = [], [], {}, {}, [], []
    cursor = 0
    for index, (spec, sentences) in enumerate(zip(SHOTS, lines, strict=True)):
        sid, label, change, source, position, reveal = spec
        start = cursor + 4
        voice_starts, segments = [], []
        for segment_id, sentence in sentences:
            voice_starts.append((start - cursor) / 30)
            samples = measured[segment_id] if measured else round((1.4 + .36 * len(sentence)) * 48000)
            deadline = start + ceil(samples / 1600) + (7 if measured else 72)
            plan['narration'].append(dict(id=segment_id, text=sentence, start_frame=start,
                                          deadline_frame=deadline, knowledge_ids=[sid],
                                          subtitles=captions(sentence, samples)))
            segments.append(dict(segment_id=segment_id, **takes.get(segment_id, {})))
            start = deadline + 1
        beats.append(dict(story_purpose=change, segments=segments))
        end = start + (53 if sid == 'return' else 8)
        count = end - cursor
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        plan['shots'].append(slot)
        clock[str(index)] = dict(id=sid, frames=count, speech=voice_starts)
        cut = dict(id=sid, scene='scene.py', scene_shot=index, frames=count,
                   scene_inputs=['visual-clock.json', '../quarter-turn-faucet/scene.py'])
        if sid != 'dial':
            cut['labels'] = [[.18 if sid != 'return' else max(.2, count/30-2.6), count/30-.12, label]]
        cuts.append(cut)
        relation = CORE.get(sid)
        if relation and not audition:
            cut['mechanics'] = dict(evidence='research.md')
            slot['action_views'] = {sid: 0}
            plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end,
                source_start_frame=0, source=bind('scene.py'), start_state='初始角度',
                end_state=change, curve='原速或标明减速的离散步进',
                constraints='同轴或外啮合联动，逐帧检查相对位置'))
            reviews.append(dict(kind='core', relations={relation: dict(channels=CHANNELS[relation])}))
        else:
            reviews.append(dict(kind='auxiliary', basis='原理、历史、尺寸对照或展示效果的教学示意。'))
        discovered_at = min(cursor + round(reveal * 30), end-14)
        pacing[sid] = dict(watch_task=change, camera_reason=label,
            mechanical_event=change, exit_condition='观察到本段结果。',
            increments=[dict(id=f'{sid}-finding', knowledge_id=sid, discovery=change,
                evidence=f'{source} {position}', frames=[discovered_at, end-4],
                visual=dict(target=label, action=change, payoff=change))],
            observation=[], events=[])
        discoveries.append(dict(id=sid, discovery=change, relevance=change,
            limitations='历史、放大变形及机芯教学模型的范围见研究。',
            evidence=[dict(research, source=source, position=position)]))
        cursor = end

    plan['frame_count'] = cursor
    direction = plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE)
    if audition:
        work = Path('work/quartz-wall-clock/voice')
        work.mkdir(parents=True, exist_ok=True)
        writejson(work / 'plan.json', plan)
        writejson(work / 'direction.json', direction)
        return

    creative = dict(question=TITLE, phenomenon='机芯转半圈与表盘半径上的六度同时发生。',
        decision='从一格走针追到一声广播报时的尺度，再从材料返回指针，比较同一时间下两种显示。',
        research=research, treatment=bind('treatment.md'), discoveries=discoveries,
        selection_domain=dict(primary='精密设备', basis='同一节拍在材料、电路、数学和机械中的不同表现。',
                              intended_audience='用过指针钟并好奇秒针为何以不同方式走的观众'),
        topic_selection=dict(decision=dict(topic='quartz-wall-clock', mode='exploration',
            decided_at='2026-12-06T00:06:00+08:00',
            stock_hypothesis='放映机样本显示旧设备观众能跟上输入与间歇输出同框。',
            growth_hypothesis='熟悉的跳秒和扫秒对照能给非粉丝一个可以回家验证的发现。',
            verification=CHECK, uncertainty='缺石英挂钟同题归因和新一轮分层反馈。',
            compared=[
                dict(topic='quartz-wall-clock', content='一秒从材料振动变成可见位移。',
                     feasibility='原厂走秒变体、历史及独立实物拆解能够交叉核证。', disposition='制作'),
                dict(topic='spiral-escalator', content='同级两侧行程不同，追到商场建筑与传动。',
                     feasibility='同一机型完整路径和回程资料不足。', disposition='后移'),
                dict(topic='watch-escapement', content='机械表的擒纵和储能。',
                     feasibility='同类精密计时领域，具体机型证据待补。', disposition='后移')])),
        operations=dict(observations=[dict(source=bind(OPS), location='逐篇数据及下一轮涨粉验证',
            finding='皂液泵约 47 小时带来 8 个归因关注，放映机约 49 小时带来 1 个，放映机同期 5 秒留存高。',
            implication='开场兑现一格，片尾用跳秒和扫秒的实际差异提供后续可观察的价值。')],
            uncertainty='领域不同，已发布样本内容、曝光和来源不同。',
            hypothesis='能直接看出的同时间不同运动有系列关注价值。', verification=CHECK,
            shot_ids=['dial', 'reveal', 'sweep']))
    writejson(HERE / 'visual-clock.json', clock)
    writejson(HERE / 'voice_direction.json', direction)
    writejson(HERE / 'timeline.json', dict(plan=plan, creative=creative, pacing=pacing))
    writejson(HERE / 'edit.json', dict(title=TITLE, output='石英钟的秒针为什么每秒跳一次.mp4',
        composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav', timeline='timeline.json',
        voice_direction='voice_direction.json', preview_step=5, shots=cuts))
    signatures = {
        shot_signature(HERE, dict(cut, source_start_frame=0), index, blocks[index]): reviews[index]
        for index, cut in enumerate(cuts)
    }
    writejson(HERE / 'mechanics-plan.json', dict(evidence=research, shots=signatures,
        verifier_sha256=filehash(HERE / 'mechanics_review.py'),
        claims={key: dict(source=source, quote=quote, expectation=expectation)
                for key, (source, quote, expectation) in CLAIMS.items()}))


if __name__ == '__main__':
    build(None if '--audition' in sys.argv else json.loads((HERE / 'speech-samples.json').read_text()))
