"""Measure original narration with the production voice before freezing picture timing."""
import argparse
import json
import math
from pathlib import Path
import re

from scripts.common import filehash, writejson


def speech_phrases(narration):
    """Author measured-width utterances before TTS; never invent later cue cuts."""
    from .text_layout import load_style,measure_text,split_text
    style=load_style()
    capacity=style['subtitle']['safe_box'][2]-style['subtitle']['safe_box'][0]
    phrases=[];pending=''
    for text in narration:
        for part in re.split(r'(?<=[，。？！；：])',text):
            part=part.strip()
            if pending and measure_text(pending+part,style=style)['width']>capacity:
                phrases.append(pending);pending=''
            pending+=part
            if len(pending)>=8:
                phrases.extend(split_text(pending,style=style) if measure_text(pending,style=style)['width']>capacity else [pending])
                pending=''
    if pending:
        if phrases and len(pending)<8 and measure_text(phrases[-1]+pending,style=style)['width']<=capacity:
            phrases[-1]+=pending
        else:
            phrases.append(pending)
    return phrases


def prepare(task, script, env_file=None):
    from scripts.narration import synthesize_shot
    from .directed_narration import measure_production
    from .voice_engines import ENGINE, Synthesizer, load_profile
    from .workflow import load, require_visual_story_review
    from .production_contract import NATURAL_SCIENCE, PRESENTATION_STYLE, validate_audience_copy, creative_first
    data=load(task)
    script=Path(script)
    content=json.loads(script.read_text())
    if content.get('task_id') != data['id']:
        raise ValueError('Original script must belong to this task')
    require_visual_story_review(task)
    from . import joint_timeline
    if joint_timeline.enabled(data):
        if not joint_timeline.enabled(content):
            raise ValueError('The task requires a joint Blueprint timeline')
        plan = joint_timeline.validate(content['timeline'], content.get('shots'))
        from . import director_audio
        shared = Path(task) / 'shared'
        if director_audio.enabled(data):
            music_document = {key: value for key, value in content.items() if key not in director_audio.POLICY_FIELDS}
            music_document.update({key: data[key] for key in director_audio.POLICY_FIELDS if key in data})
            music_plan = director_audio.plan_direction(music_document)
            direction = shared / 'audio_intent.json'
            writejson(direction, music_plan)
        for segment in plan['narration']:
            validate_audience_copy({'narration': [segment['text']]}, creative=True)
        result = measure_production(plan, shared / 'narration.wav', beats=content.get('voice_beats'),
                                    direction=content.get('voice_direction'))
        result['task_id'] = data['id']
        result['script'] = joint_timeline.binding(script)
        if director_audio.enabled(data):
            result['audio_intent'] = joint_timeline.binding(direction)
        writejson(shared / 'timeline.json', result)
        return result
    chapters=content.get('chapters',[])
    if not chapters or len({c['id'] for c in chapters}) != len(chapters):
        raise ValueError('Unique original script chapters required')
    if data.get(PRESENTATION_STYLE) == NATURAL_SCIENCE:
        for chapter in chapters:
            validate_audience_copy(chapter, creative=creative_first(data))
    profile = load_profile()
    rows, cursor = [], 0
    with Synthesizer() as service:
        for chapter in chapters:
            phrases = speech_phrases(chapter['narration'])
            audio, cues, key, hit = synthesize_shot(
                dict(id=chapter['id'], narration=phrases), profile, service=service)
            count = math.ceil((cues[-1]['end'] + .2) * 30)
            rows.append(dict(id=chapter['id'], start_frame=cursor, frame_count=count,
                             seconds=count / 30, narration=phrases, subtitles=phrases, cues=cues,
                             audio=joint_timeline.binding(audio), audio_key=key, cache_hit=hit,
                             knowledge_ids=chapter['knowledge_ids']))
            cursor += count
    result=dict(schema_version=1,task_id=data['id'],voice=profile['id'],actual_engine=ENGINE,fps=30,
                script={'path':str(script.resolve()),'sha256':filehash(script)},
                frame_count=cursor,seconds=cursor/30,shots=rows,
                timing_basis='Measured individual synthesized utterances; no character-based alignment',
                listening='UNKNOWN')
    writejson(Path(task)/'shared/timeline.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',type=Path)
    parser.add_argument('--script',required=True,type=Path)
    parser.add_argument('--env-file',type=Path)
    args=parser.parse_args()
    report=prepare(args.task,args.script,args.env_file)
    print(json.dumps({'timeline':str(args.task/'shared/timeline.json'),'seconds':report['seconds'],'listening':'UNKNOWN'}))


if __name__=='__main__':
    main()
