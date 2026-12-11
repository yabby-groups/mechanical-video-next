"""Build the episode's editable joint timeline from its narration and shot plan."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.episode_evidence import shot_signature

ROOT = Path(__file__).resolve().parent
TITLE = '如果把卷尺里的钢带换成购物袋，会发生什么？'
SHOTS = [
    ('rewind', 8, '用一次连续收袋建立成品和反差', '原创机械概念 · 空袋合拢后回卷'),
    ('question', 11, '回到粉丝的替换问题，保留袋口作为物体参照', '从卷尺想到的购物袋'),
    ('manual', 13, '用自制手动示意把手拨旋钮与袋子进壳连在一起', '手动卷收示意 · Nendo 为 Lawson 设计的原作使用旋钮'),
    ('jam', 14, '让一侧先碰到入口，用同一卷芯表现偏斜和停滞', '假设的故障 · 布幅偏斜'),
    ('fold', 15, '折线、提手孔和双导杆始终在同一件袋身上', '预折至 55 mm · 双圆杆导向'),
    ('space', 16, '将卷满状态与两侧空间并列展示', '起点 Ø60 × 72 mm    概念 Ø66 × 84 mm'),
    ('spring', 17, '从卷芯追到卷簧，停在锁销接合，再给阻尼器留特写', '拉出储能 → 锁销保持'),
    ('carry', 13, '袋口朝上，两件物品进入开口，外壳随袋底移动', '载荷沿提手、袋身和底缝传递'),
    ('cycle', 18, '清空、合拢、解锁和回收在原速源中连贯展示', '空袋整齐后释放 · 概念运动'),
    ('close', 15, '从停靠的拉片移到壳体与挂环', '概念设计 · 尺寸、耐久与承重待打样'),
]


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def write_mechanics(cuts, lines):
    channels = [
        'free_cm', 'wound_cm', 'radius_cm', 'axle_angle', 'released',
        'core_clearance_cm', 'roller1_clearance_cm', 'roller2_clearance_cm',
        'spring_present', 'spring_length_cm', 'spring_inner_error_cm', 'spring_outer_error_cm',
    ]
    closed = dict(free_cm=[0, .02], radius_cm=[2.12, 2.14])
    held = dict(free_cm=[42.04, 42.06], released=[0, .001])
    windows = {
        'rewind': [dict(free_cm=[42.04,42.06]), closed],
        'question': [closed, held],
        'manual': [dict(free_cm=[32.99,33.01], spring_present=[0,0]), closed],
        'jam': [dict(free_cm=[33.99,34.01]), dict(free_cm=[27.99,28.01])],
        'fold': [dict(free_cm=[42.04,42.06]), dict(free_cm=[29.04,29.06])],
        'space': [dict(free_cm=[21.99,22.01]), closed],
        'spring': [dict(closed, spring_present=[1,1]), held],
        'carry': [held],
        'cycle': [held, dict(free_cm=[42.04,42.06], released=[.999,1]), closed],
        'close': [closed],
    }
    coverage = {}
    for index, (cut, line) in enumerate(zip(cuts, lines)):
        signature = shot_signature(ROOT, dict(cut, source_start_frame=0), index, line)
        events = [dict(ranges=limits, hold_frames=2) for limits in windows[cut['id']]]
        coverage[signature] = dict(kind='core', relations={
            'mechanism': dict(channels=channels, events=events),
        })
    write('mechanics-plan.json', dict(
        evidence=dict(path='concept.md', sha256=sha256((ROOT / 'concept.md').read_bytes()).hexdigest()),
        verifier_sha256=sha256((ROOT / 'mechanics_review.py').read_bytes()).hexdigest(),
        claims={'mechanism': dict(
            source='本集原创概念及独立 Blender 关系验证器',
            quote='轴向锁销离开齿圈后才开始回卷。',
            expectation='检查布带长向边净距、卷簧长度及端点、全锁状态下轴静止与关键姿态时序。',
        )},
        shots=coverage,
    ))


def captions(line, speech_samples):
    phrases = re.findall(r'[^，。！？；]+[，。！？；]?', line)
    groups = []
    pending = ''
    for phrase in phrases:
        if len(pending + phrase) > 20:
            groups.append(pending)
            pending = ''
        pending += phrase
        if pending.endswith(('。', '？', '！')):
            groups.append(pending)
            pending = ''
    if pending:
        groups.append(pending)
    weights = [len(g) + (1.5 if g.endswith(('。', '？', '！')) else .3) for g in groups]
    return [dict(text=g, offset_samples=round(sum(weights[:i])*speech_samples/sum(weights)))
            for i, g in enumerate(groups)]


def main():
    lines = (ROOT / 'narration.txt').read_text().splitlines()
    assert len(lines) == len(SHOTS)
    directions, shots, actions, narration, edit, sounds = [], [], [], [], [], []
    start = 0
    contacts = {
        'rewind': [('contact', 179, '拉片到达壳口', 'free_cm', [1e-6, .01], [0, 0])],
        'spring': [('latch', 228, '锁销完成接合', 'released', [1e-6, .05], [0, 0])],
        'cycle': [('release', 216, '锁销完全退开', 'released', [.98, .999999], [1, 1]),
                  ('contact', 471, '拉片到达壳口', 'free_cm', [1e-6, .01], [0, 0])],
    }
    durations_file = ROOT / 'speech-lengths.json'
    durations = json.loads(durations_file.read_text()) if durations_file.exists() else {}
    for i, ((shot, seconds, purpose, label), line) in enumerate(zip(SHOTS, lines)):
        scene = {
            'spring': 'detail_scene.py',
            'carry': 'detail_scene.py',
            'cycle': 'detail_scene.py',
            'close': 'close_scene.py',
        }.get(shot, 'scene.py')
        scene_hash = sha256((ROOT / scene).read_bytes()).hexdigest()
        dependencies = ['mechanism.py', '../../blender/cinematic.py', 'mechanics_review.py']
        if scene != 'scene.py':
            dependencies.append('scene.py')
        segment = f'part-{i + 1}'
        frames = max(seconds * 30, ceil(durations.get(segment,0)/1600)+15)
        seconds = frames/30
        end = start + frames
        shots.append(dict(id=shot, start_frame=start, end_frame=end, source_start_frame=0,
                          action_views={shot: 0}))
        actions.append(dict(id=shot, start_frame=start, end_frame=end, source_start_frame=0,
                            source=dict(path=scene, sha256=scene_hash),
                            start_state=purpose, end_state=label, curve='连续参数位姿',
                            constraints='原创概念运动，尺寸、阻力、材料和实承重待打样'))
        spoken = durations.get(segment, min(frames*1600-16000, len(line)*7000))
        subtitles = captions(line, spoken)
        if shot == 'close':
            # Phrase boundaries from the transcript of the replacement take.
            for cue, time in zip(subtitles, [0, 2.56, 5.76, 8.16, 10.96, 12.96, 14.96],
                                 strict=True):
                cue['offset_samples'] = round(time * 48000)
        narration.append(dict(id=segment, text=line, start_frame=start + 4, deadline_frame=end - 6,
                              shot_id=shot, knowledge_ids=[shot], subtitles=subtitles))
        emotion = 'curious' if i < 2 else 'explanatory'
        intensity, style = 0, '自然的日常讨论，在句号处停顿，语气平实'
        if shot == 'close':
            emotion, intensity, style = 'neutral', .3, '像面对面讲解一样自然陈述'
        directions.append(dict(segment_id=segment, text=line, story_purpose=purpose,
                               emotion=emotion, emotion_intensity=intensity, delivery_style=style,
                               speaking_rate=1.03, emphasis_words=[], pause_before_ms=0, pause_after_ms=0,
                               target_duration_ms=(frames-10)*1000//30, scene_id=shot,
                               voice_id='junge-mandarin-v1', selected_tts='cosyvoice3', review_required=True))
        edit.append(dict(id=shot, scene=scene, scene_shot=i, frames=frames,
                         scene_inputs=dependencies,
                         mechanics=dict(evidence='concept.md'), labels=[[0.5, seconds-0.35, label]]))
        for kind, local, event, channel, previous, current in contacts.get(shot, []):
            first = start + local
            sounds.append(dict(action_id=shot, kind=kind, event=event, start_frame=first,
                               end_frame=first+3, witness=dict(
                                   channel=f'review.mechanism.{channel}',
                                   previous_range=previous, range=current)))
        start = end
    write('timeline.json', dict(plan=dict(shots=shots, actions=actions, narration=narration,
                                         frame_count=start), sounds=sounds))
    write('voice_direction.json', dict(schema_version=1, script_feedback=[], segments=directions))
    write('edit.json', dict(title=TITLE, output=f'{TITLE}.mp4', visual_pipeline=1, composition='ffmpeg',
                            bgm='assets/audio/bgm/君哥拆机器-V7.wav', timeline='timeline.json',
                            voice_direction='voice_direction.json', preview_step=5, shots=edit))
    write_mechanics(edit, lines)


if __name__ == '__main__':
    main()
