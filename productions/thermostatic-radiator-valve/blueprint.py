"""Bind the channel recording, controls and real foley to the existing Producer timeline."""
import argparse
import json
import sys
import wave
from pathlib import Path
from math import ceil
from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.joint_timeline import overlapping_texts
from scripts.common import filehash,writejson
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from story import TITLE, IDS, GROUPS, CUES, DISCOVERIES, CUT, ROOM, DIAL

LIMITS='K 6000-00.500 与 Standard DN15，热水条件相同。阀口位移放大，热响应时间压缩，流量和空气轨迹仅作定性说明。'
CLAIMS={
    'dial':('刻度是室温目标，影响阀在什么温度开始收小。','固定三角指针与可动刻度分离，3 约 20°C，5 约 28°C。'),
    'seat':('黑色 EPDM 阀瓣向固定金属座移动','阀瓣与杆同轴，开度不越限。复位簧接触随动挡肩，最小螺距仍大于线径。'),
    'bulb':('经波纹管与执行件推动阀杆','波纹管活动端与推杆同步，安全簧抵住推杆。'),
    'cloth':('帘子把散热器与感温头包在一处','布边跨过阀头的投影，拉开后不再遮住阀头。'),
    'airway':('流通的空气有助于这个位置更接近室温','室内空气接近白壳长孔时刻度不改变。'),
}
CHANNELS={
    'dial':['setting'],'seat':['gap','spring_length','contact_error','coil_clearance'],
    'bulb':['span','rod','plate_error'],'cloth':['pulled','edge_y'],'airway':['outer_air','setting'],
}
EVENTS={
    'dial':{'turn':[3,5],'open':[5],'limit':[3,5],'numbers':[5,3],'target':[3,5],
            'roomwarm':[3],'reserve':[3,5]},
    'seat':{'open':[3.8],'limit':[3.8],'expand':[3.8,2.8],'pin':[2.8,.62],
            'reduce':[.62],'spring':[.62,3.8],'roomwarm':[3.8,.62],'reserve':[.62,3.8],
            'early':[3.8,.62]},
    'cloth':{'draw':[0,1],'pocket':[1],'uncover':[1,0]},
    'bulb':{'expand':[29.75,28.75],'pin':[28.75,26.57],'spring':[26.57,29.75]},
}

def bind(name):
    return dict(path=name,sha256=filehash(HERE/name))


def mechanics(cuts,plan):
    shots={}
    for idx,cut in enumerate(cuts):
        key=cut['id']
        script='\n'.join(overlapping_texts(plan,key))
        ident=shot_signature(HERE,cut,idx,script)
        rel={}
        for name,used in [('seat',CUT),('dial',DIAL),('bulb',{'expand','pin','passive','spring','capsule'}),
                          ('cloth',{'pocket','draw','uncover'}),('airway',{'slots','local'})]:
            if key not in used:continue
            vals=EVENTS.get(name,{}).get(key,())
            events=[dict(hold_frames=2,ranges={CHANNELS[name][0]:[v-.018,v+.018]}) for v in vals]
            if name=='seat' and key in ('open','limit'):
                events=[dict(hold_frames=cut['frames']-1,ranges={'gap':[3.799,3.801]})]
            rel[name]=dict(channels=CHANNELS[name],events=events)
        shots[ident]=dict(kind='core',relations=rel)
    return dict(evidence=bind('research.md'),verifier_sha256=filehash(HERE/'mechanics_review.py'),
        claims={k:dict(source='research.md',quote=q,expectation=ex) for k,(q,ex) in CLAIMS.items()},shots=shots)


def sound(key,start,kind,offset,relation,ch,before,after):
    f=ROOT/'work'/HERE.name/'foley'/(kind+'.wav')
    with wave.open(str(f)) as audio:
        frames=round(audio.getnframes()/audio.getframerate()*30)
    label={'knob-turn':'手轮旋转','curtain-draw-cc0':'窗帘滑动',
           'flow-down-cc0':'阀口收窄，热水声减弱','flow-up-cc0':'阀口回开，水声增强'}[kind]
    return dict(id=key+'-'+kind,action_id=key,
        kind='slide' if 'flow' not in kind else ('contact' if 'down' in kind else 'release'),
        start_frame=start+offset,end_frame=start+offset+frames,event=label,
        sample=dict(path=str(f.relative_to(ROOT)),sha256=filehash(f)),
        witness=dict(channel=f'review.{relation}.{ch}',previous_range=before,range=after))


