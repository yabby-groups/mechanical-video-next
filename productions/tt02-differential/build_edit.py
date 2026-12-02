"""Build the normal episode edit and checks from the picture-led story."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

from story import SHOTS

HERE = Path(__file__).resolve().parent
SOURCE = 'https://www.eaton.com/us/en-us/products/differentials-traction-control/open-differential.html'
TITLE = '同一根车轴，车轮为什么可以转得不一样快？'


def bind(path):
    return {'path': path, 'sha256': filehash(HERE / path)}


def subtitles(line, marks):
    phrases = []
    offset = 0
    for punctuation, seconds in marks:
        stop = line.index(punctuation, offset) + 1
        phrases.append({'text': line[offset:stop], 'offset_samples': 0 if not phrases else start})
        offset, start = stop, round(seconds * 48000)
    return phrases + [{'text': line[offset:], 'offset_samples': start}]


breaks = {
    'layout-0': [('。', 2.6)], 'layout-1': [('，', 3.0)],
    'steering-0': [('。', 4.0), ('。', 6.6)], 'assembly-0': [('。', 2.2)],
    'assembly-1': [('，', 3.7)], 'straight-1': [('，', 2.3)],
    'turn-0': [('。', 2.9)], 'turn-1': [('。', 3.1)],
    'held-1': [('。', .7), ('。', 3.0)], 'grip-1': [('。', 3.2), ('，', 5.5)],
    'return-1': [('。', 3.5)],
}


edit = dict(title=TITLE, output='两只车轮为什么不用一样快.mp4', composition='ffmpeg',
            timeline='timeline.json', bgm='assets/audio/bgm/君哥拆机器-V7.wav', preview_step=5, shots=[])
review = {'evidence': bind('research.md'), 'verifier_sha256': filehash(HERE / 'mechanics_review.py'),
          'claims': {'transmission': {'quote': '开放式差速器允许两边输出轴以不同速度转动。',
                                      'source': SOURCE, 'expectation': '两侧转角平均值为载架转角。'}}, 'shots': {}}
creative = {'phenomenon': SHOTS[0][2], 'question': TITLE,
            'decision': '从轮标错开进入齿轮箱，同角度比较同速与差速，再数停止一侧时的圈数。',
            'research': bind('research.md'), 'treatment': bind('treatment.md'),
            'selection_domain': {'primary': '车辆传动', 'basis': '载架与两路输出轮速',
                                 'intended_audience': '开车、玩遥控车或对传动有兴趣的人'},
            'topic_selection': {'decision': {
                'topic': 'open-differential', 'mode': 'exploration', 'decided_at': '2026-12-02T10:05:00+08:00',
                'stock_hypothesis': '频道历史有精密传动兴趣，差速器分层需求待测。',
                'growth_hypothesis': '轮胎标记让非粉丝看到一根车轴两边的速度差。',
                'verification': '抖音 24、72、168 小时留存、收藏、归因关注与播放。',
                'uncertainty': '近期题材分层需求缺测。',
                'compared': [
                    {'topic': 'open-differential', 'content': '从轮速到锥齿，再到附着边界。',
                     'feasibility': '原厂确认底盘和齿轮组，运动约束可核。', 'disposition': '本轮制作。'},
                    {'topic': 'manual-transmission-synchronizer', 'content': '滑套先被挡住。',
                     'feasibility': '接触在实物中的连续状态需补。', 'disposition': '后移。'},
                    {'topic': 'click-torque-wrench', 'content': '咔嗒后继续加力仍能过扭。',
                     'feasibility': '同件触发内部需补。', 'disposition': '后移。'},
                ]}},
            'operations': {'observations': [{
                'source': bind('../../docs/plans/operations-growth-review-20261201.md'),
                'location': '11 月 21–30 日抖音窗口',
                'finding': '前五秒较好的打印机与胡椒仍在六百播放以内，皂液泵八个归因关注。',
                'implication': '早段轮速反差之后留固定单侧实验和附着取舍。'}],
                'hypothesis': '从可计数的差异进入结构，再给一个能复述的停轮实验。',
                'verification': '比较抖音 24、72、168 小时五秒和后段留存、收藏、播放和关注。',
                'shot_ids': ['axle', 'held', 'grip']}}
document = {'plan': {'shots': [], 'actions': [], 'narration': []}, 'pacing': {}, 'creative': creative}
labels = {'assembly': '同型四锥齿轮 · 教学剖视', 'straight': '直行 · 两侧同速',
          'turn': '转弯 · 内侧慢，外侧快', 'held': '固定左侧 · 同一载架输入',
          'grip': '单个差速器 · 附着比较示意', 'steering': 'TT-02R A3 替代件 · anjrew / Apache-2.0'}
events = {'axle': [{'ranges': {'left':[.3,1.5], 'right':[1.6,3.8]}}],
          'straight': [{'ranges': {'spider':[-.0001,.0001], 'carrier':[2.,4.]}}],
          'turn': [{'ranges': {'spider':[1.,4.]}}],
          'held': [{'ranges': {'left':[-.0001,.0001], 'carrier':[6.28,6.29], 'right':[12.56,12.58]}}]}
cursor = 0
for index, (slug, seconds, discovery, lines) in enumerate(SHOTS):
    count = seconds*30
    end = cursor+count
    cut = dict(id=slug, frames=count, scene_shot=index, scene_inputs=[
        '../quarter-turn-faucet/scene.py', '../../blender/product_visuals.py'])
    slot = dict(id=slug, start_frame=cursor, end_frame=end, source_start_frame=0)
    if slug in {'axle', 'straight', 'turn', 'held', 'grip'}:
        cut['scene'] = 'scene_reveal.py'
        cut['scene_inputs'].append('scene.py')
    if slug in {'held', 'grip'}:
        cut['scene'] = 'scene_experiment.py'
        cut['scene_inputs'].append('scene_reveal.py')
    if slug == 'steering':
        cut['asset_records'] = ['steering.asset.json']
        cut['scene_inputs'].extend(['../../blender/production_asset.py', '../../mechanical_video_next/asset_import.py'])
    if slug in labels:
        cut['labels'] = [[.35, 5., labels[slug]]]
    if slug == 'held':
        cut['labels'].append([9.28, 15.7, '左轮 0 圈                  壳 1 圈                  右轮 2 圈'])
    if slug == 'grip':
        cut['labels'].append([6., 14.7, '两侧扭矩上限同时降低 · 定性示意'])
    if slug not in {'assembly', 'steering'}:
        cut['mechanics'] = {'evidence': 'research.md'}
        slot['action_views'] = {slug: 0}
        document['plan']['actions'].append(dict(id=slug, start_frame=cursor, end_frame=end,
            source_start_frame=0, source=bind('scene.py'), start_state='同一车轴装配', end_state=discovery,
            curve='等输入与差速的演示约束', constraints='左右轮角平均为载架角。'))
    edit['shots'].append(cut)
    document['plan']['shots'].append(slot)
    for n, (start, last, line) in enumerate(lines):
        ident = f'{slug}-{n}'
        speech = dict(id=ident, text=line, start_frame=cursor+round(start*30),
                      deadline_frame=cursor+round(last*30), knowledge_ids=[slug])
        if ident in breaks:
            speech['subtitles'] = subtitles(line, breaks[ident])
        document['plan']['narration'].append(speech)
    key = shot_signature(HERE, dict(cut, source_start_frame=0), index, '\n'.join(row[-1] for row in lines))
    requirements = {'channels': ['carrier', 'left', 'right', 'spider']}
    if slug in events:
        requirements['source_events'] = [dict(event, hold_frames=2) for event in events[slug]]
    review['shots'][key] = (dict(kind='core', relations={'transmission': requirements}) if 'mechanics' in cut
                            else dict(kind='auxiliary', basis='用分离装配或独立零件定位，推断范围见研究。'))
    observed = cursor + (24 if index else 45)
    document['pacing'][slug] = {'watch_task': discovery, 'mechanical_event': discovery,
        'camera_reason': '保留当前两件运动参照及其相对方向。', 'exit_condition': '当前运动差别出现。',
        'increments': [dict(id=slug, discovery=discovery, evidence='research.md', frames=[observed, end],
                            knowledge_id=slug)], 'observation': [],
        'events': [dict(id=slug+'-answer', kind='answer', description=discovery,
                        frames=[observed, observed+1], opening=index == 0)]}
    cursor = end
document['plan']['frame_count'] = cursor
for name, data in [('edit.json', edit), ('timeline.json', document), ('mechanics-plan.json', review)]:
    writejson(HERE/name, data)
