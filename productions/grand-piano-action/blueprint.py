"""Place the piano Treatment evidence and independent narration on the episode clock."""
from pathlib import Path

from mechanical_video_next import joint_timeline as joint
from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import ROOT, filehash, writejson

from .performance import CUT, FRAMES, NOTES, PEDAL_DOWN, PEDAL_UP
from .prepare_performance import destination, limits
from .story import FINDINGS, LABELS, PEDAL, SPECS, TITLE, VIEWS, YAMAHA

HERE = Path(__file__).resolve().parent
FPS = joint.FPS
DEPENDENCIES = ['story.py', '../quarter-turn-faucet/scene.py', '../../blender/cinematic.py',
                '../../blender/product_stage.py', '../../blender/product_visuals.py']
PICTURES = (
    ('grand', '三角琴琴箱、打开的琴盖和一排琴键', '保留键盘与整琴的相对位置，给连续按键一个产品参照。'),
    ('keys', '键盘中部正在起落的白键', '同一白键部分回位后再按下，两侧邻键保持静止。'),
    ('lever', '长琴键、键中支点和后方琴槌', '键前端下沉，支点另一侧抬起并带动后方机构。'),
    ('jack-drive', '黑色顶杆顶部、红色滚轮和槌柄', '抬升的顶杆沿滚轮下缘把琴槌送向琴弦。'),
    ('string-clearance', '弦下的白色槌头与弦上的制音毡', '留出可见高度，说明向上击弦与上方制音是两个动作。'),
    ('let-off', '顶杆的短臂、固定挡钮和槌柄滚轮', '镜头同时保留短臂与滚轮。顶杆侧摆，顶部退出滚轮下方。'),
    ('free-flight', '同一槌头顶端与上方琴弦的间隙', '琴槌到达弦面后弹离，蓝色触弦标记及波形显出结果。'),
    ('backcheck', '落回的槌尾与浅绿色接槌木', '键保持压下，槌尾回落并进入接槌木的接触位置。'),
    ('release', '接槌木和槌柄滚轮', '部分松键时下方接槌木下降，上方槌柄仍留在半程。'),
    ('reset-fork', '从红色滚轮两侧托住槌柄的复奏杆', '支承后出现间隙，黑色顶杆从一个侧位钻回滚轮底下。'),
    ('same-input', '两套同尺度单键、琴槌与两组弦', '两组第一击都画出接触圈，第二次输入只有上方出现接触圈。'),
    ('damper', '三根弦上方的制音毡', '完全松开时白毡落到弦上，蓝色波形消失。'),
    ('pedal-link', '三踏板中的右踏板及竖直推杆', '右踏板下降，金色推杆上行，另外两只踏板给出不动参照。'),
    ('sustain', '同一组琴弦的弹起琴槌、制音毡与波形', '松键后制音毡仍悬在弦上，蓝色波形继续。'),
)

TOPIC_DECISION = dict(
    topic='grand-piano-action', mode='exploration', decided_at='2026-12-03T16:15:00+08:00',
    stock_hypothesis='熟悉键盘的人可能对琴键只松一半仍能复奏产生兴趣。',
    growth_hypothesis='独立呈现第二次触弦及延音结果，让非粉丝也能跟到后半段。',
    verification='按抖音实际龄期比较第二击和制音附近的留存，记录收藏及评论的具体问题。',
    uncertainty='参考现有本地快照。当前没有同题粉丝分层反馈。',
    compared=[
        dict(topic='grand-piano-action',content='从按键到击弦、脱进、复奏和制音有实际状态推进。',
             feasibility='有厂商动作图、剖面资料和公开接触图可支持示意重建。',disposition='制作'),
        dict(topic='lockstitch',content='沿针、梭、挑线、送料和布面线结追踪真实工作结果。',
             feasibility='Brother 手册支持操作和线迹结果，旋梭的同机芯连续接触待补。',disposition='留作后续'),
        dict(topic='watch-escapement',content='锁止、回传能量与摆轮周期共同控制指针推进。',
             feasibility='4R36 同机芯齿面和解锁接触证据还需进一步核对。',disposition='留作后续'),
    ],
)


