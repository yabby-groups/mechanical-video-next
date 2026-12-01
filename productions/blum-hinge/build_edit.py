"""Build this episode's normal edit, timeline and evidence bindings."""

from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

episode = Path(__file__).resolve().parent
source = 'https://www.blum.com/xk/en/products/hingesystems/clip-top-blumotion/overview/'
shots = [
    ('cabinet', 6.2, '柜门打开后，门边绕开柜体的前角',
     [(0.15, 5.8, '柜门明明贴着柜体，打开的时候，门边怎么绕过这个角？')]),
    ('cup', 7.6, '柜侧的底座和门里的铰杯被两条支链连在一起',
     [(0.10, 3.65, '看这个藏在门后的铰链。'),
      (3.80, 7.55, '一边固定在柜体上，另一边嵌在门板里。')]),
    ('links', 8.6, '两个装在不同位置的支点一起改变门板的方向和位置',
     [(0.15, 3.90, '放慢看，柜体这一侧有两个支点。'),
      (4.05, 8.59, '两片连杆一起摆，门边转动的时候，也会跟着挪动。')]),
    ('compare', 9.8, '同一门边在两种机构下走不同的扫掠路径',
     [(0.1, 4.45, '左边用图里这个固定轴，门边会扫进柜角。'),
      (4.65, 9.6, '右边的连杆让门边换了一条路，从柜角旁边绕过去。')]),
    ('fit', 6.8, '回到真实安装语境，避让受安装尺寸影响',
     [(0.14, 6.65, '所以换厚门时，要一起核对铰链的安装位置和厂家的净空表。')]),
]


def bind(name):
    return {'path': name, 'sha256': filehash(episode / name)}


question = '柜门明明贴着柜体，打开的时候，门边怎么绕过这个角？'
edit = dict(title=question, output='柜门怎么绕开柜角.mp4', composition='ffmpeg',
            timeline='timeline.json', bgm='assets/audio/bgm/君哥拆机器-V7.wav',
            preview_step=5, shots=[])
document = {'plan': {'shots': [], 'actions': [], 'narration': []}, 'pacing': {}, 'creative': {
    'phenomenon': shots[0][2], 'question': question,
    'decision': '用真实安装照确定材质和柜口参照。从整机进入铰杯，再用可跟踪的门边轨迹对照。',
    'research': bind('research.md'),
    'selection_domain': {'primary': '家具五金和运动转换',
                         'basis': '门边位置随四杆机构转动而变化',
                         'intended_audience': '遇到柜门擦边或对隐藏铰链好奇的观众'},
    'operations': {'observations': [], 'uncertainty': '柜门避让的直接受众需求 UNKNOWN。',
                   'hypothesis': '先让观众看到实际柜角，随后从局部轨迹得到第二个答案。',
                   'verification': '观察抖音同龄播放、五秒留存、后段留存及收藏。'},
}}
mechanics = {
    'evidence': bind('research.md'), 'verifier_sha256': filehash(episode / 'mechanics_review.py'),
    'claims': {'linkage': {'source': source, 'quote': '新转点使门在打开时避开柜体前缘',
                           'expectation': '允许门板平移和转动。教学机构的铰点共轴，门边避开柜体。'}},
    'shots': {},
}
cursor = 0
for index, (name, duration, discovery, narration) in enumerate(shots):
    count = round(30 * duration)
    end = cursor + count
    cut = dict(id=name, frames=count, scene_shot=index,
               scene_inputs=['kinematics.py', '../quarter-turn-faucet/scene.py',
                             '../../blender/product_visuals.py'],
               mechanics={'evidence': 'research.md'})
    if name == 'links':
        cut['labels'] = [[.5, 3.7, '四杆机构 · 定性示意']]
    if name == 'compare':
        cut['labels'] = [[.15, 9.75, '设定单轴位置                 四杆避让（定性示意）']]
    edit['shots'].append(cut)
    document['plan']['shots'].append(dict(id=name, start_frame=cursor, end_frame=end,
                                          source_start_frame=0, action_views={name: 0}))
    document['plan']['actions'].append(dict(id=name, start_frame=cursor, end_frame=end,
                                             source_start_frame=0, source=bind('kinematics.py'),
                                             start_state='当前安装状态', end_state=discovery,
                                             curve='连续四杆闭合解', constraints='铰点共轴，门边避开柜角。'))
    for n, (first, last, text) in enumerate(narration):
        document['plan']['narration'].append(dict(id=f'{name}-{n}', text=text,
                                                  start_frame=cursor + round(first * 30),
                                                  deadline_frame=cursor + round(last * 30),
                                                  knowledge_ids=[name]))
    rule = {'channels': ['pin_error', 'clearance']}
    if name == 'compare':
        rule['channels'] += ['fixed_edge_x', 'fixed_edge_y']
        rule['source_events'] = [{'ranges': {'fixed_edge_x': [-.40, -.05], 'fixed_edge_y': [.035, .24]},
                                  'hold_frames': 2}]
    key = shot_signature(episode, dict(cut, source_start_frame=0), index,
                         '\n'.join(text for _, _, text in narration))
    mechanics['shots'][key] = {'kind': 'core', 'relations': {'linkage': rule}}
    event_frame = cursor + min(22, count-1)
    document['pacing'][name] = {
        'watch_task': discovery, 'mechanical_event': discovery,
        'camera_reason': '留出柜角、门边和当前动作所需的空间。',
        'exit_condition': '解释所需的安装参照或轨迹已经出现。',
        'increments': [dict(id=name, discovery=discovery, evidence='research.md',
                            frames=[event_frame, end], knowledge_id=name)],
        'observation': [],
        'events': [dict(id=name+'-answer', kind='answer', description=discovery,
                        frames=[event_frame, event_frame+1], opening=index < 2)],
    }
    cursor = end
document['plan']['frame_count'] = cursor
writejson(episode / 'edit.json', edit)
writejson(episode / 'timeline.json', document)
writejson(episode / 'mechanics-plan.json', mechanics)
