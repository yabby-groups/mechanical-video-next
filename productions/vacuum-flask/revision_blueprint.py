"""Add a scoped recut to the original episode, using its measured source clips."""
from array import array
from copy import deepcopy
import json
from pathlib import Path
import wave

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import ENGINE, load_profile
from scripts.common import filehash, writejson

from .revision_voice import LINES, WORK, director_entry

HERE = Path(__file__).resolve().parent
FRAME_SAMPLES = 1600
FPS = 30
CHANGES = {
    'opening': ('opening-heat', 'opening-question'),
    'shell': ('shell-1',),
    'history': ('history-1',),
    'portable': ('portable-recap',),
    'summary': ('summary-1',),
    'preparation': ('preheat-1', 'preheat-2', 'preheat-3', 'preheat-4'),
}
ORIGINAL_IDS = {
    'opening': 'table', 'shell': 'laboratory', 'history': 'laboratory', 'gas': 'gas',
    'radiation': 'radiation', 'neck': 'neck', 'portable': 'portable',
    'summary': 'return', 'preparation': 'return',
}
OBSERVATIONS = {
    'opening': ('两只同款保温瓶与冷热两杯', '热流一进一出，分别联系到冰水和热茶。', .7),
    'shell': ('同款保温瓶的外观与剖面', '内胆和外壳之间有一圈抽去大部分空气的夹层。', 2.5),
    'history': ('实验台上的开口容器与杜瓦瓶', '低温实验需要减慢液化气体吸热蒸发。', .35),
    'gas': ('两组完整的冷热壁', '抽气前后，两组壁之间的粒子多少明显不同。', .4),
    'summary': ('冷热两只瓶子的剖面', '减慢两个方向的热交换，分别延缓降温和升温。', .4),
    'preparation': ('热水、内胆、接水杯与内塞', '热水温胆、倒掉预热水、重新装茶、内塞复位。', .8),
}


def read(name):
    return json.loads((HERE / name).read_text())


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def split_subtitles(cards, take):
    first = dict(text=cards[0], offset_samples=0)
    if len(cards) == 1:
        return [first]
    with wave.open(take['wav'], 'rb') as audio:
        signal = array('h', audio.readframes(audio.getnframes()))
    step = 480
    energies = [max(abs(value) for value in signal[i:i+step])
                for i in range(0, len(signal), step)]
    active = [i for i, level in enumerate(energies) if level > 420]
    expected = round(active[0] + (active[-1]-active[0])*len(cards[0])/sum(map(len, cards)))
    candidates = range(max(active[0]+42, expected-42), min(active[-1]-42, expected+43))
    split = min(candidates, key=lambda i: sum(energies[i-3:i+4])/800 + abs(i-expected)/20)
    return [first, dict(text=cards[1], offset_samples=split*step)]


def new_speech(segment_id, cursor, scene, take):
    cards = LINES[segment_id][1]
    samples = take['samples']
    duration = (samples + FRAME_SAMPLES - 1) // FRAME_SAMPLES
    # The profile's pauses fit within the seven-frame margin, as in the original edit.
    end = cursor + duration + 7
    row = dict(id=segment_id, text=''.join(cards), knowledge_ids=[scene], start_frame=cursor,
               deadline_frame=end, subtitles=split_subtitles(cards, take))
    return row, director_entry(segment_id, take=take['take']), end


def relative_row(row, first, cursor):
    return dict(row, start_frame=cursor + row['start_frame']-first,
                deadline_frame=cursor + row['deadline_frame']-first)


