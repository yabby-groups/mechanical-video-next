"""Build the episode edit, timeline, and evaluated motion bindings."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

from .story import SHOTS

HERE = Path(__file__).resolve().parent
TITLE = '老式放映机为什么要让胶片停一下？'


def bind(path):
    return {'path': path, 'sha256': filehash(HERE / path)}


edit = dict(title=TITLE, output='放映机为什么要让胶片停一下.mp4', composition='ffmpeg',
            timeline='timeline.json', bgm='assets/audio/bgm/君哥拆机器-V7.wav', preview_step=5, shots=[])
review = {
    'evidence': bind('research.md'), 'verifier_sha256': filehash(HERE / 'mechanics_review.py'),
    'claims': {'linkage': {'source': 'https://en.wikipedia.org/wiki/Geneva_drive',
                           'quote': '四槽轮在驱动轮每转一周时转动 90°，圆盘在步进之间保持槽轮位置。',
                           'expectation': '在槽期销在同一径向槽内滑移，停歇时保持角度。'}},
    'shots': {},
}
creative = {
    'phenomenon': SHOTS[0][2], 'question': TITLE,
    'decision': '用片门固定参照进入轮组的机械动作，先看推送，再看停歇约束，回到胶片按孔进给。',
    'research': bind('research.md'), 'treatment': bind('treatment.md'),
    'selection_domain': {'primary': '精密设备和运动转换', 'basis': '连续转动驱动间歇精密送料',
                         'intended_audience': '对电影胶片、精密传动和旧机械好奇的观众'},
    'topic_selection': {'decision': {
        'topic': 'geneva', 'mode': 'exploration', 'decided_at': '2026-12-02T13:43:00+08:00',
        'stock_hypothesis': '过去棘轮扳手以推进与空回见播放和收藏，本期测试相邻的停歇约束问题。',
        'growth_hypothesis': '胶片画框与固定片门提供入口，黄盘和蓝轮的速差提供可见的发现。',
        'verification': '抖音 24、72、168 小时五秒和后段留存、收藏、播放及千播归因关注。',
        'uncertainty': '具体胶片题粉丝和非粉丝响应与流量来源分层未知。',
        'compared': [
            {'topic': 'geneva', 'content': '胶片一步一停，可沿槽轮看到拨动与保持。',
             'feasibility': '来源覆盖实机片门和外槽轮运动，可验证关键几何。',
             'disposition': '本轮制作。'},
            {'topic': 'printer-bed-contact', 'content': '喷嘴碰床可以转为不同的数字测试。',
             'feasibility': '同版喷头的受力与触发资料待核。昨日多色换料已发布。',
             'disposition': '留待与近期数码题交错。'},
            {'topic': 'torque', 'content': '咔嗒之后读数仍能上升，有具体使用价值。',
             'feasibility': '同件触发面与基准读数尚需实证。',
             'disposition': '补同件动作证据后再比较。'},
        ],
    }},
    'operations': {'observations': [{
        'source': bind('../../docs/plans/operations-growth-review-20261201.md'),
        'location': '12 月 1 日逐篇表现',
        'finding': '分纸和胡椒的五秒指标高于历史过线中位数，但两条播放均低于六百。',
        'implication': '早段看胶片停走，后段另给稳定停歇的圆弧关系和胶片按孔定量。'}],
        'hypothesis': '同框先展示能判断的运动反差，再用片孔给可复述的步长。',
        'verification': '按抖音 24、72、168 小时跟踪五秒和后段留存、收藏与归因关注。',
        'shot_ids': ['film', 'lock', 'sprocket']},
}
document = {'plan': {'shots': [], 'actions': [], 'narration': []}, 'pacing': {}, 'creative': creative}
labels = {
    'film': [[.35, 4.7, '35 毫米胶片放映机 · 慢速原理示意']],
    'parts': [[3.8, 7.4, '四槽槽轮'], [7.45, 10.8, '主动盘上的拨销']],
    'pin': [[2.3, 9.6, '拨销入槽 · 蓝轮转过 90°']],
    'lock': [[1.4, 9.9, '圆弧保持 · 蓝轮停歇']],
    'sprocket': [[4.15, 13.55, '四分之一圈 = 四孔 = 一格胶片']],
    'answer': [[9.55, 15.70, '每圈一次换片 · 其余时间保持']],
}
cursor = 0
for index, (slug, seconds, discovery, lines) in enumerate(SHOTS):
    count = seconds * 30
    end = cursor + count
    cut = dict(id=slug, frames=count, scene_shot=index, labels=labels[slug],
               scene_inputs=['motion.py', '../quarter-turn-faucet/scene.py',
                             '../../blender/product_visuals.py'])
    slot = dict(id=slug, start_frame=cursor, end_frame=end, source_start_frame=0)
    if slug != 'parts':
        cut['mechanics'] = {'evidence': 'research.md'}
        slot['action_views'] = {slug: 0}
        document['plan']['actions'].append(dict(id=slug, start_frame=cursor, end_frame=end,
            source_start_frame=0, source=bind('scene.py'), start_state='槽轮与拨销', end_state=discovery,
            curve='外槽轮带停歇的转角', constraints='白销滑移推槽，离槽时圆弧进入保持段。'))
    edit['shots'].append(cut)
    document['plan']['shots'].append(slot)
    for i, (start, last, text) in enumerate(lines):
        document['plan']['narration'].append(dict(id=f'{slug}-{i}', text=text, knowledge_ids=[slug],
            start_frame=cursor + round(30 * start), deadline_frame=cursor + round(30 * last)))
    key = shot_signature(HERE, dict(cut, source_start_frame=0), index, '\n'.join(text for _, _, text in lines))
    if slug == 'parts':
        review['shots'][key] = dict(kind='auxiliary', basis='拆分标签用于识别，不表示工作运动。')
    else:
        channels = ['input', 'output', 'active', 'pin_cross', 'film_travel']
        active_sequence = [0, 1, 0]
        if slug == 'lock':
            active_sequence = [1, 0]
        requirements = {'channels': channels, 'source_events': [
            {'ranges': {'active': [phase, phase]}, 'hold_frames': 2} for phase in active_sequence]}
        review['shots'][key] = dict(kind='core', relations={'linkage': requirements})
    answer = cursor + {'film': 38, 'parts': 116, 'pin': 139, 'lock': 72, 'sprocket': 190, 'answer': 109}[slug]
    document['pacing'][slug] = {'watch_task': discovery, 'mechanical_event': discovery,
        'camera_reason': '保留动作件和当前观察所用的固定参照。',
        'exit_condition': '能从画面定位所说的动作和零件。',
        'increments': [dict(id=slug, discovery=discovery, evidence='research.md', frames=[answer, end],
                            knowledge_id=slug)], 'observation': [],
        'events': [dict(id=slug + '-answer', kind='answer', description=discovery,
                        frames=[answer, answer + 1], opening=index == 0)]}
    cursor = end
document['plan']['frame_count'] = cursor
for name, data in [('edit.json', edit), ('timeline.json', document), ('mechanics-plan.json', review)]:
    writejson(HERE / name, data)
