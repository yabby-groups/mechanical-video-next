"""Picture and speech plan for the original floor-pump episode."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = '打气筒往上拉，为什么轮胎里的气不会被抽走？'
SPECS = (
    ('use', 8, ('打气筒往下一压，空气进了车胎。', '那往上拉，怎么没把这口气抽回来？'),
     'T形手柄、软管和阀嘴', '手柄压下又拉起，软管始终接在轮胎上。'),
    ('seal', 11, ('先只看里面。活塞边上一圈密封，把空气留在下方。', '越往下压，同一团空气占的地方越小，压力就升高。'),
     '橙色密封圈下方的蓝色空气', '同一批示踪粒子随可用体积缩小而变密。'),
    ('threshold', 9, ('但你一开始压，气还没进去。', '等筒里的气压高过轮胎，空气才顶开单向阀。'),
     '泵腔、阀瓣和轮胎侧', '压缩先发生，随后阀瓣离座、空气示踪粒子通过。'),
    ('refill', 9, ('往上拉，筒内气压降下来。出口阀关住，胎里的气回不来。', '此时外面的空气补进筒里，等下一次下压。'),
     '出口和教学进气支路', '阀瓣先闭合，粒子从外界进入扩大的泵腔。'),
    ('without-check', 10, ('假如把出口止回去掉呢？两边都是同样的回拉动作。', '右边没有这道门，原来送出去的气，现在又倒流回来。'),
     '同视角两套筒体与并排气路', '右边移开阀瓣后反向进气，左边阀瓣关闭且轮胎侧保持。'),
    ('pressure', 10, ('胎压越高，筒里的气就得压得更紧。', '所以同一把打气筒，越往后压起来往往越费劲。'),
     '同位移下的开阀时机', '低回压侧较早打开，高回压侧继续压缩才打开。'),
    ('result', 9, ('每趟多送一口气。打到多少，看胎压表。', '下压是送气，回拉是在给下一趟装气。'),
     '车轮旁的泵与底座压力表', '完整泵送回合与表针增量同框。'),
)


def binding(name):
    return {'path': name, 'sha256': filehash(HERE / name)}


def scene_for(sid):
    return 'scene_return.py' if sid == 'refill' else 'scene.py'


def picture_and_speech(*, actions=False):
    plan = dict(shots=[], actions=[], narration=[])
    cursor = 0
    for sid, seconds, lines, target, change in SPECS:
        end = cursor + seconds * 30
        shot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        if actions:
            shot['action_views'] = {sid: 0}
            plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end,
                                        source_start_frame=0, source=binding(scene_for(sid)),
                                        start_state=target, end_state=change,
                                        curve='按同一源动作时钟运行', constraints='核对活塞、阀瓣和方向状态'))
        plan['shots'].append(shot)
        first_end = cursor + round({'seal': 5.55, 'refill': 4.8, 'without-check': 5.05, 'result': 4.45}.get(sid, seconds / 2) * 30)
        for index, (line, start, deadline) in enumerate(zip(
                lines, (cursor + 6, first_end), (first_end, end - 4), strict=True), 1):
            plan['narration'].append(dict(id=f'{sid}-{index}', text=line, knowledge_ids=[sid],
                                          start_frame=start, deadline_frame=deadline))
        cursor = end
    plan['frame_count'] = cursor
    return plan


NASA = 'https://www.grc.nasa.gov/www/k-12/airplane/aboyle.html'
PARK = 'https://www.parktool.com/en-us/product/home-mechanic-floor-pump-pfp-8'
VALVES = 'https://tameson.com/pages/check-valves'
PRESSURE = 'https://openstax.org/books/college-physics-2e/pages/11-3-pressure'
FINDINGS = {
    'seal': ('密封留住一团空气，活塞往下缩小容积，筒内气压升高。', NASA, '正文 Boyle’s Law 与被活塞封住的定量气体',
             '解释下压如何变成更高气压。', '这个压力积累后，空气才能跨过出口。', [2, 7.2]),
    'threshold': ('排气需要筒内和下游之间有足够的开启压差。', VALVES, 'Working principle / Cracking pressure',
                  '解释为什么压了半程仍可能没有送气。', '压差方向在回拉时反转，下一段看阀门如何响应。', [3, 7.7]),
    'refill': ('回程封住反向出口，扩大的泵腔从外界补气。', VALVES, 'Working principle / Resealing pressure；结合活塞腔容积变化',
               '回答开头的疑问并说清上提的用途。', '已经看见阀门关闭，可以有控制地去掉它。', [.45, 7.45]),
    'without-check': ('同样回拉时，移走教学模型唯一的出口止回阀会允许倒流。', VALVES, 'Purpose / Resealing pressure，模型推演',
                      '把止回阀的贡献从其它结构中隔离出来。', '阀门由压差驱动，下一段只改下游压力。', [.40, 7.7]),
    'pressure': ('更高的下游压力意味着要建立更高的筒内压力，等截面下压所需力上升。', PRESSURE, 'Pressure is force per unit area；结合开阀压差',
                 '解释打到后面常常更费劲。', '回到整机，手感提供现象，表针提供读数。', [2.8, 7.9]),
    'result': ('底座压力表让用户读取胎压。', PARK, 'Details / easy-to-read gauge',
               '把解释接回给轮胎充气时可实际使用的反馈。', '回到同一辆车的操作，用上行和下行合上整个循环。', [1.4, 7.3]),
}

EVENTS = {
    'use': [{'piston': [6.36,6.401]}, {'piston': [1.149,1.19]}, {'piston': [6.36,6.401]}],
    'seal': [{'piston': [6.36,6.401]}, {'piston': [2.81,2.89]}],
    'threshold': [{'piston': [4.1,4.9], 'gate': [-.001,.001], 'outlet': [0,0]},
                  {'gate': [.28,.291], 'outlet': [1,1]}],
    'refill': [{'piston': [1.149,1.155], 'gate': [.28,.291], 'intake': [-.001,.001]},
               {'piston': [1.166,1.19], 'gate': [.25,.291], 'intake': [-.001,.001]},
               {'piston': [1.37,1.51], 'gate': [-.001,.001], 'intake': [-.001,.001]},
               {'gate': [-.001,.001], 'intake': [.25,.261], 'outlet': [0,0]}],
    'without-check': [{'other_removed': [-.001,.001]},
                      {'other_removed': [.53,.541], 'other_outlet': [1,1], 'outlet': [0,0]}],
    'pressure': [{'gate': [.28,.291], 'other_gate': [-.001,.001]},
                 {'gate': [.28,.291], 'other_gate': [.28,.291]}],
    'result': [{'piston': [6.36,6.401]}, {'piston': [1.149,1.19]}, {'piston': [6.36,6.401]}],
}

LABELS = {
    'use': '自行车落地打气筒',
    'seal': '原理示意　·　活塞与密封',
    'threshold': '原理示意　·　蓝点表示气流',
    'refill': '原理示意　·　从外界补气',
    'without-check': '原理对照　·　左 有止回　／　右 移去唯一止回阀',
    'pressure': '原理对照　·　左 较低胎压　／　右 较高胎压',
    'result': '胎压表　·　读数示意',
}


def build():
    plan = picture_and_speech(actions=True)
    research = binding('research.md')
    discoveries, sections, pacing, cuts = [], [], {}, []
    verification = dict(evidence=research, verifier_sha256=filehash(HERE / 'mechanics_review.py'),
                        claims={'pneumatic': dict(source=VALVES,
                            quote='活塞带动密封沿筒内往复，出口开启后才显示流向下游的标记',
                            expectation='验证封闭行程、阀的开闭、流向时序和对照中的共同活塞位移。')}, shots={})
    for i, ((sid, seconds, lines, target, change), slot) in enumerate(zip(SPECS, plan['shots'], strict=True)):
        start, end = slot['start_frame'], slot['end_frame']
        scene = scene_for(sid)
        inputs = ['../quarter-turn-faucet/scene.py', '../../blender/cinematic.py']
        if scene != 'scene.py':
            inputs.append('scene.py')
        cut = dict(id=sid, scene=scene, scene_shot=i, frames=end-start,
                   scene_inputs=inputs,
                   labels=[[.12, seconds-.1, LABELS[sid]]], mechanics={'evidence': research['path']})
        cuts.append(cut)
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), i, '\n'.join(lines))
        events = [dict(ranges=readings, hold_frames=2) for readings in EVENTS[sid]]
        verification['shots'][signature] = dict(kind='core', relations={'pneumatic': dict(
            channels=sorted({name for row in EVENTS[sid] for name in row}), source_events=events)})
        notes = dict(watch_task=target, camera_reason='保留当前部件和参照状态。', mechanical_event=change,
                     exit_condition='本段可见状态变化完成。', increments=[], observation=[], events=[])
        pacing[sid] = notes
        if sid not in FINDINGS:
            notes['observation'].append(dict(frames=[start, end], task=target, evidence=change))
            continue
        fact, source, location, why, connection, span = FINDINGS[sid]
        discoveries.append(dict(id=sid, discovery=fact, relevance=why,
                                limitations='外观参照 PFP-8，内部按定性教学模型表达。',
                                evidence=[dict(research, source=source, position=location)]))
        sections.append(dict(discovery=sid, why=why, connection=connection, reveal=dict(
            shot=sid, frames=[start+round(value*30) for value in span], target=target,
            action=change, action_id=sid)))
    writejson(HERE / 'treatment.json', dict(question=TITLE, sections=sections,
              modes=['问题驱动', '渐进构建', '反事实演示', '方案对比', '因果追踪']))
    creative = dict(question=TITLE, phenomenon='手柄下压送气，上拉时轮胎保持充气。',
                    decision='从整机进入密封的空气，再逐步建立出口和进气，比较撤去止回与改变下游压力。',
                    research=research, treatment=binding('treatment.json'), discoveries=discoveries,
                    selection_domain=dict(primary='精巧日常机构', basis='正排量压缩与压差止回',
                                          intended_audience='用过自行车打气筒的人'),
                    operations=dict(observations=[], uncertainty='缺少这一题的历史粉丝或非粉丝响应数据。',
                        hypothesis='用同动作的阀门对照承接回程解释，增加观众可复述的理解。',
                        verification='投稿后以抖音同龄曲线比较反事实段前后留存，记录收藏、评论和归因关注。',
                        shot_ids=['refill', 'without-check', 'pressure']))
    writejson(HERE / 'timeline.json', dict(plan=plan, pacing=pacing, creative=creative))
    writejson(HERE / 'edit.json', dict(title=TITLE, output='自行车打气筒.mp4', composition='ffmpeg',
              bgm='assets/audio/bgm/君哥拆机器-V7.wav', timeline='timeline.json', preview_step=5, shots=cuts))
    writejson(HERE / 'mechanics-plan.json', verification)


if __name__ == '__main__':
    build()
