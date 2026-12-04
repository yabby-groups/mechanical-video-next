"""Measure the replacement lines with the episode's existing CosyVoice profile."""
from pathlib import Path

from mechanical_video_next.joint_timeline import pcm_frames
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import ENGINE, EngineError, Synthesizer, load_profile
from scripts.common import ROOT, writejson

HERE = Path(__file__).resolve().parent
WORK = ROOT / 'work/vacuum-flask/optimization'

# A line can have two subtitle cards without a break in the spoken delivery.
LINES = {
    'opening-heat': ('explanatory', ('热茶往外放热，冰水却从外面吸热。',)),
    'opening-question': ('curious', ('同样的保温瓶，怎么两头都能保？',)),
    'shell-1': ('neutral', ('拆开瓶身，里面有两层壁。', '从两层壁之间抽走大部分空气，就有了低压夹层。')),
    'history-1': ('neutral', ('一八九二年，杜瓦用这种双层玻璃瓶，', '减慢液化气体吸热蒸发。')),
    'portable-recap': ('neutral', ('外盖取下来就是杯子，拧回内塞，瓶口也就封住了。',)),
    'summary-1': ('satisfying', ('热往外走慢了，热茶就凉得慢。', '热从外面进来也慢了，冰水就暖得慢。')),
    'preheat-1': ('explanatory', ('装热茶前，先倒一点热水温一下内胆。',)),
    'preheat-2': ('confident', ('把预热的水倒掉。',)),
    'preheat-3': ('confident', ('再装热茶，拧回内塞。',)),
    'preheat-4': ('reflective', ('内胆先热起来，茶刚倒进去时，损失的热就少一些。',)),
}


def director_entry(segment_id, *, take=None):
    emotion, _ = LINES[segment_id]
    row = dict(segment_id=segment_id, emotion=emotion)
    if take:
        row['take'] = take
    return row


def measure():
    WORK.mkdir(parents=True, exist_ok=True)
    profile = load_profile()
    measured = {}
    missing = []
    with Synthesizer(diagnostics=WORK / 'voice-diagnostics') as service:
        for segment_id, (_, cards) in LINES.items():
            plan = dict(frame_count=600, actions=[],
                        shots=[dict(id='voice', start_frame=0, end_frame=600)],
                        narration=[dict(id=segment_id, text=''.join(cards), knowledge_ids=[segment_id],
                                        start_frame=6, deadline_frame=599)])
            direction = plan_direction(
                plan, [dict(story_purpose='依画面说明保温瓶的热路与日常操作。',
                            segments=[director_entry(segment_id)])],
                profile, ENGINE, source_root=HERE)
            row = direction['segments'][0]
            for take in (None, 'revision-clean-2', 'revision-clean-3', 'revision-clean-4'):
                try:
                    selected = dict(row, take=take) if take else row
                    wav, _ = service.synthesize(selected, profile, ENGINE)
                except EngineError as error:
                    if 'full scale' not in str(error):
                        raise
                    print(segment_id, take, error, flush=True)
                    continue
                samples = pcm_frames(wav)
                measured[segment_id] = dict(samples=samples, wav=str(wav), take=take)
                writejson(WORK / 'voice-takes.json', measured)
                print(segment_id, take, f'{samples / 48000:.3f}s', flush=True)
                break
            else:
                missing.append(segment_id)
    if missing:
        raise RuntimeError('No unclipped voice take for ' + ', '.join(missing))


if __name__ == '__main__':
    measure()
