"""Build an episode timeline from measured CosyVoice takes."""
import json, math, re
from pathlib import Path
from scripts.common import filehash, writejson
from mechanical_video_next.episode_evidence import shot_signature

HERE = Path(__file__).resolve().parent
SOURCE = 'https://www.gates.com/us/en/products/automotive-on-highway/belt-drive-components/belt-drive-pulleys-and-tensioners/drivealign-automatic-belt-tensioners/p/7808-000000-000000.html'
def bind(name): return {'path':name, 'sha256':filehash(HERE/name)}
def main():
    lines=[x.strip() for x in (HERE/'narration.txt').read_text().splitlines() if x.strip()]
    samples=json.loads((HERE/'speech-samples.json').read_text())
    takes=json.loads((HERE/'voice-takes.json').read_text())
    research=bind('research.md'); source=bind('scene.py')
    shots=[]; plan_shots=[]; actions=[]; narration=[]; segments=[]; discoveries=[]; pacing={}; offset=0
    names=['drive','pivot','contact','return']
    labels=['附件皮带 · 位置示意','固定支点与张紧轮','带背接触 · 台架示意','摆臂让位与回位']
    for i,name in enumerate(names):
        pair=lines[2*i:2*i+2]; keys=[f'line-{2*i+j+1:02d}' for j in range(2)]
        durations=[math.ceil(samples[k]/1600)+15 for k in keys]; frames=sum(durations)+12
        shot=dict(id=name,scene='scene.py',scene_shot=i,frames=frames,mechanics={'evidence':'research.md'},labels=[[.2,min(3.8,frames/30-.2),labels[i]]],scene_inputs=['../belt-tensioner/scene.py','../quarter-turn-faucet/scene.py','../../blender/product_visuals.py','../../blender/observation_path.py'])
        shots.append(shot); plan_shots.append(dict(id=name,start_frame=offset,end_frame=offset+frames,source_start_frame=0,action_views={name:0}))
        actions.append(dict(id=name,start_frame=offset,end_frame=offset+frames,source_start_frame=0,source=source,start_state='带轮与皮带同框',end_state='观察摆臂与皮带关系',curve='定性让位与回位',constraints='非具体车型、非实测摆幅'))
        pos=offset+5
        for text,key,d in zip(pair,keys,durations):
            chunks=[v for v in re.findall(r'[^，；。！？：]+[，；。！？：]?',text) if v]
            consumed=0; subtitles=[]
            for chunk in chunks:
                subtitles.append(dict(text=chunk,offset_samples=round(samples[key]*consumed/len(text))))
                consumed+=len(chunk)
            narration.append(dict(id=key,start_frame=pos,deadline_frame=pos+d-5,text=text,knowledge_ids=[name],subtitles=subtitles))
            seg=dict(segment_id=key,text=text,story_purpose=text,emotion='explanatory',emotion_intensity=.2,delivery_style='自然清楚地讲述，给变化留出观察时间',speaking_rate=1.0,emphasis_words=[],pause_before_ms=0,pause_after_ms=0,target_duration_ms=round(samples[key]/48),scene_id=name,voice_id='junge-mandarin-v1',selected_tts='cosyvoice3',review_required=True)
            if takes.get(key): seg['take']=takes[key]
            segments.append(seg); pos+=d
        discoveries.append(dict(id=name,discovery=' '.join(pair),relevance=labels[i],limitations='台架和皮带路由为定性示意，不代表具体车型。',evidence=[dict(research,source=SOURCE,position='DriveAlign 产品系列')]))
        pacing[name]=dict(watch_task=labels[i],camera_reason='持续观察同一个张紧器的固定和运动部分',exit_condition='观察摆臂与带背关系',mechanical_event='摆臂绕固定支点运动',increments=[dict(id=name+'-proof',discovery=' '.join(pair),evidence='research.md',knowledge_id=name,frames=[offset+5,offset+frames-5],visual=dict(target=labels[i],action='跟踪皮带与带轮',payoff='区分轮心移动和轮子自转',action_id=name))],events=[],observation=[])
        offset+=frames
    edit=dict(title='皮带轮为什么会让开？',output='tensioner-film.mp4',composition='ffmpeg',timeline='timeline.json',voice_direction='voice_direction.json',bgm='assets/audio/bgm/君哥拆机器-V7.wav',preview_step=5,shots=shots)
    creative=dict(phenomenon='张紧轮沿圆弧让位',question='为什么有一个皮带轮能够移动？',decision='跟随同一条皮带和张紧轮，先辨认固定支点，再看让位和回位。',research=research,treatment=bind('treatment.md'),discoveries=discoveries,operations=dict(observations=[],uncertainty='本集独立观众理解及实发反馈 UNKNOWN。',hypothesis='固定参照让轮心移动与轮子自转容易区分。',verification='检查画面中的支点、轮心和带背。',shot_ids=names))
    writejson(HERE/'edit.json',edit); writejson(HERE/'timeline.json',dict(plan=dict(frame_count=offset,shots=plan_shots,actions=actions,narration=narration),creative=creative,pacing=pacing)); writejson(HERE/'voice_direction.json',dict(schema_version=1,script_feedback=[],segments=segments))
    checks={}
    for i, shot in enumerate(shots):
        key=shot_signature(HERE,dict(shot,source_start_frame=0),i,'\n'.join(lines[2*i:2*i+2]))
        checks[key]=dict(kind='core',relations={'pivot':dict(channels=['gap','height'])})
    writejson(HERE/'mechanics-plan.json',dict(evidence=research,verifier_sha256=filehash(HERE/'mechanics_review.py'),claims={'pivot':dict(source=SOURCE,quote='弹簧使摆臂返回并对皮带背面施加张力',expectation='摆臂和支点共轴，带轮中心保持恒定半径，带背不穿透。')},shots=checks))
    print('frames',offset,'seconds',offset/30)
if __name__=='__main__': main()
