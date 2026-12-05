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
TITLE = '马桶冲完，为什么还要留一汪水？'
KOHLER = 'https://techcomm.kohler.com/techcomm/pdf/K-3997_spec_US-CA_Kohler_en.pdf'
SIPHON = 'https://www.nature.com/articles/srep16790'
SEAL = 'https://www.law.cornell.edu/regulations/massachusetts/248-CMR-10-08'
LONDON = 'https://www.sciencemuseum.org.uk/objects-and-stories/medicine/cholera-victorian-london'
OUTPUT = '马桶冲完为什么还要留一汪水-观众体验修订版.mp4'
SHOTS = (
    ('flush', '一次冲水', '看见马桶水位先跌再回来', KOHLER, '规格第 1、3 页', .15),
    ('crest', '慢倒水　·　剖面示意', '高过坎的部分从另一侧落下', KOHLER, '规格第 2 页', .40),
    ('prime', '快速进水　·　剖面示意', '水由水箱入盆并灌满弯管', KOHLER, '规格第 1–2 页', .30),
    ('bench', '教学对照　·　空管／预先灌满', '两根软管只有已灌满的一根向外排水', SIPHON, '实验和图 1', .51),
    ('break', '出口高度与进气', '出口抬高停排，马桶进气打断液柱', SIPHON, '实验和图 1', .38),
    ('london', '1858 年伦敦　·　排水示意', '从河内旧排放转到沿河截流通道', LONDON, 'The Great Stink', .52),
    ('house', '住宅排水　·　存水弯示意', '空气由可贯通变为被存水截住', SEAL, '§10.08(1)(a),(d)', .57),
    ('drains', '同种地漏　·　湿封／干封', '干地漏补水后恢复气相隔断', SEAL, '§10.08(1)(a),(d)', .64),
    ('refill', '补水路线　·　剖面示意', '细管补水到便池，水面回到溢流坎', KOHLER, '规格第 2 页', .32),
    ('return', '排水、进气、恢复水封', '回到马桶冲水，最后看到隔开管道的水带', SEAL, '§10.08(1)(d)', .22),
)
CORE = {
    'crest': ('trap', [{'bowl_level': [1.34, 1.36]}, {'bowl_level': [1.54, 1.61]}, {'bowl_level': [1.34, 1.36]}]),
    'prime': ('trap', [{'full_length': [0, .01]}, {'full_length': [.99, 1.01]}]),
    'refill': ('trap', [{'bowl_level': [.77, .79]}, {'bowl_level': [1.34, 1.36]}]),
    'return': ('trap', [{'full_length': [.99, 1.01]}, {'bowl_level': [.77, .79]}, {'bowl_level': [1.34, 1.36]}]),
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
    research = bind('research.md')
    blocks = (HERE / 'narration.txt').read_text().strip().split('\n\n')
    plan = dict(shots=[], actions=[], narration=[])
    cuts, pacing, discoveries, beats, clock = [], {}, [], [], {}
    review = dict(evidence=research, shots={}, claims={
        'trap': dict(source=KOHLER, quote='口径 54 mm 的外露式弯管',
                     expectation='The evaluated ceramic path first ascends, then descends. Its outlet is below the resting water surface. The staged water level and continuous water state follow the depicted flush phases.')
    })
    if not audition:
        review['verifier_sha256'] = filehash(HERE / 'mechanics_review.py')
    cursor = 0
    for index, (spec, block) in enumerate(zip(SHOTS, blocks, strict=True)):
        sid, label, change, source, locator, reveal = spec
        start = cursor + 6
        entries, starts = [], []
        for n, phrase in enumerate(block.splitlines(), 1):
            segment_id = f'{sid}-{n}'
            starts.append((start - cursor) / 30)
            samples = (measured[segment_id] if measured else round((.70 + .29 * len(phrase)) * 48000))
            buffer_frames = 9 if measured else 50
            deadline = start + ceil(samples / 1600) + buffer_frames
            plan['narration'].append(dict(id=segment_id, text=phrase, knowledge_ids=[sid],
                                           start_frame=start, deadline_frame=deadline,
                                           subtitles=[dict(text=phrase, offset_samples=0)] if audition else captions(phrase, samples)))
            entry = dict(segment_id=segment_id)
            if sid in {'flush', 'london'} and n == 1:
                entry['emotion'] = 'curious'
            entries.append(entry)
            start = deadline + 2
        beats.append(dict(story_purpose=change, segments=entries))
        end = start + (24 if sid == 'return' else 4)
        count = end - cursor
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        plan['shots'].append(slot)
        clock[str(index)] = dict(id=sid, duration=count / 30, speech=starts)
        cut = dict(id=sid, scene='scene.py', scene_shot=index, frames=count,
                   scene_inputs=['../../blender/cinematic.py', '../quarter-turn-faucet/scene.py', 'visual-clock.json'],
                   labels=[[.15, count / 30 - .12, label]])
        observations = {
            'crest': (starts[1] + .9, '高过溢流坎的水先流走'),
            'bench': (starts[1] + .24, '同样的出口高度　·　右侧形成连续水流'),
            'break': (starts[1] + 1.25, '空气进入　·　水柱断开'),
            'london': (starts[1] + 2.25, '沿河截流　·　污水向下游'),
            'house': (starts[1] + 2.65, '空气在这段存水处止步'),
            'drains': (starts[1] + 4.45, '补水后　·　两侧均有液封'),
            'refill': (starts[1] + 2.10, '便池静水位由溢流坎决定'),
        }
        if sid in observations:
            cue, updated_label = observations[sid]
            cut['labels'] = [[.15, cue, label], [cue, count / 30 - .12, updated_label]]
        if sid in {'flush', 'london', 'refill', 'return'}:
            cut['scene'] = 'scene_revision.py'
            cut['scene_inputs'].append('scene.py')
            if sid == 'london':
                cut['scene_inputs'].append('scene_london.py')
        if sid == 'london':
            cut['labels'][-1][1] = count / 30 - 2.43
            cut['labels'].append([count / 30 - 2.43, count / 30 - .12, '街下干管与住宅支管　·　示意'])
        if sid == 'refill':
            cut['labels'] = [
                [.15, 3.43, label],
                [3.43, 5.21, '补水细管'],
                [5.21, 7.35, '细管送水进入溢流管'],
                [7.35, 9.28, '溢流通道通向便池'],
                [11.2, count / 30 - .12, '便池静水位由溢流坎决定'],
            ]
        if sid == 'return':
            cut['labels'] = [
                [.15, 6.71, '排水时弯管满水'],
                [6.71, 8.55, '空气进入　·　水柱断开'],
                [8.55, count / 30 - .12, '补水后恢复水封'],
            ]
        cuts.append(cut)
        if sid in CORE:
            claim, events = CORE[sid]
            cut['mechanics'] = dict(evidence=research['path'])
            slot['action_views'] = {sid: 0}
            if not audition:
                plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end,
                                            source_start_frame=0, source=bind('scene.py'),
                                            start_state='开始状态', end_state=change,
                                            curve='定性水位和水柱状态', constraints='液路与口沿位置'))
                signature = (index, block)
                review['shots'][signature] = dict(kind='core', relations={claim: dict(
                    channels=['bowl_level', 'full_length', 'outlet_height'],
                    source_events=[dict(ranges=bounds, hold_frames=2) for bounds in events])})
        elif not audition:
            signature = (index, block)
            review['shots'][signature] = dict(kind='auxiliary', basis='外观与工作状态定性说明，或独立科学及历史示意。')
        discoveries.append(dict(id=sid, discovery=change, relevance=change,
                                limitations='原厂外观和定性教学结构详见研究记录。',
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
    creative = dict(question=TITLE, phenomenon='便池水面猛降后回升。',
                    decision='把手动作接同角度剖面，沿住宅支管从截流工程切回室内，'
                             '在水箱特写中标清细管与溢流通道，结尾让水柱断开与字幕靠近。',
                    research=research, treatment=bind('treatment.md'), discoveries=discoveries,
                    topic_selection=dict(decision=dict(
                        topic='toilet-trap', mode='exploration', decided_at='2026-12-04T11:35:00+08:00',
                        stock_hypothesis='进水阀受众能顺着一次冲水继续看排水侧。',
                        growth_hypothesis='下落与回升同镜及干地漏对比接住排水疑问。',
                        verification='抖音 24/72/168 小时归因关注、千播归因关注，辅以 2 秒与 5 秒表现。',
                        uncertainty='新问题的直接需求和粉丝分层未知。',
                        compared=[
                            dict(topic='toilet-trap', content='虹吸、水封、城市与家用排水。',
                                 feasibility='厂家规格、法规及实验资料；半剖面原创建模。', disposition='本轮制作'),
                            dict(topic='kettle', content='沸腾、蒸汽和断电。',
                                 feasibility='当前同款开关接触资料待查。', disposition='候选'),
                            dict(topic='synchronizer', content='换挡、摩擦和转速匹配。',
                                 feasibility='维修资料可追，实物接触待补。', disposition='候选'),
                        ])),
                    selection_domain=dict(primary='家居用品', basis='虹吸、流体和建筑排水',
                                          intended_audience='好奇冲水或地漏返味的日用科普观众'),
                    operations=dict(observations=[dict(source=bind(operations),
                        location='作品诊断·进水阀', finding='小红书 7 收藏及 3 关注，抖音 5 秒完播 28.11%。',
                        implication='保留实用答案，首镜让水位结果直接可见。')],
                        uncertainty='新片独立需求未知。',
                        hypothesis='急降与复位的结果同镜支持后续拆解。',
                        verification='按抖音作品龄期追归因关注和前段留存。',
                        shot_ids=['flush', 'drains', 'return']))
    direction = plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE)
    if audition:
        output = Path('work/toilet-trap/voice')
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
    writejson(HERE / 'edit.json', dict(title=TITLE, output=OUTPUT,
              composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav',
              timeline='timeline.json', voice_direction='voice_direction.json', preview_step=5, shots=cuts))
    writejson(HERE / 'mechanics-plan.json', review)


if __name__ == '__main__':
    if '--audition' in sys.argv:
        build(audition=True)
    else:
        receipt = json.loads((HERE / 'speech-samples.json').read_text())
        build(receipt)
