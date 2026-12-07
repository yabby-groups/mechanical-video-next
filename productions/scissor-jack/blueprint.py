"""Bind the measured narration, visual cues and mechanically verifiable actions."""
from math import ceil
from pathlib import Path
import json

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / 'work/scissor-jack'
TITLE = '剪式千斤顶为什么刚顶起来最费劲？'
VERIFICATION = '抖音约 24、72、168 小时采样归因关注数、千播关注、5 秒留存及非粉丝触达。小红书补充收藏和归因关注。'
FOLLOWUP = '../../docs/plans/operations-growth-review-20261206-followup.md'
OWNER = 'https://mechanics.stackexchange.com/questions/92527/why-does-my-brand-new-scissor-jack-struggle-so-hard-to-lift-my-car'
ENERGY = 'https://openstax.org/books/college-physics-2e/pages/9-5-simple-machines'
SUPPORT = 'https://www.osha.gov/laws-regs/regulations/standardnumber/1926/1926.305'
SHOTS = (
    ('use', 0, 2, '车轮离地', '摇杆转动，丝杆两端靠近，红色支臂撑起车身。', OWNER, '实物图 1–3、车主问题',
     '剪式千斤顶', [{'turns': [0, .01], 'tire_gap': [-.001, .006]}, {'turns': [2.19, 2.21], 'tire_gap': [.8, 1.0]}]),
    ('drive', 1, 2, '横丝杆与支点', '金属端环捕获丝杆轴向位置，另一头的螺母与右支点靠近。', OWNER, '实物图 3、5',
     '螺母端　·　丝杆　·　止推端', [{'turns': [0, .01]}, {'turns': [1.64, 1.66]}]),
    ('compare', 2, 2, '低位与高位的托头行程', '左右各转一圈，低位托头升得更高。', ENERGY, 'Simple Machines · Work',
     '各转一圈　·　蓝线看横移，黄线看抬升', [{'turns': [.99, 1.01], 'left_rise': [.46, .50], 'right_rise': [.19, .21]}]),
    ('work', 3, 2, '同重物块的举升距离', '同样输入转角，低位托头给同重载荷更大位移，模型中的输入功更大。', ENERGY,
     'Simple Machines · ideal energy transfer', '同重　·　忽略摩擦　·　角位移相同', [{'turns': [.99, 1.01]}]),
    ('stow', 4, 2, '收拢后在低车底的余量', '支臂越平，整体越低，可以放进较低的车底。', OWNER,
     '实物图 2 · 折叠状态', '收拢后的高度', [{'turns': [-.56, -.54]}]),
    ('support', 4, 1, '千斤顶与支架', '用四脚支架的固定支撑面区别于摇杆和丝杆的举升面。', SUPPORT,
     '1926.305(d)(1)(i)–(ii)', '千斤顶负责升降　　支架用于承重', []),
)


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(parts, samples, original):
    return [dict(text=row['text'], offset_samples=round(row['offset_samples'] * samples / 48000))
            for row in original[parts]['subtitles']]