def bound(name):
    return dict(path=name, sha256=filehash(HERE / name))


def build():
    plan = dict(shots=[], actions=[], narration=[])
    research = bound('research.md')
    source = bound('scene.py')
    cuts, stories, discoveries, sounds, direction = [], [], [], [], {}
    check = dict(evidence=research, verifier_sha256=filehash(HERE/'mechanics_review.py'),
                 claims={'action': dict(source=YAMAHA+'mechanism003.html',
                    quote='复奏机构让琴槌在未完全返回静止位置时做好下一击准备',
                    expectation='核对琴槌与弦间距离、琴键输入、制音器高度及顶杆位置。')}, shots={})
    cursor = 0
    for beat, duration, lines, target, motion in SPECS:
        start, end = cursor, cursor+round(duration*FPS)
        action = dict(source_start_frame=0,
            source=source, start_state=target, end_state=motion,
            curve='连续的单键状态，观察机位沿同一段动作时钟切换。',
            constraints='保持真实接触拓扑。用定性位移说明，尺寸和速度为示意。')
        for index, (first, deadline, narration) in enumerate(lines, 1):
            plan['narration'].append(dict(id=f'{beat}-{index}', start_frame=start+round(first*FPS),
                deadline_frame=start+round(deadline*FPS), text=narration, knowledge_ids=[beat]))
        views = [(i, row[1]) for i, row in enumerate(VIEWS) if row[0] == beat]
        section_cuts = []
        for (i, offset), stop in zip(views, [row[1] for row in views[1:]]+[duration], strict=True):
            sid, subject, visible_change = PICTURES[i]
            left, right = start+round(offset*FPS), start+round(stop*FPS)
            # The local render starts at the matching offset of the beat's state function.
            # Give each render its bounded action reference for the existing source-frame verifier.
            aid = f'{beat}-{sid}'
            plan['actions'].append(dict(action, id=aid, start_frame=left, end_frame=right))
            slot = dict(id=sid, start_frame=left, end_frame=right, source_start_frame=0, action_views={aid:0})
            plan['shots'].append(slot)
            cut = dict(id=sid, scene_shot=i, frames=right-left, scene_inputs=DEPENDENCIES,
                       labels=[[.12, (right-left)/FPS-.08, LABELS[beat]]],
                       mechanics={'evidence': research['path']})
            if sid == 'pedal-link':
                cut['labels'][0][2] = '右踏板 · 推杆上行'
            cuts.append(cut)
            # The evaluated witness enters the string plane before each synthesized note.
            strikes = {'free-flight': (7.17,), 'same-input': (1.62,6.13)}
            for contact in strikes.get(sid, ()):
                frame = start+round(contact*FPS)
                sounds.append(dict(start_frame=frame, end_frame=min(right,frame+26),
                    action_id=aid, kind='string_strike', event='琴槌接近弦面的定性击弦提示',
                    witness=dict(channel='review.action.strike_gap',
                                 previous_range=[.00051,.026], range=[-.001,.00050])))
            speech = '\n'.join(narration for a, b, narration in lines
                               if start+round(a*FPS) < right and start+round(b*FPS) > left)
            signature = shot_signature(HERE, dict(cut, source_start_frame=0),i,speech)
            channels = ['key','pedal'] if i in (0,1,12) else ['key','strike_gap','damper_gap','jack_offset']
            if beat == 'compare':
                channels.append('other_gap')
            check['shots'][signature] = dict(kind='core', relations={'action': dict(channels=channels)})
            direction[sid] = dict(watch_task=subject, camera_reason=visible_change,
                mechanical_event=visible_change, exit_condition='可见状态变化完成。',
                observation=[], increments=[], events=[])
            section_cuts.append((slot, aid, subject, visible_change))
        if beat in FINDINGS:
            fact, uri, position, why, connection, span = FINDINGS[beat]
            discoveries.append(dict(id=beat, discovery=fact, relevance=why,
                limitations='现代三角琴作用机理重构。行程、张弦、时间和抑制支承对照为定性示意。',
                evidence=[dict(research, source=uri, position=position)]))
            visual = []
            for slot, aid, subject, visible_change in section_cuts:
                left = max(slot['start_frame'],start+round(span[0]*FPS))
                right = min(slot['end_frame'],start+round(span[1]*FPS))
                if left < right:
                    visual.append(dict(shot=slot['id'], frames=[left,right], target=subject,
                                       action=visible_change, action_id=aid))
            stories.append(dict(discovery=beat, why=why, connection=connection,
                                reveal=visual[-1], observation=visual[:-1]))
        cursor = end
    finish = add_performance(plan, cuts, stories, discoveries, sounds, direction, check, cursor)
    plan['frame_count'] = cursor + FRAMES
    writejson(HERE/'treatment.json', dict(question=TITLE,
        throughline='追同一个键的第二声，再听复奏和延音怎样变成一小句演奏。',
        resolution=finish, sections=stories))
    creative = dict(question=TITLE, phenomenon='同一白键在未完全回位时还能再次发声。',
        decision='从琴键沿两条机械路径追到结果。先追琴槌怎样为第二击重置，再追右踏板如何控制音的尾部。用一小句连续演奏和实际音符对回开场。',
        research=research, treatment=bound('treatment.json'), discoveries=discoveries,
        topic_selection=dict(decision=TOPIC_DECISION),
        selection_domain=dict(primary='精密仪器', basis='击弦机的复奏和制音', intended_audience='看过钢琴或见过延音踏板的观众'),
        operations=dict(observations=[], uncertainty='同题粉丝及非粉丝理解数据未取得。',
            hypothesis='让部分松键和有无第二击同框，检验首个回答后是否还能留住观众。',
            verification='以抖音同龄留存复看第二击和制音段，记录收藏与评论。', shot_ids=['same-input','damper']))
    writejson(HERE/'timeline.json', dict(plan=plan,pacing=direction,creative=creative,sounds=sounds))
    writejson(HERE/'edit.json', dict(title=TITLE, output='三角钢琴击弦机-叙事修复.mp4', composition='ffmpeg',
        bgm='assets/audio/bgm/君哥拆机器-V7.wav', timeline='timeline.json', preview_step=5, shots=cuts))
    writejson(HERE/'mechanics-plan.json', check)


