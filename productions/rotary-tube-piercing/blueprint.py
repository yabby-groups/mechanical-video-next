"""Compile the piercing edit from actual CosyVoice dialogue lengths."""
import argparse
import json
from math import ceil
from pathlib import Path
import runpy
import wave

from mechanical_video_next import channel_narration, joint_timeline as joint
from mechanical_video_next.directed_narration import measure_production
from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.joint_timeline import overlapping_texts
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / 'work' / HERE.name
RECORDING = WORK / 'voice' / 'reading.json'
TITLE = '实心钢坯不用钻，怎么变成空心管？'
FILM = '实心钢坯怎么变成空心管'
DISCOVERIES = {
    'samples': '实心圆坯与带通孔的管坯，同轴端面直接对照',
    'through': '顶头轴向位置没有变化，热钢向前从顶头外面通过',
    'feed': '两只斜辊让钢坯同时旋转和轴向前进',
    'section': '在受控工况下，轴心因多轴应力和延性损伤先出现空穴',
    'forming': '顶头扩孔，固定导向鞋限制非受辊方向的鼓出',
    'outlet': '穿孔产出管坯，后续轧管和定径',
}
LIMITS = '以 ISIJ 论文图 1 的双辊布置和固定导向鞋变体为依据。非精确装机复刻，无生产参数或仿真值。'
INPUTS = ['scene.py','../../blender/cinematic.py']
MOTION = ('through','feed','forming')
RETAKES = ('feed','section','forming','outlet')


def bind(name):
    return dict(path=name,sha256=filehash(HERE/name))


def measure(lines):
    plan = dict(shots=[],actions=[],narration=[])
    cursor = 0
    for (key,line) in zip(DISCOVERIES,lines,strict=True):
        end = cursor + len(line)*12 + 36
        plan['shots'].append(dict(id=key,start_frame=cursor,end_frame=end,source_start_frame=0))
        plan['narration'].append(dict(id=key+'-line',text=line,knowledge_ids=[key],
                                      start_frame=cursor,deadline_frame=end))
        cursor = end
    plan['frame_count'] = cursor
    RECORDING.parent.mkdir(parents=True,exist_ok=True)
    writejson(RECORDING,measure_production(plan,RECORDING.with_suffix('.wav'),source_root=HERE))


def sound(name, start, progress, description, slot):
    synth = runpy.run_path(str(HERE.parent/'impact-wrench'/'foley.py'))
    path = WORK / 'foley' / (name+'.wav')
    path.parent.mkdir(parents=True,exist_ok=True)
    synth['save'](path,synth['motor'](slot,86,101,gain=.046))
    with wave.open(str(path)) as wav:
        length = round(wav.getnframes()/wav.getframerate()*30)
    return dict(id=name+'-roll',action_id=name,kind='contact',start_frame=start,end_frame=start+length,
                event=description,sample=dict(path=str(path.relative_to(ROOT)),sha256=filehash(path)),
                witness=dict(channel='review.pass.front',previous_range=[progress-.12,progress-.0001],
                             range=[progress,progress+.12]))


