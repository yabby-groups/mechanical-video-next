"""Prepare the quartz release with shorter on-screen labels."""
import json
import os
from pathlib import Path
import sys

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile
from scripts.common import filehash, writejson
from .blueprint import captions
from .revision_divider import render

HERE = Path(__file__).resolve().parent
WORK = Path('work/quartz-wall-clock/publication')
GEARS = '两级齿轮合计减速三十倍。转子转一百八十度，秒针就走六度。齿轮也把节拍传给分针和时针。'
LABELS = {
    '1959 年广播用钟 → 1969 年石英腕表 · 示意': '1959 年广播用钟 → 1969 年石英腕表',
    '单线圈步进电机 · 放慢示意': '单线圈步进电机 · 慢放',
    '减速比教学模型 · 6 × 5 = 30': '两级减速 · 6 × 5 = 30',
    '同走 3 秒 · 左跳秒 / 右扫秒（示意）': '同走 3 秒 · 左跳秒 / 右扫秒',
}


def read(path):
    return json.loads(path.read_text())


def measure(row):
    with Synthesizer(diagnostics=WORK/'voice-diagnostics') as service:
        for attempt in range(6):
            spec = dict(row,text=GEARS,take=f'publication-{attempt}')
            try:
                _, receipt = service.synthesize(spec,load_profile(),'cosyvoice3')
            except EngineError as error:
                print(str(error),flush=True)
                continue
            print(receipt['samples'],flush=True)
            writejson(WORK/'speech.json',{'samples':receipt['samples'],'take':spec['take']})
            return
    raise RuntimeError('Could not obtain the release line')


def main():
    voice = read(HERE/'revision-voice-direction.json')
    line = next(row for row in voice['segments'] if row['segment_id']=='gears-2')
    if '--measure' in sys.argv:
        measure(line)
        return
    edit = read(HERE/'revision-edit.json')
    timeline = read(HERE/'revision-timeline.json')
    mechanics = read(HERE/'mechanics-plan.json')
    original_audio = read(HERE.parents[1]/'work/quartz-wall-clock/revision/episode/narration-timeline.json')
    speech = original_audio['speech']
    narration = next(row for row in timeline['plan']['narration'] if row['id']=='gears-2')
    measured = read(WORK/'speech.json')
    assert measured['samples'] <= (narration['deadline_frame']-narration['start_frame'])*1600
    line.update(text=GEARS,take=measured['take'])
    narration.update(text=GEARS,subtitles=captions(GEARS,measured['samples']))
    for index,(cut,slot) in enumerate(zip(edit['shots'],timeline['plan']['shots'],strict=True)):
        rows = [row for row in speech if row['start_sample']<slot['end_frame']*1600
                and row['end_sample']>slot['start_frame']*1600]
        old_words = '\n'.join(row['text'] for row in rows)
        prior = mechanics['shots'][shot_signature(
            HERE,dict(cut,scene_shot=cut.get('scene_shot',index),source_start_frame=0),index,old_words)]
        for label in cut.get('labels',[]):
            label[2] = LABELS.get(label[2],label[2])
        if slot['id']=='divider':
            timings = {row['id']:row['start_frame']-slot['start_frame']
                       for row in timeline['plan']['narration']}
            clip = WORK/'divider.mp4'
            render(clip,slot['end_frame']-slot['start_frame'],timings['divider-2']-4,
                   timings['divider-3'],publication=True)
            cut['picture'] = dict(path=os.path.relpath(clip.resolve(),HERE),sha256=filehash(clip))
        words = '\n'.join(GEARS if row['id']=='gears-2' else row['text'] for row in rows)
        signature = shot_signature(HERE,dict(cut,scene_shot=cut.get('scene_shot',index),
                                   source_start_frame=0),index,words)
        mechanics['shots'][signature] = prior
    edit.update(output='石英钟的秒针为什么每秒跳一次-发布版.mp4',timeline='publication-timeline.json',
                voice_direction='publication-voice-direction.json')
    writejson(HERE/'publication-edit.json',edit)
    writejson(HERE/'publication-timeline.json',timeline)
    writejson(HERE/'publication-voice-direction.json',voice)
    writejson(HERE/'mechanics-plan.json',mechanics)


if __name__=='__main__':
    main()
