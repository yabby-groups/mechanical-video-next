"""Build the formal episode inputs using actual CosyVoice sentence durations."""
import argparse
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VOICE = ROOT / 'work/offshore-wind-pitch/voice/audition/timeline.json'
SELECTION = ROOT / 'output/operations/topic-discovery/selected-formal.json'
TITLE = '海上风机遇到大风，怎么反倒可能停下来？'
DOE = 'https://www.energy.gov/eere/wind/inside-wind-turbine-0'
IEA = 'https://www.osti.gov/servlets/purl/1603478'
SHOTS = (
    ('farm', '海面上的三叶风机', '近处风机转慢，后面的风机沿同一方向继续转。', IEA, '图 ES-1，海上风机总成', '海上风机'),
    ('root', '叶根与轮毂连接处', '黄色叶根法兰沿叶展轴转动，轮毂侧金属环保持原位。', DOE, 'Pitch System', '叶根变桨'),
    ('section', '叶片切面和相对来流', '青色来流固定，黄色弦线随翼型转动，夹角改变。', DOE, 'Pitch System，叶片相对来流角', '青色 · 相对来流　　黄色 · 弦线'),
    ('feather', '顺桨方向与整副叶轮', '叶根的桨距变化，伴随转子减速。', DOE, 'Pitch System 与 Brake', '顺桨方向 · 减小转子驱动'),
    ('yaw', '塔顶和机舱', '机舱绕竖直塔轴转向，同时带动整副叶轮。', DOE, 'Yaw System', '偏航 · 整副叶轮转向'),
    ('regulate', '运转中的叶轮', '叶轮仍在转，三个叶根同步调整。', IEA, '第 3.1.1 节，额定以上集体变桨控制', '额定运行区 · 一边转一边调'),
    ('shutdown', '同排风机的不同状态', '满足设定切出条件的示意机组转慢，形态相近的邻机继续转。', IEA, '表 ES-1，切出条件', '切出 · 受控减速'),
    ('return', '海面上的机组远近对照', '整副叶轮的方向和每片叶身的角度可以分别观察。', DOE, 'Yaw System、Pitch System', ''),
)
EVENTS = {
    'farm': [{'pitch': [1.20, 1.24]}],
    'root': [{'pitch': [.06, .09]}, {'pitch': [1.13, 1.17]}],
    'section': [{'pitch': [-.84, -.80]}, {'pitch': [-1.13, -1.10]}],
    'feather': [{'pitch': [1.38, 1.41]}],
    'yaw': [{'heading': [-.65, -.62]}, {'heading': [-.01, .01]}],
    'regulate': [{'pitch': [.61, .70]}],
    'shutdown': [{'pitch': [1.4, 1.43]}],
    'return': [{'pitch': [1.39, 1.41]}],
}


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(line, samples):
    pieces = re.findall(r'[^，。？！、]{1,15}[，。？！、]?', line)
    offset = 0
    result = []
    for piece in pieces:
        result.append(dict(text=piece, offset_samples=round(samples * offset / len(line))))
        offset += len(piece)
    return result


def prepare_audition():
    plan = dict(shots=[], actions=[], narration=[])
    beats = []
    cursor = 0
    for index, line in enumerate((HERE/'narration.txt').read_text().splitlines(), 1):
        segment = f'part-{index}'
        end = cursor + len(line)*13 + 60
        plan['shots'].append(dict(id=segment, start_frame=cursor, end_frame=end, source_start_frame=0))
        plan['narration'].append(dict(id=segment, text=line, start_frame=cursor, deadline_frame=end,
                                     knowledge_ids=[segment], subtitles=captions(line, 3300*len(line))))
        delivery = dict(segment_id=segment, emotion='curious' if index == 1 else 'explanatory')
        if index == 3:
            delivery['take'] = 'section-second-read'
        beats.append(dict(story_purpose=line, segments=[delivery]))
        cursor = end
    plan['frame_count'] = cursor
    work = VOICE.parents[1]
    work.mkdir(parents=True, exist_ok=True)
    writejson(work/'plan.json', plan)
    writejson(work/'direction.json', plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE))