def compile_edit(lines):
    measured = json.loads(RECORDING.read_text())
    plan = dict(shots=[],actions=[],narration=[])
    signatures, cuts, sounds = {}, [], []
    cursor = 0
    for i, ((key,discovery),line,speech) in enumerate(zip(DISCOVERIES.items(),lines,measured['speech'],strict=True)):
        assert speech['text'] == line, (key,speech['text'])
        start = cursor+3
        deadline = start+ceil((speech['end_sample']-speech['start_sample'])/1600)+2
        end = deadline+(15 if i == len(lines)-1 else 6)
        picture_start = cursor-34 if i == 1 else cursor
        picture_end = end-34 if i == 0 else end
        count = picture_end-picture_start
        scene_file = 'retakes.py' if key in RETAKES else 'film_scene.py'
        scene_inputs = [*INPUTS,'film_scene.py'] if key in RETAKES else INPUTS
        slot = dict(id=key,start_frame=picture_start,end_frame=picture_end,source_start_frame=0)
        plan['shots'].append(slot)
        if key in MOTION:
            slot['action_views']={key:0}
            plan['actions'].append(dict(id=key,start_frame=picture_start,end_frame=picture_end,source_start_frame=0,
                                        source=bind(scene_file),start_state=key,end_state=discovery,
                                        curve='保持机位参照，按镜头的实际时长推进。',constraints=LIMITS))
        plan['narration'].append(dict(id=key+'-line',text=line,start_frame=start,deadline_frame=deadline,
                                      knowledge_ids=[key]))
        cut = dict(id=key,scene=scene_file,scene_shot=i,frames=count,source_start_frame=0,
                   scene_inputs=scene_inputs)
        if key in MOTION:
            cut['mechanics']={'evidence':'research.md'}
        cuts.append(cut)
        if key == 'feed':
            # First bite at X=-1.1 while the red stock is being fed.
            moment = max(1,ceil((((-1.1+2.45)/7.9)-.10)/.39*(count-1)))
            position = -2.45 + 7.9*(.10+.39*moment/(count-1))
            sounds.append(sound(key,cursor+moment,position,'热坯进入斜辊接触段',.85))
        cursor = end
    plan['frame_count'] = cursor
    assert cursor <= 3600
    for i,cut in enumerate(cuts):
        key = cut['id']
        signature = shot_signature(HERE,cut,i,'\n'.join(overlapping_texts(plan,key)))
        if key in MOTION:
            signatures[signature] = dict(kind='core',relations={'pass':dict(
                channels=['front','tip','contact','bore','feed_sign'],events=[])})
        else:
            signatures[signature] = dict(kind='auxiliary',basis=DISCOVERIES[key])
    creative = dict(question=TITLE,phenomenon=next(iter(DISCOVERIES.values())),
                    decision='先给端面反差，再沿不动的顶头与移动亮标看机械动作。',
                    research=bind('research.md'),treatment=bind('treatment.md'),
                    discoveries=[dict(id=k,discovery=v,relevance=v,limitations=LIMITS,
                                      evidence=[dict(bind('research.md'),source='research.md',position='设备及可入片的事实')])
                                 for k,v in DISCOVERIES.items()])
    writejson(HERE/'timeline.json',dict(plan=plan,creative=creative,sounds=sounds))
    writejson(HERE/'edit.json',dict(title=TITLE,output=FILM+'.mp4',timeline='timeline.json',
                                   visual_pipeline=1,composition='ffmpeg',preview_step=3,
                                   bgm='assets/audio/bgm/君哥拆机器-V7.wav',shots=cuts))
    writejson(HERE/'mechanics-plan.json',dict(evidence=bind('research.md'),verifier_sha256=filehash(HERE/'mechanics_review.py'),
               claims={'pass':dict(source='research.md',quote='顶头沿轴向受顶杆支撑，论文所用顶头可自由旋转',
                        expectation='钢坯向前，顶头轴向固定，钢环不穿过顶头实体，双辊接触侧均向前带料。')},shots=signatures))
    print(f'{cursor/30:.3f}s, {len(cuts)} shots, {len(sounds)} witnessed Foley cues')


def place_recording(version):
    # Reuse the channel-validated takes and captions, then re-verify the
    # sample-identical placement on this picture edit.
    reading = json.loads(RECORDING.read_text())
    plan = json.loads((HERE/'timeline.json').read_text())['plan']
    specs = channel_narration.specs(plan,{})
    takes = {row['id']:row for row in reading['speech']}
    for spec in specs:
        clip = takes[spec['id']]
        if clip['text'] != spec['text']:
            raise ValueError('The edit has changed the measured narration')
        spec['subtitles'] = clip['subtitles']

    def take(spec):
        clip = takes[spec['id']]
        return joint.bound(clip['audio']),clip['cache'],0,0

    assembly = WORK/'episode'
    if version == 'preview':
        assembly /= 'preview'
    result = joint.measure(dict(plan,narration=specs),None,assembly/'narration.wav',
                           directed_sentence=take,voice=reading['voice'],source_root=HERE)
    for key in ('actual_engine','selected_engine','synthesis_basis','voice_profile_sha256',
                'voice_direction','channel_validation'):
        result[key] = reading[key]
    result['plan'] = plan
    receipt = assembly/'narration-timeline.json'
    writejson(receipt,result)
    joint.receipt(plan,joint.binding(receipt))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--measure',action='store_true')
    parser.add_argument('--place-recording',choices=('preview','formal'))
    args=parser.parse_args()
    lines=(HERE/'narration.txt').read_text().splitlines()
    if args.place_recording:
        place_recording(args.place_recording)
    else:
        (measure if args.measure else compile_edit)(lines)