def main():
    audition = json.loads((WORK/'voice/audition/timeline.json').read_text())
    source_direction = audition['voice_direction']
    original = {row['id']: row for row in audition['plan']['narration']}
    pcm = {row['id']: row['end_sample'] - row['start_sample'] for row in audition['speech']}
    plan = dict(shots=[], actions=[], narration=[])
    cuts, clock, pacing, discoveries, beats, rules = [], {}, {}, [], [], {}
    research = bind('research.md')
    cursor = 0
    for index, (sid, block, amount, subject, finding, source, locator, label, events) in enumerate(SHOTS):
        first = 2 if sid == 'support' else 0
        ids = [f'part-{block}-{line}' for line in range(first, first + amount)]
        start = cursor + 4
        local_starts = []
        entries = []
        for n, key in enumerate(ids):
            if n:
                start += 5
            local_starts.append((start - cursor) / 30)
            end = start + ceil(pcm[key] / 1600) + 5
            plan['narration'].append(dict(id=key, text=original[key]['text'], start_frame=start,
                deadline_frame=end, knowledge_ids=[sid], subtitles=captions(key, pcm[key], original)))
            entries.append(dict(segment_id=key, emotion='curious' if key == 'part-0-0' else 'explanatory'))
            start = end
        beats.append(dict(story_purpose=finding, segments=entries))
        end = start + (38 if sid == 'support' else 11)
        count = end - cursor
        duration = count / 30
        motion = {
            'use': (.2, 9.),
            'drive': (local_starts[-1], min(duration - .6, local_starts[-1]+3.9)),
            'compare': (max(.8, local_starts[-1]-.65), min(duration-.65, local_starts[-1]+3.2)),
            'work': (.85, min(duration-.9, 5.15)),
            'stow': (.15, min(duration-.9, 4.25)),
            'support': (0, 0),
        }[sid]
        clock[str(index)] = dict(id=sid, motion=motion)
        cut = dict(id=sid, scene='scene.py', scene_shot=index, frames=count,
                   scene_inputs=['visual-clock.json', '../../blender/cinematic.py'])
        cut['labels'] = [[.2, min(duration - .13, 2.85) if sid == 'use' else duration - .13, label]]
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        if events:
            slot['action_views'] = {sid: 0}
            cut['mechanics'] = dict(evidence='research.md')
            plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0,
                source=bind('scene.py'), start_state='各枢轴和丝杆处在该镜头开始位置',
                end_state=finding, curve='按丝杆导程闭合菱形',
                constraints='连杆端点共轴，丝杆轴向相对位移符合导程，托头随中央支点升降。'))
        plan['shots'].append(slot)
        cuts.append(cut)
        discoveries.append(dict(id=sid, discovery=finding, relevance=subject,
            limitations='定性教学重建。各车的实际条件以型号说明为准。',
            evidence=[dict(research, source=source, position=locator)]))
        reveal = cursor + min(count - 12, max(7, round(motion[0]*30) + (22 if events else 0)))
        pacing[sid] = dict(watch_task=subject, camera_reason='使观众能对回同一托头、丝杆或承重面。',
            mechanical_event=finding, exit_condition='保持当前结果以便对照后切走。',
            increments=[dict(id=sid+'-finding', knowledge_id=sid, discovery=finding,
                 evidence=source+' '+locator, frames=[reveal, end-4],
                 visual=dict(target=subject, action=finding, payoff=finding))],
            observation=[], events=[])
        rules[sid] = (source, locator, finding, events, ids)
        cursor = end
    plan['frame_count'] = cursor
    writejson(HERE/'visual-clock.json', clock)
    direction = plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE)
    # The formal cut keeps the exact audition performance controls with its new cue windows.
    copied_keys = ('emotion', 'delivery', 'speed', 'selected_tts', 'tts_parameters', 'engine_controls')
    prior = {row['segment_id']: row for row in source_direction['segments']}
    for row in direction['segments']:
        for key in copied_keys:
            if key in prior[row['segment_id']]:
                row[key] = prior[row['segment_id']][key]
    claims = {'linkage': dict(source=OWNER,
        quote='两侧端点靠近，等长支臂抬高中央托头。',
        position='实物图 2–5 与研究中的原理模型',
        expectation='枢轴共轴、转数与闭合量相符、托头跟随上支点。')}
    bindings = {}
    for index, cut in enumerate(cuts):
        sid = cut['id']
        source, locator, finding, events, ids = rules[sid]
        inputs = '\n'.join(original[key]['text'] for key in ids)
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), index, inputs)
        if not events:
            bindings[signature] = dict(kind='display', basis='固定支架与折叠举升器的静态并排用途对比。')
            continue
        channels = ['turns', 'left_rise']
        if sid == 'use':
            channels.append('tire_gap')
        if sid in ('compare', 'work'):
            channels.append('right_rise')
        bindings[signature] = dict(kind='core', relations={
            'linkage': dict(channels=channels,
                            source_events=[dict(ranges=bounds, hold_frames=2) for bounds in events])})
    topic = dict(topic='scissor-jack', mode='exploration', decided_at='2026-12-06T23:23:00+08:00',
        stock_hypothesis='用熟悉的换胎情景延续观众对日常工具的兴趣。',
        growth_hypothesis='同一圈换来两种可见结果，原理能复述也能应用，有机会把触达转化成关注。',
        verification=VERIFICATION, uncertainty='同题频道数据和粉丝分层未取得，车主问题为单个观察。',
        compared=[
            dict(topic='scissor-jack', content='同一圈对比两种抬升，解释负载与收纳。',
                 feasibility='同一实物的装配照片和受控力学模型。', disposition='制作'),
            dict(topic='blum-hinge', content='柜角避让与安装间隙。',
                 feasibility='已有 39 秒候选。', disposition='查重后移'),
            dict(topic='synchronizer', content='换挡接齿前先匹配转速。',
                 feasibility='同件阻挡环实证待补。', disposition='后续候选'),
        ])
    creative = dict(question=TITLE, phenomenon='车轮离地时支臂较平，摇杆更难转。',
        decision='让实际举升动作先出现，然后在同样导程与载荷下比较低位、高位。',
        research=research, treatment=bind('treatment.md'), discoveries=discoveries,
        topic_selection=dict(decision=topic),
        selection_domain=dict(primary='汽车交通', basis='五金工具与旋转转线性运动',
                              intended_audience='用过车载工具或对机械省力好奇的观众'),
        operations=dict(observations=[dict(source=bind(FOLLOWUP), location='晚间作品和同龄对照',
            finding='游标卡尺约 7 小时 4,004 播、2 个关注。旋转拖把约 21.6 小时 2,426 播、7 个关注。',
            implication='让实用场景、第一处视觉答案同框，中后段兑现能复述的比较。')],
            uncertainty='题材、片龄、推荐入口不同。后续按同龄验证。',
            hypothesis=topic['growth_hypothesis'], verification=VERIFICATION, shot_ids=['use','compare','stow']))
    writejson(HERE/'voice_direction.json', direction)
    writejson(HERE/'timeline.json', dict(plan=plan, pacing=pacing, creative=creative))
    writejson(HERE/'edit.json', dict(title=TITLE, output='剪式千斤顶为什么刚顶起来最费劲.mp4',
        composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav', timeline='timeline.json',
        voice_direction='voice_direction.json', preview_step=4, visual_pipeline=1, shots=cuts))
    writejson(HERE/'mechanics-plan.json', dict(evidence=research,
        verifier_sha256=filehash(HERE/'mechanics_review.py'), claims=claims, shots=bindings))


if __name__ == '__main__':
    main()
