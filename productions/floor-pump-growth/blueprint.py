"""Build the follow-growth revision from verified floor-pump scenes."""
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'floor-pump'
REVIEW = '../../docs/plans/operations-growth-review-20261204.md'
EVIDENCE = '../../docs/plans/evidence/operations-20261204'
TITLE = '自行车打气筒，为什么越打越费劲？'
VERIFY = '抖音主验。按实际发布龄期记录 24 小时、72 小时和 7 天的归因新增关注及每千播放归因新增关注。以皂液泵作转化参照，放映机作高留存反例。'
PRESSURE = 'https://openstax.org/books/college-physics-2e/pages/11-3-pressure'
# local start and end frames independently schedule each sentence.
SPEECH = {
    'use': [(4, 100, '给自行车打气，头几下很轻。'),
            (100, 207, '怎么越往后，打气筒越难压？')],
    'pressure': [(3, 115, '同一只筒，接上胎压不同的车轮。'),
                 (115, 267, '两边一起压。左边已经送气，右边还要再压一段。')],
    'seal': [(3, 128, '筒里有个活塞，边上一圈密封。'),
             (128, 266, '空气被挤进更小的空间，气压就升上去。')],
    'threshold': [(3, 105, '刚开始压，出口还是关着的。'),
                  (105, 269, '筒里的气压得高过胎压，压差够了，才顶得开它。')],
    'refill': [(3, 126, '一回拉，筒里压力下降，出口就关了。'),
               (126, 265, '胎里的气留住了，外面的气补进筒里。')],
    'bore': [(4, 117, '如果要打到同样的压力呢？'),
             (117, 237, '压一样长，细筒扫过的空间小一些。'),
             (237, 355, '可气压顶住的面积也小，手上就省力。')],
    'result': [(2, 120, '同一把筒，胎压越高，越难往下压。'),
               (120, 243, '手感只能当个提示，打到多少，看表。')],
}
FRAMES = {'use': 210, 'pressure': 270, 'seal': 270, 'threshold': 270,
          'refill': 270, 'bore': 360, 'result': 270}
LABELS = {
    'use': [[.12, 6.75, '自行车落地打气筒']],
    'pressure': [[.12, 8.90, '相同行程　｜　左 低胎压　　右 高胎压']],
    'seal': [[.12, 8.9, '原理示意　｜　橙色为活塞密封圈']],
    'threshold': [[.12, 8.9, '原理示意　｜　出口阀与蓝色流向标记']],
    'refill': [[.12, 8.9, '原理示意　｜　回拉从外界补气']],
    'bore': [[.12, 6.75, '相同行程　｜　左 细筒　　右 粗筒'],
             [6.8, 11.9, '同一压差下，箭头越长，气压阻力越大']],
    'result': [[.12, 8.90, '胎压表　｜　读数示意']],
}


def bind(path):
    return {'path': path, 'sha256': filehash(HERE / path)}


def read_base(name):
    return json.loads((BASE / name).read_text())


def selection():
    observed_at = '2026-12-04T22:31:00+08:00'
    decision = {
        'topic': 'floor-pump', 'primary_platform': 'douyin', 'mode': 'exploration',
        'decided_at': datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds'),
        'evidence_ids': ['review', 'douyin', 'xhs'],
        'stock_hypothesis': '沿用观众已熟悉的拆解日常机构，说明轮胎升压前后为何手感变化。',
        'growth_hypothesis': '可复述的使用经验与粗细筒的取舍能给看过单条的新观众持续关注的理由。',
        'verification': VERIFY,
        'uncertainty': '新题缺粉丝分层留存和非粉丝曝光。近期公开作品导出未搜到同题，历史下架或未覆盖的记录未知。',
        'operating_goal': {'stage': '恢复每周净增', 'objective': '提高同龄抖音作品的实际归因新增关注',
                           'core_audience_evidence': '皂液泵约 47 小时有 8 个归因关注，放映机约 49 小时有 1 个。',
                           'metric': '归因新增关注和每千播放归因关注',
                           'reason': '近一周抖音净增由 29 降至 20，两周各取关 3 个。',
                           'evidence_ids': ['review', 'douyin']},
        'supporting_observations': [{'platform': 'xiaohongshu', 'finding': '皂液泵 525 观看有 19 个关注，提供实用问题的旁证。',
                                    'evidence_ids': ['review', 'xhs']}],
        'compared': [
            {'topic': 'floor-pump', 'content': '日常手感变化可以接到活塞、止回和筒径选用。',
             'feasibility': '有原厂零件图、已核证循环和新增筒径对照。', 'disposition': '本集采用'},
            {'topic': 'toilet-trap', 'content': '冲完留下的水能隔开气体，有实用价值，近期已有进水阀作品。',
             'feasibility': '现有候选含卫生基础设施历史。', 'disposition': '后移，避免连续覆盖马桶应用'},
            {'topic': 'torque', 'content': '一声响之后还能继续加力，有使用取舍。',
             'feasibility': '现有精细模型可复用，已审素材还包括局部修复。', 'disposition': '排入后续五金组选题'},
        ],
        'portfolio': [{'topic': 'floor-pump', 'role': 'core',
                       'stock_hypothesis': '用生活动作连到内部结构。',
                       'growth_hypothesis': '用气量与省力的对照交付可迁移知识。',
                       'mechanical_discovery': '胎压越高，排气需要越高的筒内压力。同样压差下，较细的活塞承受的气压阻力较小。',
                       'verification': VERIFY}],
    }
    writejson(HERE / 'account-evidence.json', {
        'version': 3, 'observed_at': observed_at,
        'sources': {'review': bind(REVIEW), 'douyin': bind(EVIDENCE + '/douyin-works.xlsx'),
                    'xhs': bind(EVIDENCE + '/xhs-works.xlsx')},
        'observations': [], 'accounts': {'douyin': {'follows_net': 20, 'follows_gross': 23, 'unfollows': 3},
                                        'xiaohongshu': {'follows_net': 27}},
        'decision': decision,
    })
    return {'decision': decision, 'account_evidence': bind('account-evidence.json')}