def add_performance(plan, cuts, stories, discoveries, sounds, direction, check, start):
    source = bound('performance_scene.py')
    evidence = bound('performance-research.md')
    result = '同一键半抬再击。后续换键，右踏板留住几组弦的振动，松踏后共同止音。'
    spoken = '现在，把它们放回一小句琴声里。'
    plan['narration'].append(dict(id='performance-1', start_frame=start+3,
        deadline_frame=start+101, text=spoken, knowledge_ids=['performance']))
    parts = (
        ('return-to-grand', 0, CUT, '开场同一台三角琴和键盘', '回到开头的琴箱，沿键盘推近。'),
        ('phrase', CUT, FRAMES, '同排琴键、琴槌、制音器和共用抬升杆', result),
    )
    views = []
    for index, (sid, first, last, target, action) in enumerate(parts):
        plan['actions'].append(dict(id=sid, start_frame=start+first, end_frame=start+last,
            source_start_frame=0, source=source, start_state=target, end_state=action,
            curve='沿同一原速乐句时钟播放。', constraints='中音区定性剖面。'))
        plan['shots'].append(dict(id=sid, start_frame=start+first, end_frame=start+last,
            source_start_frame=0, action_views={sid:0}))
        if index == 0:
            label = [[.1, 2., '钢琴采样 · Alexander Holm / CC BY 3.0']]
        else:
            press = (PEDAL_DOWN[0]-CUT)/FPS
            release = (PEDAL_UP[0]-CUT)/FPS
            label = [[.1, press, '演奏示意 · 同一键半抬复击'],
                     [press, release, '右踏板踩下 · 制音毡抬起'],
                     [release, (last-first)/FPS, '松右踏板 · 制音毡落弦']]
        cut = dict(id=sid, scene='performance_scene.py', scene_shot=index, frames=last-first,
                   scene_inputs=['performance.py', 'scene.py', *DEPENDENCIES], labels=label,
                   mechanics={'evidence': 'research.md'}, preview_step=1)
        cuts.append(cut)
        direction[sid] = dict(watch_task=target, camera_reason=action, mechanical_event=action,
                              exit_condition='制音毡落下，琴声衰减。' if index else '键盘可定位。',
                              observation=[], increments=[], events=[])
        views.append(dict(shot=sid, frames=[start+first,start+last], target=target,
                          action=action, action_id=sid))
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), len(cuts)-1, spoken)
        if index == 0:
            check['shots'][signature] = dict(kind='core', relations={'action': dict(channels=['key','pedal'])})
            continue
        channels = ['rail', 'key60', *[f'{part}{pitch}' for pitch in (60,64,67)
                                     for part in ('damper', 'strike')]]
        events = [dict(window=[strike-CUT, strike-CUT+1], ranges={f'strike{pitch}':[-.001,.001]})
                  for pitch,strike,*_ in NOTES]
        trough = NOTES[1][1]-3-CUT
        events.insert(1, dict(window=[trough, trough+1], ranges={'key60':[-.082,-.077]}))
        events.append(dict(window=[PEDAL_UP[0]-CUT-7, PEDAL_UP[0]-CUT],
            ranges={'rail':[.30,.32], 'key60':[-.001,.001],
                    **{f'damper{pitch}':[.32,.34] for pitch in (60,64,67)}}))
        events.append(dict(window=[PEDAL_UP[1]-CUT, PEDAL_UP[1]-CUT+6],
            ranges={'rail':[-.001,.001], **{f'damper{pitch}':[.017,.020] for pitch in (60,64,67)}}))
        check['shots'][signature] = dict(kind='core', relations={
            'performance': dict(channels=channels, events=events)})
    check['claims']['performance'] = dict(source=PEDAL,
        quote='右踏板通过共用机构抬起有制音器的音区',
        expectation='核对四次触弦，松键后制音器跟随共用杆，松踏后三组落弦。')
    for index, (pitch, strike, *_) in enumerate(NOTES):
        sample = destination(index)
        sounds.append(dict(start_frame=start+strike, end_frame=start+limits(index)[1],
            action_id='phrase', kind='string_strike', event=f'原创乐句第 {index+1} 音 · MIDI {pitch}',
            sample=dict(path=str(sample.relative_to(ROOT)), sha256=filehash(sample)),
            witness=dict(channel=f'review.performance.strike{pitch}',
                         previous_range=[.12,.30], range=[-.001,.001])))
    stories[-1]['connection'] = '从同一组弦的延音现象转到一排琴键，观察演奏时几个音怎样接起来。'
    discoveries.append(dict(id='performance', discovery=result,
        relevance='能听见同键复击、后续换音到合响和止音。',
        limitations='原创乐句由许可采样演奏，三维定性动作与音符采用同一时钟。',
        evidence=[dict(evidence, source=PEDAL, position='Damper pedal 段及本集乐句时钟')]))
    stories.append(dict(discovery='performance', why='听见复奏与延音怎样在同一乐句中分工。',
        connection='松踏板后实际听到的衰减完成演示。', reveal=views[-1], observation=views[:-1]))
    return dict(observation='return-to-grand', reveal='phrase',
                end='最后一批制音器落下后让琴声落定。')


if __name__ == '__main__':
    build()
