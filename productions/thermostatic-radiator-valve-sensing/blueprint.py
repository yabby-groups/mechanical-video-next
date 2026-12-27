"""Measure the complete original read, then bind picture, sound and evidence for MV-002."""
import argparse
import json
from math import ceil
from pathlib import Path
import sys
import wave

from mechanical_video_next.directed_narration import measure_production
from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.joint_timeline import overlapping_texts
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from story import CUT, DISCOVERIES, GROUPS, TITLE

WORK = ROOT / 'work' / HERE.name
LIMITS = 'K 6000-00.500 + Standard DN15 2201-02.000。开度位移放大，热响应压缩，空气和水流仅作定性示意。远传构型用外部轮廓和路径图解。'
CLAIMS = {
    'dial': ('安装在通风处的内置感温头水平放置', '刻度始终保持三档，固定指针纹丝不动。', ['setting']),
    'seat': ('黑色 EPDM 阀瓣朝固定阀座靠近', '阀瓣和阀杆保持同轴，阀簧抵住肩部，簧圈保留间距。', ['gap','spring_length','contact_error','coil_clearance']),
    'bulb': ('液体热胀驱动波纹管和推杆', '波纹管活动端与细杆的工作端接触。', ['span','rod','plate_error']),
    'cloth': ('帘子和暖气片围住了感温头', '帘边越过感温头投影，然后收至散热器一侧。', ['pulled','edge_y']),
}
INPUTS = ['story.py', '../thermostatic-radiator-valve/product.py', '../thermostatic-radiator-valve/studio.py',
          '../thermostatic-radiator-valve/room.py', '../thermostatic-radiator-valve/graphics.py',
          '../thermostatic-radiator-valve/mechanics_review.py', '../../blender/cinematic.py']
RECORDING = WORK / 'voice' / 'reading.json'


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def record(lines):
    RECORDING.parent.mkdir(parents=True, exist_ok=True)
    plan = dict(shots=[], actions=[], narration=[])
    cursor = index = 0
    for group in GROUPS:
        start = cursor
        for key in group:
            text = lines[index]
            end = cursor + len(text) * 12 + 36
            plan['narration'].append(dict(id=f'line-{index+1:02}', text=text, knowledge_ids=[group[0]],
                                          start_frame=cursor, deadline_frame=end))
            cursor = end
            index += 1
        plan['shots'].append(dict(id=group[0], start_frame=start, end_frame=cursor, source_start_frame=0))
    assert index == len(lines)
    plan['frame_count'] = cursor
    writejson(RECORDING, measure_production(plan, RECORDING.with_suffix('.wav'), source_root=HERE))


def sound(key, start, frame, label, filename, channel, before, after):
    sample = WORK / 'foley' / (filename + '.wav')
    with wave.open(str(sample)) as audio:
        length = round(audio.getnframes() / audio.getframerate() * 30)
    return dict(id=key+'-foley', action_id=key, kind='slide' if 'curtain' in filename else 'release',
                start_frame=start+frame, end_frame=start+frame+length, event=label,
                sample=dict(path=str(sample.relative_to(ROOT)), sha256=filehash(sample)),
                witness=dict(channel='review.'+channel, previous_range=before, range=after))