def record(lines,path):
    """Measure the nine continuous paragraphs before deciding picture lengths."""
    from mechanical_video_next.directed_narration import measure_production
    path.parent.mkdir(parents=True,exist_ok=True)
    plan=dict(shots=[],actions=[],narration=[])
    cursor=first=0
    for last,parts in GROUPS:
        start=cursor
        key=parts[0][0]
        for j in range(first,last):
            # These generous audition slots are discarded when the cut is built.
            stop=cursor+len(lines[j])*11+24
            plan['narration'].append(dict(id=f'line-{j+1:02}',text=lines[j],knowledge_ids=[key],
                                          start_frame=cursor,deadline_frame=stop))
            cursor=stop
        plan['shots'].append(dict(id=key,start_frame=start,end_frame=cursor,source_start_frame=0))
        first=last
    plan['frame_count']=cursor
    measured=measure_production(plan,path.with_suffix('.wav'),source_root=HERE)
    writejson(path,measured)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--recording',type=Path,default=ROOT/'work'/HERE.name/'voice'/'reading.json')
    parser.add_argument('--selection',type=Path,default=HERE/'selection.json')
    parser.add_argument('--measure',action='store_true',help='Record changed paragraphs before compiling')
    args=parser.parse_args()
    lines=(HERE/'narration.txt').read_text().splitlines()
    if args.measure:record(lines,args.recording)
    recorded=json.loads(args.recording.read_text())
    selection=json.loads(args.selection.read_text())
    if 'episode_topic_selection' in selection:selection=selection['episode_topic_selection']
    selection['account_evidence']=bind('account-evidence.json')
    plan=dict(narration=[],shots=[],actions=[])
    cuts=[];sounds=[]
    left=0
    cursor=0
    for i,((last,parts),speech) in enumerate(zip(GROUPS,recorded['speech'],strict=True)):
        ids=[k for k,_ in parts]
        assert speech['text']==''.join(lines[left:last]),ids
        group_start=cursor
        start=cursor+(4 if not i else 2)
        deadline=start+ceil((speech['end_sample']-speech['start_sample'])/1600)+1
        end=deadline+(22 if i==len(GROUPS)-1 else 6)
        # Follow the re-recorded words. The spring begins to move 67 frames
        # after the cut and the dial moves 19 frames into the second turn.
        phrase_starts=[round(row['offset_samples']/1600) for row in speech['subtitles']]
        offsets=[f for _,f in parts[1:]]
        if ids==['reduce','spring','passive']:
            offsets=[phrase_starts[1]-4,phrase_starts[2]+3]
        if ids==['roomwarm','reserve']:
            offsets=[phrase_starts[1]]
        starts=[group_start]+[start+f for f in offsets]+[end]
        for key,a,b in zip(ids,starts,starts[1:]):
            plan['shots'].append(dict(id=key,start_frame=a,end_frame=b,source_start_frame=0,action_views={key:0}))
            plan['actions'].append(dict(id=key,start_frame=a,end_frame=b,source_start_frame=0,
                source=bind('scene.py'),start_state=key,end_state=DISCOVERIES[key],
                curve='按已录语音的帧位置推进机械行程和镜头，起止平滑',constraints=LIMITS))
            inputs=['product.py','studio.py','story.py','graphics.py','../../blender/cinematic.py']
            if key in ROOM:inputs.append('room.py')
            cuts.append(dict(id=key,scene='scene.py',scene_shot=len(cuts),frames=b-a,
                source_start_frame=0,scene_inputs=inputs,mechanics={'evidence':'research.md'}))
            for cue in CUES.get(key,()):sounds.append(sound(key,a,*cue))
        phrase_times=[start+f for f in phrase_starts]+[deadline]
        assert len(phrase_times)==last-left+1
        for j in range(left,last):
            plan['narration'].append(dict(id=f'line-{j+1:02}',text=lines[j],
                start_frame=phrase_times[j-left],deadline_frame=phrase_times[j-left+1],knowledge_ids=ids))
        cursor=end
        left=last
    plan['frame_count']=cursor
    assert [c['id'] for c in cuts]==IDS and cursor<=3600
    creative=dict(question=TITLE,phenomenon='同一只阀从三调到五，冷房间里没有动，接近设定室温时却开大了。',
        decision='让观众先观察同一个阀口，追一次机械传力和回程，再回到家中厚窗帘挡住感温头的情境。',
        research=bind('research.md'),treatment=bind('treatment.md'),topic_selection=selection,
        discoveries=[dict(id=key,discovery=d,relevance=d,limitations=LIMITS,
             evidence=[dict(bind('research.md'),source='research.md',position='型号与边界')])
             for key,d in DISCOVERIES.items()])
    writejson(HERE/'timeline.json',dict(plan=plan,creative=creative,sounds=sounds))
    writejson(HERE/'edit.json',dict(title=TITLE,output=f'{TITLE}-修订版.mp4',visual_pipeline=1,
        composition='ffmpeg',bgm='assets/audio/bgm/君哥拆机器-V7.wav',
        timeline='timeline.json',preview_step=3,shots=cuts))
    path=HERE/'mechanics-plan.json'
    review=mechanics(cuts,plan)
    # Observations are tied to the exported bytes. Never transfer them to a different film.
    if path.exists():
        observed=json.loads(path.read_text(encoding='utf-8')).get('presentation')
        if observed:
            review['presentation']=observed
    writejson(path,review)
    print(f'{cursor} frames, {cursor/30:.3f}s, {len(cuts)} shots, {len(sounds)} sound cues')


if __name__=='__main__':main()