def main(selection):
    audition = json.loads(VOICE.read_text())
    original = {row['id']: row for row in audition['plan']['narration']}
    samples = {row['id']: row['end_sample'] - row['start_sample'] for row in audition['speech']}
    voices = {row['segment_id']: row for row in audition['voice_direction']['segments']}
    selected = json.loads(selection.read_text())['episode_topic_selection']
    research = bind('research.md')
    plan = dict(shots=[], narration=[], actions=[])
    cuts, motion, pacing, discoveries, beats, bindings = [], {}, {}, [], [], []
    cursor = 0
    for index, (sid, target, finding, source, location, label) in enumerate(SHOTS):
        segment = f'part-{index+1}'
        line = original[segment]['text']
        start = cursor + (5 if index else 3)
        speech_end = start + ceil(samples[segment] / 1600) + 7
        end = speech_end + (26 if sid == 'return' else 12)
        count = end - cursor
        # Give the opening an immediate state change, then time each proof to its explanation.
        interval = {
            'farm': (.4, 5.8), 'root': (1.5, 5.2), 'section': (5.0, 9.1),
            'feather': (2.3, 7.0), 'yaw': (3.4, 7.9), 'regulate': (1.2, 7.0),
            'shutdown': (.7, 6.4), 'return': (.3, 5.5),
        }[sid]
        a, b = interval[0], min(interval[1], count/30 - .22)
        relation = 'section' if sid == 'section' else 'turbine'
        plan['narration'].append(dict(id=segment, text=line, start_frame=start, deadline_frame=speech_end,
                                     knowledge_ids=[sid], subtitles=captions(line, samples[segment])))
        plan['shots'].append(dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0, action_views={sid: 0}))
        plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0,
            source=bind('scene.py'), start_state=target, end_state=finding,
            curve='按相应轴插值，以近似过程演示控制关系。',
            constraints='各本地转轴保持同轴，三叶保持等距，叶片集体变桨。'))
        motion[str(index)] = dict(id=sid, motion=[a, b])
        cut = dict(id=sid, scene='scene.py', scene_shot=index, frames=count,
                   scene_inputs=['visual-clock.json', '../../blender/cinematic.py'],
                   mechanics=dict(evidence='research.md'))
        if label:
            cut['labels'] = [[.20, min(3.9, count/30-.17) if sid=='farm' else count/30-.17, label]]
        cuts.append(cut)
        choices = {key: voices[segment][key] for key in ('emotion', 'take') if key in voices[segment]}
        beats.append(dict(story_purpose=line, segments=[dict(segment_id=segment, **choices)]))
        discoveries.append(dict(id=sid, discovery=finding, relevance=target,
                                limitations='比例参考和定性教学重建的边界见本集研究。',
                                evidence=[dict(research, source=source, position=location)]))
        reveal = cursor + min(count-10, round(a*30)+10)
        pacing[sid] = dict(watch_task=target, camera_reason=target, mechanical_event=finding,
            exit_condition='让观众看到变化完成后的状态。', observation=[], events=[],
            increments=[dict(id=sid+'-discovery', knowledge_id=sid, discovery=finding,
                evidence=source+' '+location, frames=[reveal, end-4],
                visual=dict(target=target, action=finding, payoff=finding))])
        channels = ['incidence','pitch'] if relation == 'section' else ['spin','pitch','heading']
        bindings.append((index, cut, line, dict(kind='core', relations={relation: dict(
            channels=channels, source_events=[dict(ranges=x, hold_frames=2) for x in EVENTS[sid]])})))
        cursor = end
    plan['frame_count'] = cursor
    writejson(HERE/'visual-clock.json', motion)
    direction = plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE)
    for row in direction['segments']:
        previous = voices[row['segment_id']]
        for field in ('emotion', 'delivery', 'speed', 'selected_tts', 'tts_parameters', 'engine_controls'):
            if field in previous:
                row[field] = previous[field]
    writejson(HERE/'voice_direction.json', direction)
    creative = dict(question=TITLE, phenomenon='风还在吹，近处转子已经慢下来了。',
        decision='沿叶根找到独立的变桨轴，再把剖面、偏航与运行区间接回海面。',
        research=research, treatment=bind('treatment.md'), discoveries=discoveries, topic_selection=selected,
        selection_domain=dict(primary='工业制造', basis='大型机械与流体控制',
            intended_audience='从公共景观进入工程知识的观众'),
        operations=dict(observations=[dict(source=selected['account_evidence'], location='operating_goal',
            finding='该创作决定由本地账号证据及可核实外部需求共同支持。',
            implication='用可辨识现象打开后续工程发现，检验能否给观看者明确关注理由。')],
            uncertainty='未观察同题同龄作品的频道转化和粉丝分层。',
            hypothesis=selected['decision']['growth_hypothesis'],
            verification=selected['decision']['verification'], shot_ids=['farm','root','section','regulate']))
    writejson(HERE/'timeline.json', dict(plan=plan, creative=creative, pacing=pacing))
    writejson(HERE/'edit.json', dict(title=TITLE, output='海上风机为什么会停下来.mp4',
        composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav', timeline='timeline.json',
        voice_direction='voice_direction.json', preview_step=4, visual_pipeline=1, shots=cuts))
    writejson(HERE/'mechanics-plan.json', dict(evidence=research,
        verifier_sha256=filehash(HERE/'mechanics_review.py'),
        claims={
            'turbine': dict(source=DOE, quote='三片叶根各沿自身展向轴转动，改变桨距角。',
                            expectation='轮毂上三个叶根的展向轴固定，三叶角度一致，偏航绕塔顶。'),
            'section': dict(source=DOE, quote='转动弦线说明相对来流与弦线的夹角会改变。',
                            expectation='弦线转动，示意来流箭头在同一来流方向保持固定。'),
        },
        shots={shot_signature(HERE, dict(cut, source_start_frame=0), index, line): row
               for index, cut, line, row in bindings}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audition', action='store_true', help='Prepare the joint plan for CosyVoice synthesis')
    parser.add_argument('--selection', type=Path, default=SELECTION, help='Archived produce --next-topic result')
    arguments = parser.parse_args()
    if arguments.audition:
        prepare_audition()
    else:
        main(arguments.selection)