def compile_cut(lines):
    receipt = json.loads(RECORDING.read_text())
    plan = dict(narration=[], shots=[], actions=[])
    cuts, sounds, observed = [], [], {}
    cursor = index = 0
    for i, (group, speech) in enumerate(zip(GROUPS, receipt['speech'], strict=True)):
        end_index = index + len(group)
        assert speech['text'] == ''.join(lines[index:end_index]), group
        start = cursor + 3
        deadline = start + ceil((speech['end_sample'] - speech['start_sample']) / 1600) + 2
        end = deadline + (16 if i == len(GROUPS)-1 else 6)
        captions = iter(speech['subtitles'])
        words = []
        for line in lines[index:end_index]:
            caption = next(captions)
            words.append(start + round(caption['offset_samples'] / 1600))
            text = caption['text']
            while len(text) < len(line):
                text += next(captions)['text']
            assert text == line, (line, text)
        assert next(captions, None) is None
        starts = [cursor, *words[1:], end]
        for j, (key, a, b) in enumerate(zip(group, starts, starts[1:])):
            plan['shots'].append(dict(id=key, start_frame=a, end_frame=b, source_start_frame=0,
                                      action_views={key:0}))
            plan['actions'].append(dict(id=key, start_frame=a, end_frame=b, source_start_frame=0,
                                        source=bind('scene.py'), start_state=key, end_state=DISCOVERIES[key],
                                        curve='保留固定参照，动作在实录的知识句内发生', constraints=LIMITS))
            plan['narration'].append(dict(id=f'line-{index+1:02}', text=lines[index], start_frame=words[j],
                                         deadline_frame=words[j+1] if j+1<len(words) else deadline,
                                         knowledge_ids=list(group)))
            cuts.append(dict(id=key, scene='scene.py', scene_shot=len(cuts), frames=b-a, source_start_frame=0,
                             scene_inputs=INPUTS, mechanics={'evidence':'research.md'}))
            if key == 'uncover':
                sounds.append(sound(key,a,50,'窗帘滑开','curtain-draw-cc0','cloth.pulled',[.9999,1],[.99,.9998]))
            if key == 'throat':
                sounds.append(sound(key,a,17,'阀口开始收窄','flow-down-cc0','seat.gap',[2.4998,2.5002],[2.47,2.4997]))
            if key == 'return':
                sounds.append(sound(key,a,139,'阀瓣回程，间隙增大','flow-up-cc0','seat.gap',[.6198,.6202],[.6203,.65]))
            index += 1
        cursor = end
    plan['frame_count'] = cursor
    assert index == len(lines) and cursor <= 3600
    for i, cut in enumerate(cuts):
        key = cut['id']
        ident = shot_signature(HERE,cut,i,'\n'.join(overlapping_texts(plan,key)))
        relations = {}
        selected = ('seat','bulb') if key in CUT else ('dial',)
        if key in {'reveal','pocket','partition','uncover'}:
            selected += ('cloth',)
        states = {
            'liquid': {'seat': [3.8]}, 'thrust': {'seat': [3.8,2.5]},
            'throat': {'seat': [2.5,.62]}, 'return': {'seat': [.62,3.8]},
            'reveal': {'cloth': [.81,1]}, 'pocket': {'cloth': [1]}, 'partition': {'cloth': [1]},
            'uncover': {'cloth': [1,0]},
        }
        for relation in selected:
            channel = CLAIMS[relation][2][0]
            values = [3] if relation == 'dial' else states.get(key, {}).get(relation, [])
            events = [dict(hold_frames=2, ranges={channel:[v-.018,v+.018]}) for v in values]
            relations[relation] = dict(channels=CLAIMS[relation][2], events=events)
        observed[ident] = dict(kind='core', relations=relations)
    creative = dict(question=TITLE, phenomenon='房间里还冷，窗帘围住的温控头却能让暖气提前减流。',
                    decision='先看同一房间的两处空气，再固定机位比较阀口的缩小与回开，最后把测温点移出罩子。',
                    research=bind('research.md'), treatment=bind('treatment.md'),
                    discoveries=[dict(id=k,discovery=v,relevance=v,limitations=LIMITS,
                                      evidence=[dict(bind('research.md'),source='research.md',position='型号与边界')])
                                 for k,v in DISCOVERIES.items()])
    writejson(HERE/'timeline.json',dict(plan=plan,creative=creative,sounds=sounds))
    writejson(HERE/'edit.json',dict(title=TITLE,output='温控阀感受哪里的温度.mp4',visual_pipeline=1,composition='ffmpeg',
                                   bgm='assets/audio/bgm/君哥拆机器-V7.wav',timeline='timeline.json',preview_step=3,shots=cuts))
    writejson(HERE/'mechanics-plan.json',dict(evidence=bind('research.md'),verifier_sha256=filehash(HERE/'mechanics_review.py'),
               claims={k:dict(source='research.md',quote=q,expectation=e) for k,(q,e,_) in CLAIMS.items()},shots=observed))
    print(f'{cursor/30:.3f}s, {len(cuts)} shots, {len(sounds)} witnessed Foley cues')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--measure', action='store_true')
    args = parser.parse_args()
    lines = (HERE/'narration.txt').read_text().splitlines()
    if args.measure:
        record(lines)
    else:
        compile_cut(lines)


if __name__ == '__main__':
    main()
