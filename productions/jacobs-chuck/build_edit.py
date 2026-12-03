"""Build the authored cut, independent narration and source-reviewed motion binding."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

from .story import SHOTS

HERE = Path(__file__).resolve().parent
TITLE = '三个夹爪，怎么把钻头夹在正中心？'


def bind(path):
    return {'path': path, 'sha256': filehash(HERE / path)}


edit = dict(title=TITLE, output='三个夹爪怎么把钻头夹在正中心.mp4', composition='ffmpeg',
            timeline='timeline.json', voice_direction='voice_direction.json', bgm='assets/audio/bgm/君哥拆机器-V7.wav', preview_step=5, shots=[])
review = {
    'evidence': bind('research.md'), 'verifier_sha256': filehash(HERE / 'mechanics_review.py'),
    'claims': {'chuck': {
        'source': 'https://www.jacobschuck.com/uploads/ueditor/file/20200604/1591240255333432.pdf',
        'quote': '图 G 及正文说明三爪螺纹位置不同，按正确顺序装回，闭合时检查三爪等高。',
        'expectation': ('旋转的螺母与三个不同牙位的爪保持啮合，三个斜孔约束同步滑移。'
                        '闭合时三个爪的径向抓持面在同一半径，对模型圆柱产生三处接触。'),
    }},
    'shots': {},
}
strategy = {
    'topic': 'jacobs-chuck', 'mode': 'exploration', 'decided_at': '2026-12-02T23:27:00+08:00',
    'stock_hypothesis': '棘轮扳手和滑轨的观众可能关注熟悉操作背后的隐藏传力。',
    'growth_hypothesis': '台钻换钻头和三个爪同步合拢提供一个非粉丝也好识别的问题。',
    'verification': '按抖音 24、72、168 小时检查五秒和后段留存、均播、收藏、分享和归因关注。',
    'uncertainty': '最新可用复盘采于 12 月 1 日。本题粉丝与非粉丝分层需求和转化未知。',
    'compared': [
        {'topic': 'jacobs-chuck', 'content': '三爪同步向心并保留轴心，后段有三爪螺纹错位。',
         'feasibility': '6A-33 实物和 Jacobs 维修手册可交叉核对。', 'disposition': '制作本集。'},
        {'topic': 'printer-bed-contact', 'content': '喷嘴碰到热床时，力如何触发检测。',
         'feasibility': '仍需用同一版喷头确认传感路径和触发示意。', 'disposition': '与近期数码片交错。'},
        {'topic': 'torque', 'content': '扭矩扳手咔嗒后继续用力会怎样。',
         'feasibility': '关键同柄内部与低档实拍仍待补。', 'disposition': '留待补齐同件资料。'},
    ],
}
creative = {
    'phenomenon': SHOTS[0][2], 'question': TITLE,
    'decision': '从用钥匙夹紧钻头开始，同根轴上逐层揭开螺母和斜孔，最后对照粗细与三爪相位。',
    'research': bind('research.md'), 'treatment': bind('treatment.md'),
    'selection_domain': {'primary': '五金工具',
                         'basis': '台钻夹头以同一个螺母驱动三路斜向滑移',
                         'intended_audience': '见过换钻头，也想看夹头里面如何自动对中的观众'},
    'topic_selection': {'decision': strategy},
    'operations': {'observations': [{
        'source': bind('../../docs/plans/operations-growth-review-20261201.md'),
        'location': '12 月 1 日逐篇表现',
        'finding': '打印机和胡椒的前五秒高于历史过线中位数，播放仍在六百以下。',
        'implication': '前四秒给三爪夹住的画面，后段独立解释三爪错齿。'
    }], 'hypothesis': '用同机位的夹紧结果引出问题，后段给有用途的装配相位发现。',
        'verification': '抖音同龄看前 5 秒、后段留存、收藏、分享及千播归因关注。',
        'shot_ids': ['close', 'diameters', 'phase']},
}
document = {'plan': {'shots': [], 'actions': [], 'narration': []}, 'pacing': {}, 'creative': creative}
labels = {
    'close': [[.25, 4.4, '台钻的三爪夹头']],
    'reveal': [[.25, 4.1, '夹头钥匙  →  外齿圈'], [6.0, 9.78, '两半螺母']],
    'thread': [[2.35, 9.1, '局部剖视  ·  螺母内螺纹']],
    'guide': [[2.1, 9.65, '沿斜孔前进  ·  同时向内']],
    'diameters': [[.1, 2.95, '粗钻柄'], [6.06, 9.86, '细钻柄  ·  轴心位置相同']],
    'phase': [[1.45, 6.15, '三只夹爪的牙位各有偏移'], [7.03, 11.68, '按顺序装回，爪尖才能齐平']],
    'answer': [[.17, 4.87, '同一个螺母  ·  同时带动三只夹爪']],
}
discoveries = {'close': 90, 'reveal': 221, 'thread': 193, 'guide': 209,
               'diameters': 258, 'phase': 159, 'answer': 130}
advances = {'close': [0,.64], 'reveal': [.64,0], 'thread': [0,.64], 'guide': [.64,0,.64],
            'diameters': [.64,0,.91], 'phase': [.91], 'answer': [.91,0,.91]}
cursor = 0
for index, (slug, seconds, discovery, lines) in enumerate(SHOTS):
    if slug == 'phase':
        lines = [lines[0], (3.49, *lines[1][1:]),
                 (7.71, 11.94, '三只爪的牙槽也错开。装对位置，爪尖才齐平。')]
    count = seconds*30
    end = cursor+count
    cut = dict(id=slug, frames=count, scene_shot=index, labels=labels[slug],
               scene_inputs=['motion.py', 'story.py', '../quarter-turn-faucet/scene.py',
                             '../../blender/product_visuals.py'],
               mechanics={'evidence': 'research.md'})
    if index >= 4:
        cut['scene'] = 'scene_comparison.py'
        cut['scene_inputs'].append('scene.py')
    slot = dict(id=slug, start_frame=cursor, end_frame=end, source_start_frame=0,
                action_views={slug: 0})
    edit['shots'].append(cut)
    document['plan']['shots'].append(slot)
    document['plan']['actions'].append(dict(id=slug, start_frame=cursor, end_frame=end,
        source_start_frame=0, source=bind(cut.get('scene', 'scene.py')), start_state='夹头、三爪与可辨认的固定主轴',
        end_state=discovery, curve='螺母转角与沿斜孔的三爪行程同步',
        constraints='三爪沿周向等分的三个斜孔滑移，螺母绕固定轴线转动。'))
    for i, (start, last, line) in enumerate(lines):
        document['plan']['narration'].append(dict(id=f'{slug}-{i}', text=line, knowledge_ids=[slug],
            start_frame=cursor+round(30*start), deadline_frame=cursor+round(30*last)))
    signature = shot_signature(HERE, dict(cut, source_start_frame=0), index,
                               '\n'.join(line for _, _, line in lines))
    requirements = {'channels': ['advance', 'tip_radius', 'thread_gap', 'shank_gap', 'separation'],
                    'source_events': [{'ranges': {'advance': [advance-.003, advance+.003]},
                                       'hold_frames': 2} for advance in advances[slug]]}
    review['shots'][signature] = dict(kind='core', relations={'chuck': requirements})
    answer = cursor+discoveries[slug]
    document['pacing'][slug] = {
        'watch_task': discovery, 'mechanical_event': discovery,
        'camera_reason': '让操作件、机械界面和本段固定参照同框。',
        'exit_condition': '看清本段零件的相对运动与结果。',
        'increments': [dict(id=slug, discovery=discovery, evidence='research.md',
                            frames=[answer,end], knowledge_id=slug)],
        'observation': [],
        'events': [dict(id=slug+'-answer', kind='answer', description=discovery,
                        frames=[answer,answer+1], opening=index == 0)]}
    cursor = end
document['plan']['frame_count'] = cursor
for name, value in [('edit.json', edit), ('timeline.json', document), ('mechanics-plan.json', review)]:
    writejson(HERE / name, value)
(HERE / 'narration.txt').write_text('\n\n'.join(
    '\n'.join(row['text'] for row in document['plan']['narration'] if row['knowledge_ids'] == [slug])
    for slug, *_ in SHOTS) + '\n')
