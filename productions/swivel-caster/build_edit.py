"""Author the complete caster episode on one picture and action clock."""
from math import atan, exp, pi, tan
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import ENGINE, load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
SOURCE = 'https://www.blickle.com/guide/basic-information-definitions'
BRACKET = 'https://www.blickle.com/guide/bracket-types'
SHOTS = (
    ('cart', 300, '使用', '胎面和车底同时入画，先看轮叉自己转向',
     ('推车一走，底下的脚轮为什么先拐一下？', '仔细看，车还在直走，轮叉已经自己摆正。')),
    ('axes', 276, '整机细节', '看清两个互相垂直的转轴',
     ('轮子绕横轴滚，整个叉架还能绕竖轴转。', '从上面看，两根轴隔着一小段距离。')),
    ('bearing', 315, '轴向拆解', '沿安装轴拉开可见的滚动支撑',
     ('沿着竖轴拆开，上面这块板固定在车底。', '两道滚珠支住转盘，下面的叉架就能转。')),
    ('contact', 282, '接触近景', '从胎面接地点看横向约束',
     ('轮子容易向前滚，侧着走却得蹭过地面。', '车底一拉，错开的轮子就被带着转过去。')),
    ('reverse', 312, '俯视回转', '看轮轴绕过支点并重新跟随',
     ('反过来推，轮子会绕到转轴的另一边。', '车子还在一条直线上，轮轴却画出一个弯。')),
    ('compare', 336, '同条件实验', '同轮径和直线行程下比较两种偏心',
     ('两只一样大的轮子，只改两根轴的间距。', '走过同一段路，下方短偏心的先摆正。')),
    ('return', 288, '回到用途', '区分前侧可转轮与后侧定向轮',
     ('这边能转向，另一头用的是定向轮。', '转向的轮子跟着走，定向的轮子稳住方向。')),
)


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def build():
    research = bind('research.md')
    source = bind('scene.py')
    edit = dict(title='推车掉头，为什么轮子会先拐一下？', output='推车掉头为什么轮子先拐一下.mp4',
                composition='ffmpeg', timeline='timeline.json', voice_direction='voice_direction.json',
                bgm='assets/audio/bgm/君哥拆机器-V7.wav', preview_step=5, shots=[])
    plan = dict(frame_count=sum(row[1] for row in SHOTS), shots=[], actions=[], narration=[])
    creative = dict(phenomenon='推车直走时脚轮会摆正', question=edit['title'],
                    decision='从使用进入拆解、接触、回转和对照，回到推车上的选择。',
                    research=research, treatment=bind('treatment.md'),
                    operations=dict(observations=[], uncertainty='未取得同题作品和本集粉丝分层数据。',
                                    hypothesis='会转的轮轴能让观众从可见异常理解脚轮偏心。',
                                    verification='记录前两秒和五秒留存及转向段落反馈。', shot_ids=['cart','reverse']),
                    discoveries=[])
    review = dict(evidence=research, verifier_sha256=filehash(HERE / 'mechanics_review.py'),
                  claims={'caster': dict(source=SOURCE, quote='轮轴随叉架绕竖直轴旋转，轮子另绕水平轮轴滚动',
                                         expectation='固连的轮叉支点和偏心保持，轮子接地点高度保持。')},
                  shots={})
    cursor = 0
    pacing, beats = {}, []
    for number, (name, count, method, watch, lines) in enumerate(SHOTS):
        end = cursor + count
        cut = dict(id=name, scene_shot=number, frames=count, mechanics={'evidence': 'research.md'},
                   scene_inputs=['../quarter-turn-faucet/scene.py', '../../blender/cinematic.py',
                                 '../../blender/product_stage.py', '../../blender/product_visuals.py',
                                 '../../blender/observation_path.py'])
        if name in ('cart','bearing','compare'):
            titles = {'cart': '推车的万向脚轮', 'bearing': '双滚道装配 · 示意', 'compare': '上：长偏心　下：短偏心 · 定性试验'}
            cut['labels'] = [[.22,3.35,titles[name]]]
        edit['shots'].append(cut)
        plan['shots'].append(dict(id=name, start_frame=cursor, end_frame=end, source_start_frame=0,
                                  action_views={name: 0}))
        plan['actions'].append(dict(id=name, start_frame=cursor, end_frame=end, source_start_frame=0,
                                    source=source, start_state='镜头内的起始结构与方向',
                                    end_state='转向、工作关系或拆解位置可见', curve='独立原生三维轨迹',
                                    constraints='平地理想滚动或明确标识的装配和试验示意'))
        events = []
        ingredients = []
        point = []
        for i, (start, stop) in enumerate(((cursor+5, cursor+count//2-5), (cursor+count//2, end-8))):
            key = f'{name}-{i+1}'
            line = lines[i]
            plan['narration'].append(dict(id=key, start_frame=start, deadline_frame=stop,
                                          text=line, knowledge_ids=[key]))
            creative['discoveries'].append(dict(id=key, discovery=line, relevance=watch,
                                                limitations='参考 LE 系列的定性重建，不提供实测性能。',
                                                evidence=[dict(research, source=BRACKET if name == 'bearing' else SOURCE,
                                                               position='LE 叉架与双滚道' if name == 'bearing' else '转向轴、轮轴和 F 偏心距离')]))
            ingredients.append(dict(id=key, discovery=line, evidence='research.md', knowledge_id=key,
                                    frames=[start,stop], speech_id=key,
                                    visual=dict(target=watch, action=method, payoff=line, action_id=name)))
            point.append(dict(segment_id=key))
        beats.append(dict(story_purpose=watch, emotion={
            'cart':'curious','reverse':'surprised','compare':'confident','return':'reflective'
        }.get(name, 'explanatory'), emotion_intensity=.32, segments=point))
        pacing[name] = dict(watch_task=watch, camera_reason=method, exit_condition='目标关系进入可读位置',
                            mechanical_event=watch, increments=ingredients, events=events, observation=[])
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), number, '\n'.join(lines))
        conditions = {
            'cart': [{'ranges': {'yaw':[1.42,1.45]}}, {'ranges': {'yaw':[0,.045]}}],
            'reverse': [{'ranges': {'yaw':[5.9,6.0]}}, {'ranges': {'yaw':[3.28,3.35]}}],
        }.get(name, [])
        review['shots'][signature] = dict(kind='core', relations={'caster': dict(
            channels=['yaw','height','roll','distance'], source_events=conditions)})
        cursor = end
    reverse = next(row for row in plan['shots'] if row['id'] == 'reverse')
    local_frame = 106

    def turn_at(frame):
        u = (frame / 30 - .55) / (6.75 - .55)
        travelled = 3.55 * u * u * (3 - 2 * u)
        return pi + 2 * atan(tan((pi - .32) / 2) * exp(-travelled / .83))

    def bounds(value):
        return [value - .00001, value + .00001]

    start = reverse['start_frame'] + local_frame
    sounds = [dict(action_id='reverse', kind='slide', start_frame=start, end_frame=start+3,
                   event='回转中的脚轮滚过俯视画面，短提示音为合成拟音',
                   witness={'channel':'review.caster.yaw',
                            'previous_range':bounds(turn_at(local_frame - 1)),
                            'range':bounds(turn_at(local_frame))})]
    direction = plan_direction(plan, beats, load_profile(), ENGINE, source_root=HERE)
    revised = dict(edit, output='推车掉头为什么轮子先拐一下-复修.mp4',
                   shots=[dict(cut) for cut in edit['shots']])
    for index in (0, 2, 4, 5):
        cut = revised['shots'][index]
        original = shot_signature(HERE, dict(cut, source_start_frame=0), index, '\n'.join(SHOTS[index][-1]))
        cut.update(scene='scene_repair.py', scene_inputs=['scene.py', *cut['scene_inputs']])
        repaired = shot_signature(HERE, dict(cut, source_start_frame=0), index, '\n'.join(SHOTS[index][-1]))
        review['shots'][repaired] = review['shots'][original]
    formal = dict(revised, output='推车掉头为什么轮子先拐一下-视觉V3.mp4')
    for name, obj in [('edit-repaired.json', revised), ('edit.json', formal), ('edit-initial.json', edit), ('timeline.json', dict(plan=plan, creative=creative, pacing=pacing, sounds=sounds)),
                      ('voice_direction.json', direction), ('mechanics-plan.json', review)]:
        writejson(HERE / name, obj)


if __name__ == '__main__':
    build()
