"""Compile this episode's Treatment, separate picture/speech tracks, and mechanical checks."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson
from motion import cycle, phase_for
from story import SHOTS, TITLE

HERE = Path(__file__).resolve().parent
MANUAL = 'https://download.brother.com/welcome/doch101975/888_n00_n02_n20_n22_n40_n42_n60_om03en.pdf'
OPERATIONS = '../../docs/plans/operations-growth-review-20261203.md'
SPEECH_START = {
    'sew': (.18,1.96), 'two-sides': (.38,3.05), 'under': (.1,1.95),
    'loop': (.12,3.47), 'catch': (.29,), 'around': (.22,3.52), 'cross': (.45,),
    'take-up': (.12,2.58), 'tension': (.26,3.63), 'feed': (.12,3.87),
    'repeat': (.62,), 'seam': (.19,),
}
INCREMENT = {
    'under': ('印页 4–5、9、25', '布底的线来自水平梭芯。', '从同一针孔转到针眼下方。', (2.55,4.80)),
    'loop': ('成环过程；手册印页 9–11', '针稍回升时，针背出现上线环。', '展开的环给旋梭尖留下穿过的位置。', (3.60,6.97)),
    'catch': ('旋梭取环过程', '旋梭尖穿过上线环。', '跟着钩尖继续绕梭。', (1.00,4.57)),
    'around': ('绕过底线储线组件', '上线环绕到梭芯另一侧。', '观察脱钩以后蓝线留在哪里。', (.51,7.29)),
    'cross': ('两线交会；手册印页 17', '蓝线被留在上线环中。', '交会处还松着，接着找余线去向。', (.32,4.72)),
    'take-up': ('挑线杆；手册印页 4、8', '挑线杆回收余线，交点被收紧。', '不同张力会把交点拉向不同表面。', (.64,5.72)),
    'tension': ('手册印页 17', '上线过紧时底线可见于正面，合适时交点位于布层内。',
                '沿同一块布回到下一针如何形成。', (.38,6.58)),
    'feed': ('手册印页 5、16、21；送布过程', '针离布后送料齿送布，下降后空回。',
             '同一块布在压脚下逐针接出一条缝。', (.37,6.56)),
    'seam': ('手册印页 16–17', '沿同一缝边能看到表面连续线迹和层间相扣的两色线。',
             '开场的两面属于同一个接合结果，布离开机器后结束。', (2.35,5.27)),
}
LABEL = {
    'sew':'Brother CS7000X · 家用缝纫机', 'two-sides':'同一块布 · 两根不同的线',
    'under':'针板下方 · 梭芯', 'loop':'慢速剖视 · 机针回升',
    'catch':'旋梭尖 · 取走上线环', 'around':'水平旋梭 · 线环绕过梭芯',
    'cross':'脱钩 · 两色线交会', 'take-up':'挑线杆 · 收回余线',
    'tension':'张力示意     左：上线过紧     右：张力合适',
    'feed':'针离开后 · 送料齿送布', 'repeat':'逐针缝合', 'seam':'同一块布的缝边 · 局部剖视',
}
EVENTS = {
    'sew': [{'needle':[-1.12,-1.06]}, {'needle':[.94,.99],'dog_z':[.03,.06]}],
    'under': [{'cage_y':[.699,.701]}],
    'loop': [{'needle':[-1.12,-1.09]}, {'loop_width':[.20,.43]}],
    'catch': [{'beak_gap':[0,.14]}, {'beak_gap':[.30,1.4]}],
    'around': [{'loop_width':[1.25,2.6]}],
    'cross': [{'loop_width':[.39,2.6]}],
    'take-up': [{'lever':[1.55,1.91]}, {'lever':[2.34,2.5]}],
    'feed': [{'dog_z':[.03,.06],'needle':[.94,.99]}, {'dog_y':[.40,.44]},
             {'dog_z':[-.11,-.07],'dog_y':[0,.15]}],
    'repeat': [{'cloth':[0,.02]}, {'cloth':[4.1,4.8]}],
}
STATIC = {'two-sides', 'tension', 'seam'}


def bind(name):
    return {'path': name, 'sha256': filehash(HERE / name)}


def build():
    research = bind('research.md')
    plan = dict(frame_count=0, shots=[], narration=[], actions=[])
    cuts, sections, discoveries, pacing, sounds = [], [], [], {}, []
    mechanics = dict(evidence=research, verifier_sha256=filehash(HERE/'mechanics_review.py'),
                     claims={'stitch_cycle': dict(source=MANUAL,
                         quote='家用旋梭锁式线迹的一般过程为针稍上升时形成上线环',
                         expectation='测量已求值的针、梭、线环、挑线和送料，并对照正反面结果。')}, shots={})
    for index, (shot_id, seconds, lines, subject, result) in enumerate(SHOTS):
        start, end = plan['frame_count'], plan['frame_count'] + round(seconds*30)
        plan['frame_count'] = end
        shot = dict(id=shot_id,start_frame=start,end_frame=end,source_start_frame=0)
        cut = dict(id=shot_id,scene_shot=index,frames=end-start,
                   scene_inputs=['motion.py','story.py','../quarter-turn-faucet/scene.py',
                                 '../../blender/cinematic.py','../../blender/product_visuals.py'],
                   labels=[[.17,seconds-.16,LABEL[shot_id]]])
        if shot_id == 'seam':
            cut['scene'] = 'scene_seam.py'
            cut['scene_inputs'].append('scene.py')
        if shot_id not in STATIC:
            cut['mechanics'] = dict(evidence='research.md')
            shot['action_views'] = {shot_id:0}
            plan['actions'].append(dict(id=shot_id,start_frame=start,end_frame=end,source_start_frame=0,
                source=bind('scene.py'),start_state=subject,end_state=result,
                curve='连续针梭时钟；微距可视化慢放',constraints='同一针孔、布面、横置底线梭芯与送料方向'))
        if shot_id == 'repeat':
            prior = cycle(phase_for(shot_id, 0, seconds))[1]
            for frame in range(1, end-start-3):
                tip = cycle(phase_for(shot_id, frame/30, seconds))[1]
                if prior > .17 >= tip:
                    sounds.append(dict(action_id=shot_id, event='机针接触布面', kind='press',
                                       start_frame=start+frame,end_frame=start+frame+3,
                                       witness=dict(channel='review.stitch_cycle.needle',
                                                    previous_range=[.17000001,1.0],range=[-1.12,.17])))
                prior = tip
        cuts.append(cut)
        plan['shots'].append(shot)
        times = SPEECH_START[shot_id]
        for number, (line, left, right) in enumerate(zip(lines,times,(*times[1:],seconds-.08)),1):
            plan['narration'].append(dict(id=f'{shot_id}-{number}', text=line, knowledge_ids=[shot_id],
                start_frame=start+round(left*30),deadline_frame=start+round(right*30)))
        key = shot_signature(HERE,dict(cut,source_start_frame=0),index,'\n'.join(lines))
        events = EVENTS.get(shot_id)
        if events:
            mechanics['shots'][key] = dict(kind='core', relations={'stitch_cycle': dict(
                channels=sorted({field for event in events for field in event}),
                source_events=[dict(ranges=event,hold_frames=0) for event in events])})
        else:
            mechanics['shots'][key] = dict(kind='display',basis='双色缝边或静态剖面对照，观察线的位置关系。')

        note = dict(watch_task=subject, mechanical_event=result, camera_reason='以针孔、布边与线色作观察参照。',
                    exit_condition=result, increments=[], observation=[], events=[])
        pacing[shot_id] = note
        if shot_id not in INCREMENT:
            note['observation'].append(dict(frames=[start,end],task=subject,evidence=result))
            continue
        position, knowledge, connection, (a,b) = INCREMENT[shot_id]
        discoveries.append(dict(id=shot_id, discovery=knowledge, relevance=subject,
                                limitations='工作循环为定性原理重构，订单型号内部尺寸和相位未经实测。',
                                evidence=[dict(research,source=MANUAL,position=position)]))
        reveal = dict(shot=shot_id, frames=[start+round(a*30),start+round(b*30)],target=subject,action=result)
        if shot_id not in STATIC:
            reveal['action_id'] = shot_id
        sections.append(dict(discovery=shot_id,why=knowledge,connection=connection,reveal=reveal))
    writejson(HERE/'treatment.json',dict(question=TITLE,sections=sections,
                                        modes=['问题驱动','因果追踪','方案对比']))
    creative = dict(question=TITLE,phenomenon='一根往复机针将两色线扣在同一块布内。',
        decision='从布的双色实用结果追一针，再用同一块布完成接合。',
        research=research,treatment=bind('treatment.json'),discoveries=discoveries,
        selection_domain=dict(primary='精巧日常机构',basis='相位配合和柔性线环互锁',
                              intended_audience='认识家用缝纫机或做过简单缝补的观众'),
        operations=dict(observations=[dict(source=bind(OPERATIONS),location='归因关注及放映机、多色打印开场',
            finding='熟悉结果和同框输入输出已有观看或关注正例，多色打印存在颜色边界不明显的反例。',
            implication='把两色线迹先做成同一布面的可辨结果，再下潜到针板。')],
            uncertainty='只有同问法及账号相邻题材证据，缺少同题归因和分人群数据。',
            hypothesis='两色线迹的结果使针板下方的机械问题更容易理解。',
            verification='发布后复核抖音同龄归因关注和每千播归因关注，结合开场留存与观众问题。',
            shot_ids=['sew','two-sides','under','seam']))
    writejson(HERE/'timeline.json',dict(plan=plan,pacing=pacing,creative=creative,sounds=sounds))
    writejson(HERE/'edit.json',dict(title=TITLE,output='缝纫机的两根线是怎么扣在一起的.mp4',composition='ffmpeg',
              bgm='assets/audio/bgm/君哥拆机器-V7.wav',timeline='timeline.json',preview_step=5,shots=cuts))
    writejson(HERE/'mechanics-plan.json',mechanics)


if __name__ == '__main__':
    build()
