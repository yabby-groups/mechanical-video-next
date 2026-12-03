"""Validate a second, kinematically distinct Treatment on the existing picture clock."""
from pathlib import Path

from mechanical_video_next import joint_timeline as joint, pacing, product_research
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = '同一个钢琴键不用抬到底，为什么还能弹出第二声？'
YAMAHA = 'https://www.yamaha.com/en/musical_instrument_guide/piano/mechanism/'
BEATS = (
    ('strike', 8, '键一按，里面的琴槌从下方敲弦。', '按键把手指位移传给琴槌，琴槌自下往上敲弦。',
     '给击弦和再次击弦一个共同参照。', '槌从弦边落下，第二次按下时它已经准备好了吗？',
     '琴键、琴槌和同一根弦', '同景中键前端下移、槌头上升、接触后离弦。', 'mechanism002.html', 'Grand Piano schematic'),
    ('reset', 12, '按完只松一点，复奏机构把琴槌托在半路。', '复奏机构在琴键只部分释放时准备下一击。',
     '解释等待完整回位为何可以省去。', '用同一组按键输入检验是否多击一次。',
     '琴键起点与槌头中途被托住的位置', '按后少量松手，跟住复奏杠杆接住回落的槌。', 'mechanism003.html', 'Modern action figure and repetition mechanism'),
    ('compare', 12, '同样只松一半，等完全回位的方案还发不出第二声。', '需要完整复位与允许部分复位的机构，在相同输入下出现不同第二击。',
     '把连击来自手更快还是机构更早准备好区分开。', '琴槌负责放开弦，声音还需要另一部件负责终止。',
     '两边共用按键轨迹及琴弦', '两边先有第一击，部分回位后仅现代动作出现第二次接触。', 'mechanism003.html', 'Historical comparison in repetition text, controlled illustration'),
    ('mute', 10, '完全把手松开，制音毡从上面压住弦。', '制音毡接触弦结束振动，击弦和制音由不同部件完成。',
     '解释手指保持和完全释放时声音为何不同。', '回到同一琴键，把击弦、复奏、停声串起来。',
     '从上下两侧夹看的同一根弦', '槌已落回，制音毡稍后从上方接触，定性振动随后消失。', 'mechanism003.html', 'Muting the Sound Is Also Important'),
)


def build():
    research = dict(path='research.md', sha256=filehash(HERE / 'research.md'))
    discoveries, sections = [], []
    plan = dict(shots=[], actions=[], narration=[])
    design = {}
    start = 0
    for sid, seconds, speech, claim, why, connection, target, motion, source, position in BEATS:
        end = start + seconds * joint.FPS
        plan['shots'].append(dict(id=sid, start_frame=start, end_frame=end, source_start_frame=0))
        plan['narration'].append(dict(id=sid, start_frame=start, deadline_frame=end,
                                      text=speech, knowledge_ids=[sid]))
        discoveries.append(dict(id=sid, discovery=claim, relevance=why,
                                limitations='Yamaha 现代动作图，尺寸、调节及历史机构仅作定性对照。',
                                evidence=[dict(research, source=YAMAHA+source, position=position)]))
        sections.append(dict(discovery=sid, why=why, connection=connection, reveal=dict(
            shot=sid, frames=[start + joint.FPS, end - joint.FPS], target=target, action=motion)))
        design[sid] = dict(watch_task=target, camera_reason='给同一琴键和琴弦保留方向参照。',
                           mechanical_event=motion, exit_condition='确认指定状态或第二次触弦。',
                           increments=[], observation=[], events=[])
        start = end
    plan['frame_count'] = start
    treatment = dict(question=TITLE, modes=['因果追踪', '方案对比', '故障探索'], sections=sections)
    facts = product_research.discoveries(discoveries, root=HERE)
    joint.validate(plan, source_root=HERE)
    placed = pacing.place_treatment(plan, design, treatment, facts)
    writejson(HERE / 'treatment.json', treatment)
    writejson(HERE / 'blueprint.json', dict(plan=plan, pacing=placed, research=discoveries,
                                            scope='作者校验的时间轴草案。场景、配音和实际成片尚未制作。'))


if __name__ == '__main__':
    build()