def build():
    old_edit = read_base('edit.json')
    old_timeline = read_base('timeline.json')
    old_plan = read_base('mechanics-plan.json')
    facts = {x['id']: x for x in old_timeline['creative']['discoveries']}
    sections = {x['discovery']: x for x in read_base('treatment.json')['sections']}
    old_cuts = {x['id']: x for x in old_edit['shots']}
    research = bind('research.md')
    plans = {'shots': [], 'actions': [], 'narration': []}
    cuts, pacing, treatment, discoveries = [], {}, [], []
    mechanics = dict(evidence=research, verifier_sha256=filehash(HERE / 'mechanics_review.py'),
                     claims=deepcopy(old_plan['claims']), shots={})
    mechanics['claims']['bore'] = {
        'source': PRESSURE,
        'quote': '相同有效行程下，活塞扫过的体积等于截面积乘以行程。',
        'expectation': '保持两个活塞的位移相同。独立核对面积比与箭头杆长度比例。',
    }
    start = 0
    for index, (sid, frames) in enumerate(FRAMES.items()):
        end = start + frames
        previous = old_cuts.get(sid)
        if previous:
            raw_script = '\n'.join(x['text'] for x in old_timeline['plan']['narration'] if sid in x['knowledge_ids'])
            old_key = shot_signature(BASE, dict(previous, source_start_frame=0), previous['scene_shot'], raw_script)
            coverage = old_plan['shots'][old_key]
            cut = deepcopy(previous)
            cut['scene'] = '../floor-pump/' + previous['scene']
            cut['scene_inputs'] = ['../floor-pump/' + x if not x.startswith('../') else x
                                   for x in previous['scene_inputs']]
            cut['source_frames'] = previous['frames']
        else:
            cut = {'id': sid, 'scene': 'bore_scene.py', 'scene_shot': index,
                   'scene_inputs': ['../floor-pump/scene.py', '../quarter-turn-faucet/scene.py',
                                    '../../blender/cinematic.py']}
            coverage = {'kind': 'core', 'relations': {'bore': {
                'channels': ['piston_z', 'area_ratio'],
                'source_events': [{'ranges': {'piston_z': [4.508, 4.511], 'area_ratio': [2.249, 2.251]}},
                                  {'ranges': {'piston_z': [2.059, 2.08], 'area_ratio': [2.249, 2.251]}}],
            }}}
        cut.update(frames=frames, labels=LABELS[sid], mechanics={'evidence': 'research.md'})
        script = '\n'.join(line for _, _, line in SPEECH[sid])
        mechanics['shots'][shot_signature(HERE, dict(cut, source_start_frame=0), index, script)] = coverage
        cuts.append(cut)
        plans['shots'].append(dict(id=sid, start_frame=start, end_frame=end,
                                   source_start_frame=0, action_views={sid: 0}))
        if sid == 'use':
            target = '轮胎、气筒手柄与软管'
            change = '手柄完成下压再上提，轮胎持续接在软管上。'
        elif sid == 'bore':
            target = '并列的两只剖开筒、蓝色扫过体积及橙色箭头'
            change = '两个活塞移动相同距离，宽筒扫过的体积和气压阻力都更大。'
            facts[sid] = {'id': sid, 'discovery': change,
                          'relevance': '给打气筒的气量与操作力取舍一个可见解释。',
                          'limitations': '同压差、等行程的教学对照，忽略摩擦，蓝色体积为扫过的空间。',
                          'evidence': [{**research, 'source': PRESSURE, 'position': 'Pressure as force per unit area'}]}
            sections[sid] = {'discovery': sid, 'why': facts[sid]['relevance'],
                             'connection': '切回实物表盘，看同一只车轮的结果。', 'reveal': {}}
        else:
            target, change = (sections[sid]['reveal'][key] for key in ('target', 'action'))
        plans['actions'].append(dict(id=sid, start_frame=start, end_frame=end, source_start_frame=0,
                                     source=bind(cut['scene']), start_state=target, end_state=change,
                                     curve='按源动画的实际帧推进。', constraints='独立核对参与解释的可见部件。'))
        for number, (first, last, line) in enumerate(SPEECH[sid], 1):
            plans['narration'].append(dict(id=f'{sid}-{number}', text=line, knowledge_ids=[sid],
                                           start_frame=start+first, deadline_frame=start+last))
        pacing[sid] = dict(watch_task=target, camera_reason='保留足以定位当前动作的部件和参照物。',
                           mechanical_event=change, exit_condition='本段状态差异已可见。', increments=[],
                           observation=[dict(frames=[start, end], task=target, evidence=change)] if sid == 'use' else [],
                           events=[])
        if sid in facts:
            fact = deepcopy(facts[sid])
            for item in fact['evidence']:
                item.update(research)
            discoveries.append(fact)
            row = deepcopy(sections[sid])
            row['reveal'] = dict(shot=sid, frames=[start + 37, end - 7],
                                 target=target, action=change, action_id=sid)
            treatment.append(row)
        start = end
    plans['frame_count'] = start
    links = {
        'pressure': '两边的阀开启时机有差异，接着找筒内压力怎么升起来。',
        'seal': '继续追气体经过哪一道边界才能进入轮胎。',
        'threshold': '送气之后改成回拉，观察气的方向如何切换。',
        'refill': '回到手上费力的问题，比较不同筒径。',
        'result': '让表针在旁白结束后完成一次看得见的上移。',
    }
    for row in treatment:
        row['connection'] = links.get(row['discovery'], row['connection'])
    writejson(HERE / 'treatment.json', {
        'question': TITLE, 'sections': treatment,
        'modes': ['问题驱动', '方案对比', '因果追踪'],
        'series_value': '观众能在熟悉的小工具里看见操作手感由什么结构决定。',
    })
    creative = dict(
        question=TITLE, phenomenon='轮胎越鼓，给它继续打气通常越费劲。',
        decision='从整机切到同一行程的两种胎压，再沿气路追因，末段用等压差、等行程粗细筒比较回到表盘。',
        research=research, treatment=bind('treatment.json'), discoveries=discoveries,
        topic_selection=selection(),
        selection_domain=dict(primary='精巧日常机构', basis='单作用泵及截面积的力和容积取舍',
                              intended_audience='日常骑行或曾给自行车轮胎打气的人'),
        operations=dict(
            observations=[
                dict(location='涨粉目标完成情况', source=bind(REVIEW),
                     finding='相近龄期皂液泵归因关注 8 个，放映机 1 个。',
                     implication='选日常操作中确实能体会的现象，加一个可以转用的知识。'),
                dict(location='播放、留存与吸粉', source=bind(REVIEW),
                     finding='放映机五秒留存高，归因关注仍低。',
                     implication='早段用同画面比较动作和结果，后半把解释接回打气筒怎么选和怎么看。'),
            ],
            hypothesis='熟悉手感加上可以带走的筒径取舍，可能提高面向新观众的同龄关注转化。',
            verification=VERIFY, shot_ids=['use', 'pressure', 'bore', 'result']),
    )
    writejson(HERE / 'timeline.json', dict(plan=plans, pacing=pacing, creative=creative))
    writejson(HERE / 'edit.json', dict(title=TITLE, output='自行车打气筒为什么越打越费劲.mp4',
                                     composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav',
                                     timeline='timeline.json', preview_step=5, shots=cuts))
    writejson(HERE / 'mechanics-plan.json', mechanics)
    (HERE / 'narration.txt').write_text('\n\n'.join('\n'.join(line for _, _, line in SPEECH[sid])
                                                     for sid in FRAMES) + '\n')


if __name__ == '__main__':
    build()
