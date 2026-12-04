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
TITLE = '一根唱针，怎么读出左右两个声道？'
GROOVE = 'https://pspatialaudio.com/stylus_grooves.htm'
STEREO = 'https://www.aardvarkmastering.com/riaa.htm'
EDISON = 'https://cylinders.library.ucsb.edu/history-tinfoil.php'
CARTRIDGE = 'https://www.audio-technica.co.jp/product/AT-VM95E'
SHOTS = (
    ('turntable', '左声道：低音     右声道：铃声', '针尖只接触盘面一处，两个声道可以分别响起', GROOVE, 'Stereo gramophone records', .14),
    ('spiral', '沿同一条螺旋向内', '盘面多圈纹路展开为一条螺旋', GROOVE, 'The groove, the modulations and the stylus', .44),
    ('foil', '1877 年锡箔留声机 · 原理重建', '膜片带动刻针，锡箔重新经过针下时反向驱动膜片', EDISON, 'Tinfoil Recordings', .44),
    ('mono', '横向刻录 · 单声道', '沟槽左右摆动，带针横向走', GROOVE, 'The groove of a mono record', .35),
    ('axes', '教学比较 · 横向／上下', '旧横向读法分别观察台架上的两种输入，只得到一路', GROOVE, 'Mono lateral and stereo vertical modulation', .46),
    ('left', '45°／45° · 左声道单独输入', '针沿左轴振动，右轴上的投影为零', STEREO, 'Stereophonic disc recording standard', .52),
    ('sum', '同相／反相 · 定性示意', '两边同相时横向摆，反相时上下动', STEREO, 'Stereophonic disc recording standard', .59),
    ('room', '同一信号送入两只音箱', '人声始终送进两个音箱，横向运动承载合成分量', STEREO, 'Stereophonic disc recording standard', .44),
    ('pickup', '双动磁唱头 · 原理剖视', '针尖、小杆和磁体一起摆动，线圈留在壳体内', CARTRIDGE, 'VM型・ステレオカートリッジ', .40),
    ('radius', '同一转速、同一频率 · 定性对比', '同时间同峰数，内圈波纹更密', GROOVE, 'Resolution at inner and outer grooves', .50),
    ('return', '两路声音，共用一条沟槽', '低音、铃声先分后合，实际立体声和针尖同镜', CARTRIDGE, 'VM型・ステレオカートリッジ', .65),
)
CORE = {
    'turntable': ('playback', [{'contact': [.99, 1.01]}]),
    'return': ('playback', [{'contact': [.99, 1.01]}]),
    'mono': ('groove', [{'dx': [.16, 1.0], 'dz': [-.01, .01]}]),
    'left': ('groove', [{'left': [.16, 1.0], 'right': [-.01, .01]}]),
    'sum': ('groove', [{'dx': [.16, 1.0], 'dz': [-.01, .01]},
                       {'dx': [-.01, .01], 'dz': [.16, 1.0]}]),
    'pickup': ('pickup', [{'travel': [.08, .30]}]),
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
    research = bind('research.md') if not audition else dict(path='research.md')
    blocks = (HERE / 'narration.txt').read_text().strip().split('\n\n')
    plan = dict(shots=[], actions=[], narration=[])
    sounds = []
    cuts, pacing, discoveries, beats, clock = [], {}, [], [], {}
    review = dict(evidence=research, shots={}, claims={
        'groove': dict(source=STEREO, quote='Standards for Stereophonic Disc Records',
                       expectation='The 45-degree walls remain orthogonal and jointly translate the stylus. One-channel, common and difference motion follow the depicted directions.'),
        'playback': dict(source=GROOVE, quote='Stylus rides in the groove',
                         expectation='Stylus enters the record band and stays on the playing surface.'),
        'pickup': dict(source=CARTRIDGE, quote='Dual Moving Magnet',
                       expectation='Diamond, cantilever and both magnets share motion around one support. The two pickup coils are stationary.'),
    })
    if not audition:
        review['verifier_sha256'] = filehash(HERE / 'mechanics_review.py')
    cursor = 0
    for index, (spec, block) in enumerate(zip(SHOTS, blocks, strict=True)):
        sid, label, change, source, locator, reveal = spec
        start = cursor + (73 if sid == "turntable" else 6)
        entries, starts = [], []
        for n, phrase in enumerate(block.splitlines(), 1):
            segment_id = f'{sid}-{n}'
            starts.append((start - cursor) / 30)
            samples = (measured[segment_id] if measured else round((.70 + .29 * len(phrase)) * 48000))
            buffer_frames = 9 if measured else 50
            deadline = start + ceil(samples / 1600) + buffer_frames
            plan['narration'].append(dict(id=segment_id, text=phrase, knowledge_ids=[sid],
                                           start_frame=start, deadline_frame=deadline,
                                           subtitles=captions(phrase, samples)))
            entry = dict(segment_id=segment_id)
            if sid in {'turntable', 'axes', 'left'} and n == 1:
                entry['emotion'] = 'curious'
            entries.append(entry)
            start = deadline + 2
        beats.append(dict(story_purpose=change, segments=entries))
        end = start + (118 if sid == 'return' else 8)
        count = end - cursor
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        plan['shots'].append(slot)
        clock[str(index)] = dict(id=sid, duration=count / 30, speech=starts)
        cut = dict(id=sid, scene='scene.py', scene_shot=index, frames=count,
                   scene_inputs=['../../blender/cinematic.py', '../quarter-turn-faucet/scene.py', 'visual-clock.json', 'demo_audio.py'],
                   labels=[[.15, count / 30 - .12, label]])
        if sid in {'turntable', 'return'} and not audition:
            generation = 3 if sid == 'turntable' else end - cursor - 111
            clock[str(index)]['sound'] = generation / 30
            filename = 'intro.wav' if sid == 'turntable' else 'replay.wav'
            sounds.append(dict(kind='vibration', action_id=sid, event='唱针落到唱片上并开始输出教学音频',
                               witness=dict(channel='review.playback.contact', previous_range=[0, 0], range=[1, 1]),
                               start_frame=cursor + generation,
                               end_frame=cursor + generation + (66 if sid == 'turntable' else 108),
                               sample=dict(path=f'productions/stereo-record/{filename}', sha256=filehash(HERE / filename))))
        if sid == 'mono':
            cue = starts[1] + .53*(count/30 - starts[1])
            cut['labels'] = [[.15, cue, label], [cue, count/30-.12, '教学假设 · 两条槽要沿着同一个时刻走']]
        if sid in {'left', 'sum', 'room', 'return'}:
            cue = starts[1] + (1.0 if sid == 'sum' else 0.0)
            labels = {'left': '蓝轴有变化　·　橙轴无变化',
                      'sum': '切换反相　·　只剩上下动',
                      'room': '两只音箱　·　中间听到人声',
                      'return': '低音／铃声／合奏'}
            cut['labels'] = [[.15, cue, label], [cue, count / 30 - .12, labels[sid]]]
        if sid in {'foil', 'sum'}:
            cut['scene'] = 'scene_explanations.py'
            cut['scene_inputs'].append('scene.py')
        if sid == 'foil':
            cue = starts[1]
            cut['labels'] = [[.15, cue, label], [cue, count/30-.12, '重放 · 唱针把振动传回膜片']]
        if sid == 'sum':
            cut['labels'][0][2] = '等量同相 · 横向位移'
            cut['labels'][1][2] = '一路反相 · 上下位移'
        cuts.append(cut)
        if sid in CORE:
            claim, events = CORE[sid]
            cut['mechanics'] = dict(evidence=research['path'])
            slot['action_views'] = {sid: 0}
            if not audition:
                plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end,
                                            source_start_frame=0, source=bind(cut['scene']),
                                            start_state='开始状态', end_state=change,
                                            curve='连续运动的定性教学表示', constraints='槽壁、唱针及换能坐标'))
                signature = (index, block)
                review['shots'][signature] = dict(kind='core', relations={claim: dict(
                    channels={'groove': ['dx', 'dz', 'left', 'right'],
                              'pickup': ['travel'], 'playback': ['contact']}[claim],
                    source_events=[dict(ranges=bounds, hold_frames=2) for bounds in events])})
        elif not audition:
            signature = (index, block)
            review['shots'][signature] = dict(kind='auxiliary', basis='外观与工作状态定性说明，或独立科学及历史示意。')
        discoveries.append(dict(id=sid, discovery=change, relevance=change,
                                limitations='各教学模型、音源与产品依据详见研究记录。',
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
    creative = dict(
        question=TITLE, phenomenon='同一根唱针读出左右不同的声响。',
        decision='用开头的一对声音贯穿实体沟槽、空间投影、换能和结尾重放。',
        research=research, treatment=bind('treatment.md') if not audition else dict(path='research.md'), discoveries=discoveries,
        topic_selection=dict(decision=dict(
            topic='stereo-record', mode='exploration', decided_at='2026-12-04T14:00:00+08:00',
            stock_hypothesis='对胶片放映机和机械硬盘好奇的观众愿意追踪另一种物理记录。',
            growth_hypothesis='左右声道的实声对照和针尖单点构成静音也可辨认的入口。',
            verification='抖音 24/72/168 小时归因关注、每千播放归因关注，内圈段配合均播诊断。',
            uncertainty='唱片直接需求、粉丝分层及平台是否保留双声道均未知。',
            compared=[
                dict(topic='stereo-record', content='从一根针到双声道、和差及内圈刻录。',
                     feasibility='厂商、录音标准和定性仿真可互核。', disposition='本轮制作'),
                dict(topic='synchronizer', content='靠摩擦同步转速后啮合。',
                     feasibility='具体总成接触仍需补证。', disposition='候选'),
                dict(topic='typeball', content='从纸面字符回溯字球索引。',
                     feasibility='需要核实同代机型的字符选择与复位。', disposition='候选'),
            ])),
        selection_domain=dict(primary='精密机械', basis='沟槽传动、音频和电磁感应',
                              intended_audience='听过立体声又想知道唱针怎样拾音的观众'),
        operations=dict(observations=[dict(source=bind(operations), location='逐篇数据·胶片放映机',
            finding='抖音 5 秒完播 53.36%，采样时 1,047 播放及 1 个归因关注。',
            implication='沿用可同时观察输入与结果的解释方法，跟踪吸粉结果。')],
            uncertainty='该片龄期和内容不同，唱片直接数据未知。',
            hypothesis='开场同见唱盘和两路输出，拆到唱针时仍能记住这两路。',
            verification='发布后按同龄快照复查相关指标。',
            shot_ids=['turntable', 'left', 'return']))
    direction = plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE)
    if audition:
        output = Path('work/stereo-record/voice')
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
    writejson(HERE / 'timeline.json', dict(plan=plan, pacing=pacing, creative=creative, sounds=sounds))
    writejson(HERE / 'edit.json', dict(title=TITLE, output='一根唱针怎么读出左右两个声道.mp4',
              composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav',
              timeline='timeline.json', voice_direction='voice_direction.json', preview_step=5, shots=cuts))
    writejson(HERE / 'mechanics-plan.json', review)


if __name__ == '__main__':
    if '--audition' in sys.argv:
        build(audition=True)
    else:
        receipt = json.loads((HERE / 'speech-samples.json').read_text())
        build(receipt)
