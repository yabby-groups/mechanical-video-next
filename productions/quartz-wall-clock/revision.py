"""Compile the opening, divider, and sweep recut of the wall clock episode."""
from copy import deepcopy
import json
from math import ceil
import os
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import ROOT, filehash, writejson
from .blueprint import captions
from .revision_divider import render
from .revision_voice import HERE, LINES, WORK

ACTUAL = ('原版 00:03.80 才出现机芯。新片第一跳后说明半圈与六度。'
          '原版分频面板约 22 秒，改为共用时间轴。双表约等 7.7 秒才起走，改为开口即示范。')


def load(name):
    return json.loads((HERE/name).read_text())


def bind(name):
    return dict(path=name,sha256=filehash(HERE/name))


def recut():
    doc = load('timeline.json')
    first = doc['plan']
    voice = load('voice_direction.json')
    edit = load('edit.json')
    mechanics = load('mechanics-plan.json')
    original_shots = deepcopy(first['shots'])
    original_speech = {row['id']:row for row in first['narration']}
    new_voice = json.loads((WORK/'speech.json').read_text())
    omitted = {'reveal-2'}
    revised_timing = {
        'dial': ('dial-1',),
        'reveal': ('dial-2','reveal-1'),
        'divider': ('divider-1','divider-2','divider-3'),
        'sweep': ('sweep-1','sweep-2'),
    }
    cursor = 0
    clock = {}
    new_speech = []
    for index, (slot, original, cut) in enumerate(zip(first['shots'],original_shots,edit['shots'],strict=True)):
        sid = slot['id']
        before = original['start_frame']
        length = original['end_frame']-before
        local = [deepcopy(row) for row in original_speech.values() if before <= row['start_frame'] < original['end_frame']]
        if sid in revised_timing:
            local = []
            start = {'dial':4,'reveal':34,'divider':4,'sweep':4}[sid]
            for key in revised_timing[sid]:
                row = deepcopy(original_speech[key])
                if key in LINES:
                    samples = new_voice[key]['samples']
                    row.update(text=LINES[key],subtitles=captions(LINES[key],samples))
                else:
                    samples = load('speech-samples.json')[key]
                row.update(start_frame=cursor+start,deadline_frame=cursor+start+ceil(samples/1600)+5)
                local.append(row)
                start = row['deadline_frame']-cursor+1
            length = 36 if sid=='dial' else start+12
            if sid=='reveal':
                board = (local[-1]['start_frame']-cursor)/30 + 1.45
                clock['1'] = dict(speech=[0,board],board=board)
                cut.update(scene='revision_scene.py',scene_inputs=[
                    'scene.py','revision-clock.json','../quarter-turn-faucet/scene.py'])
                cut['labels'] = [[.15,board,'输入转半圈 · 秒针走一格'],
                                 [board,length/30-.12,'机芯电路 · 产生步进节拍']]
            if sid=='sweep':
                start_at = (local[-1]['start_frame']-cursor)/30 - 1.23
                clock['8'] = dict(start=start_at)
                cut.update(scene='revision_scene.py',scene_inputs=[
                    'scene.py','revision-clock.json','../quarter-turn-faucet/scene.py'])
                cut['labels'] = [[.15,length/30-.12,'同走 3 秒 · 左跳秒 / 右扫秒（示意）']]
            if sid=='divider':
                trace_at = local[1]['start_frame']-cursor-4
                result_at = local[2]['start_frame']-cursor
                picture = WORK/'divider.mp4'
                render(picture,length,trace_at,result_at)
                for name in ('scene','scene_shot','scene_inputs','labels'):
                    del cut[name]
                cut['picture'] = dict(path=os.path.relpath(picture.resolve(),HERE),sha256=filehash(picture))
            if sid=='dial':
                # Reuse the long original source. Only the visible interval is shorter.
                cut['source_frames'] = original['end_frame']-before
        else:
            for row in local:
                row['start_frame'] += cursor-before
                row['deadline_frame'] += cursor-before
        new_speech.extend(local)
        slot.update(start_frame=cursor,end_frame=cursor+length)
        cut['frames'] = length
        increment = doc['pacing'][sid]['increments'][0]
        old_start = increment['frames'][0]-before
        increment['frames'] = [cursor+min(old_start,length-12),cursor+length-4]
        if sid=='divider':
            increment['frames'][0] = cursor+trace_at
            increment['visual'].update(target='同一时间轴上的两个波形',
                action='输入两个周期，输出一个周期',payoff='15 级连续减半得到每秒一个周期')
            increment['discovery'] = '一次减半的输入与输出可以直接沿同一时间轴数出来'
        if sid=='sweep':
            increment['frames'][0] = cursor+round((start_at+1)*30)
        cursor+=length

    for action in first['actions']:
        slot = next(row for row in first['shots'] if row['id']==action['id'])
        action.update(start_frame=slot['start_frame'],end_frame=slot['end_frame'])
    for row in new_speech:
        if row['id']=='dial-1':
            row['knowledge_ids']=['dial','reveal']
    first['narration'] = new_speech
    first['frame_count'] = cursor
    by_id = {row['id']:row for row in new_speech}
    voice['segments'] = [row for row in voice['segments'] if row['segment_id'] not in omitted]
    for row in voice['segments']:
        key = row['segment_id']
        if key in {entry for keys in revised_timing.values() for entry in keys}:
            slot = by_id[key]
            row['target_duration_ms'] = (slot['deadline_frame']-slot['start_frame'])*1000//30
        if key in LINES:
            row['text'] = LINES[key]
            row.pop('take', None)
            if take := new_voice[key]['take']:
                row['take'] = take
        if key == 'dial-1':
            row['scene_id'] = 'dial'

    writejson(HERE/'revision-clock.json',clock)
    doc['creative']['treatment'] = bind('treatment-revision.md')
    doc['creative']['decision'] += ACTUAL
    divider = next(row for row in doc['creative']['discoveries'] if row['id']=='divider')
    divider['discovery'] = '两个同窗输入周期换一个输出周期，连续减半十五次得到 1 Hz。'
    writejson(HERE/'revision-timeline.json',doc)
    writejson(HERE/'revision-voice-direction.json',voice)
    edit.update(output='石英钟的秒针为什么每秒跳一次-优化版.mp4',timeline='revision-timeline.json',
                voice_direction='revision-voice-direction.json')
    writejson(HERE/'revision-edit.json',edit)

    old_edit = load('edit.json')
    for index, (cut,slot) in enumerate(zip(edit['shots'],first['shots'],strict=True)):
        if slot['id'] not in revised_timing:
            continue
        original = original_shots[index]
        original_lines = '\n'.join(row['text'] for row in original_speech.values()
            if original['start_frame']<=row['start_frame']<original['end_frame'])
        original_signature = shot_signature(HERE,dict(old_edit['shots'][index],source_start_frame=0),index,original_lines)
        entry = deepcopy(mechanics['shots'][original_signature])
        signed_cut = dict(cut,scene_shot=cut.get('scene_shot',index),source_start_frame=0)
        lines = '\n'.join(row['text'] for row in new_speech
            if row['start_frame']<slot['end_frame'] and row['deadline_frame']-5>slot['start_frame'])
        if slot['id']=='reveal':
            entry['relations']['train']['events'] = [
                {'ranges': {'rotor':[-3.142,-3.141]},'hold_frames':8},
                {'ranges': {'rotor':[-6.284,-6.282], 'dial':[-.210,-.209]},'hold_frames':8},
            ]
        if slot['id']=='sweep':
            entry['relations']['compare']['events'] = [
                {'ranges':{'dial':[-.001,.001],'sweep':[.12,.89]},'hold_frames':5},
                {'ranges':{'dial':[2.99,3.01],'sweep':[2.99,3.01]},'hold_frames':8},
            ]
        mechanics['shots'][shot_signature(HERE,signed_cut,index,lines)] = entry
    writejson(HERE/'mechanics-plan.json',mechanics)


if __name__ == '__main__':
    recut()