def build():
    takes = json.loads((WORK / 'voice-takes.json').read_text())
    source = read('timeline.json')
    original = source['plan']
    edit = read('edit.json')
    review = read('mechanics-plan.json')
    review['verifier_sha256'] = filehash(HERE / 'mechanics_review.py')
    review['claims']['preparation-stopper'] = dict(
        review['claims']['stopper'], expectation='内塞抬起、移到瓶口上方，再落到口沿。')
    direction = read('voice_direction.json')
    old = {row['id']: (row, cut) for row, cut in zip(original['shots'], edit['shots'], strict=True)}
    old_actions = {row['id']: row for row in original['actions']}
    old_voices = {row['segment_id']: row for row in direction['segments']}
    old_facts = {row['id']: row for row in source['creative']['discoveries']}
    decisions = dict(actions=[], shots=[], narration=[])
    cuts, pacing, facts, beats, transcript = [], {}, [], [], []
    revised_scene = 'revision_scene.py'
    revised_inputs = ['scene.py', '../quarter-turn-faucet/scene.py', '../../blender/cinematic.py']
    preparation_cues = {}
    cursor = 0
    for shot_id, old_id in ORIGINAL_IDS.items():
        previous, old_cut = old[old_id]
        first, last = previous['start_frame'], previous['end_frame']
        rows = [row for row in original['narration'] if first <= row['start_frame'] < last]
        if shot_id == 'portable':
            rows = rows[:1]
        elif shot_id in CHANGES:
            rows = []
        speech = [relative_row(row, first, cursor) for row in rows]
        voice = [{k: old_voices[row['id']][k] for k in ('segment_id', 'emotion', 'take')
                  if k in old_voices[row['id']]} for row in rows]
        next_line = speech[-1]['deadline_frame'] + 1 if speech else cursor + 6
        timing = {}
        for segment in CHANGES.get(shot_id, ()):
            timing[segment] = (next_line-cursor)/FPS
            row, entry, end = new_speech(segment, next_line, shot_id, takes[segment])
            speech.append(row)
            voice.append(entry)
            next_line = end + 1
            if segment == 'preheat-2':
                next_line = max(next_line, cursor + round((timing[segment]+2.25)*FPS))
            if segment == 'preheat-3':
                next_line += 8
        if shot_id == 'preparation':
            preparation_cues = dict(drain=timing['preheat-2']+.10,
                                    refill=timing['preheat-3']+.17,
                                    seal=timing['preheat-4']-.58)
            if preparation_cues['seal'] - preparation_cues['refill'] < 1.35:
                raise ValueError('Allow time to refill before the stopper moves.')
        count = last-first if shot_id in ('gas', 'radiation', 'neck') else next_line-cursor+9
        if shot_id == 'preparation':
            count += 20
        end = cursor + count

        offset = {'opening': 180, 'history': 350}.get(shot_id, 0)
        cut = dict(deepcopy(old_cut), id=shot_id, frames=count)
        if shot_id in ('opening', 'history', 'portable', 'summary'):
            cut['source_frames'] = last-first
            if offset+count > last-first:
                raise ValueError(f'Recut exceeds the {old_id} source.')
        if shot_id in ('shell', 'gas', 'preparation'):
            cut.update(scene=revised_scene, scene_shot={'shell': 7, 'gas': 2, 'preparation': 8}[shot_id],
                       scene_inputs=list(revised_inputs))
        labels = {
            'opening': '同一室温　·　冷瓶吸热　热瓶放热',
            'shell': '双层瓶壁　·　低压夹层',
            'history': '1892　·　杜瓦玻璃瓶示意',
            'summary': '同一结构　·　双向减慢热交换',
        }
        if shot_id in labels or shot_id == 'portable':
            cut['labels'] = [[.17, count/FPS-.25, labels.get(shot_id, old_cut['labels'][0][2])]]
        if shot_id == 'preparation':
            cut['scene_inputs'].append('revision-cues.json')
            times = preparation_cues
            cut['labels'] = [
                [.17, times['drain'], '用热水温一下内胆'],
                [times['drain'], times['refill'], '倒掉预热用的水'],
                [times['refill'], times['seal'], '装入热茶'],
                [times['seal'], times['seal']+1.27, '拧回内塞'],
                [times['seal']+1.27, count/FPS-.25, '装冰水前也可先把内胆放凉'],
            ]
            cut['mechanics'] = {'evidence': 'research.md'}

        slot = dict(id=shot_id, start_frame=cursor, end_frame=end, source_start_frame=offset)
        if shot_id in old_actions:
            slot['action_views'] = {shot_id: 0}
            decisions['actions'].append(dict(old_actions[shot_id], start_frame=cursor, end_frame=end))
        if shot_id == 'preparation':
            slot['action_views'] = {shot_id: 0}
            decisions['actions'].append(dict(
                id=shot_id, start_frame=cursor, end_frame=end, source_start_frame=0,
                source=bind(revised_scene), start_state='内塞离开瓶口',
                end_state='加茶完成，内塞复位', curve='先移回瓶口上方，再下降旋合',
                constraints='内塞就位后与口沿接触'))

        old_block = '\n'.join(row['text'] for row in original['narration']
                              if first <= row['start_frame'] < last)
        signature = shot_signature(HERE, dict(old_cut, source_start_frame=0),
                                   old_cut['scene_shot'], old_block)
        coverage = deepcopy(review['shots'][signature])
        if shot_id == 'preparation':
            coverage = dict(kind='core', relations={
                'insulated-shell': dict(channels=['wall_gap']),
                'preparation-stopper': dict(channels=['lateral_distance', 'seat_gap'], source_events=[
                    dict(ranges={'lateral_distance': [2.5, 2.6]}, hold_frames=2),
                    dict(ranges={'lateral_distance': [0, .002], 'seat_gap': [-.0001, .001]}, hold_frames=2),
                ]),
            })
        if shot_id == 'summary':
            coverage = dict(kind='auxiliary', basis='沿用双瓶定性剖视，配合已解释的冷热交换总结。')

        fact = dict(old_facts[old_id], id=shot_id)
        design = deepcopy(source['pacing'][old_id])
        increment = design['increments'][0]
        if shot_id in OBSERVATIONS:
            subject, finding, at = OBSERVATIONS[shot_id]
            fact.update(discovery=finding, relevance=subject)
            design.update(watch_task=subject, mechanical_event=finding)
            increment.update(discovery=finding, visual=dict(target=subject, action=finding, payoff=subject))
            middle = cursor + round(at*FPS)
        else:
            middle = cursor + increment['frames'][0]-first
        increment.update(id=f'{shot_id}-finding', knowledge_id=shot_id, frames=[middle, end-10])
        pacing[shot_id] = design
        facts.append(fact)
        decisions['shots'].append(slot)
        decisions['narration'].extend(speech)
        cuts.append(cut)
        beats.append(dict(story_purpose=design['watch_task'], segments=voice))
        transcript.append('\n'.join(row['text'] for row in speech))
        cursor = end
        # The phase dependency for the closing scene must exist before hashing.
        if shot_id == 'preparation':
            writejson(HERE / 'revision-cues.json', dict(preparation=preparation_cues))
        revised_signature = shot_signature(HERE, dict(cut, source_start_frame=offset),
                                           len(cuts)-1, transcript[-1])
        review['shots'][revised_signature] = coverage

    decisions['frame_count'] = cursor
    creative = deepcopy(source['creative'])
    creative.update(
        treatment=bind('treatment-optimized.md'), discoveries=facts,
        decision='第一秒给出热流方向，先落实到现代瓶剖面，再解释历史和三条热路，最后用温胆操作收束。')
    creative['operations']['shot_ids'] = ['opening', 'shell', 'gas', 'radiation', 'preparation']
    writejson(HERE / 'voice-direction-optimized.json',
              plan_direction(decisions, beats, load_profile(), ENGINE, source_root=HERE))
    writejson(HERE / 'timeline-optimized.json', dict(plan=decisions, pacing=pacing, creative=creative))
    writejson(HERE / 'edit-optimized.json', dict(
        edit, output='保温瓶为什么能同时保热和保冷-优化版.mp4',
        timeline='timeline-optimized.json', voice_direction='voice-direction-optimized.json', shots=cuts))
    writejson(HERE / 'mechanics-plan.json', review)
    (HERE / 'narration-optimized.txt').write_text('\n\n'.join(transcript) + '\n')


if __name__ == '__main__':
    build()
