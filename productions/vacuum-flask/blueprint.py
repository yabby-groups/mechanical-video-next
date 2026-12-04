"""Build the joint timeline of the vacuum flask film."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import ENGINE, load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = '保温瓶怎么同时保热和保冷？'
MODERN = 'https://www.thermos.jp/product/detail/ffx-901.html'
RI = 'https://www.rigb.org/explore-science/explore/collection/james-dewars-vacuum-flask'
HEAT = 'https://openstax.org/books/college-physics-2e/pages/14-4-heat-transfer-methods'
RADIATION = 'https://openstax.org/books/college-physics-2e/pages/14-7-radiation'
SHOTS = (
    ('table', '同一室温　·　冷热两杯',
     '冰块、热茶、两只外形相同的瓶子', '热路箭头分别指向冷瓶和远离热瓶', HEAT, '14.4 Heat Transfer Methods'),
    ('laboratory', '1892　·　杜瓦玻璃瓶示意',
     '实验室里的开口容器与套在一起的玻璃壁', '单壁容器出现蒸发示意，切面显示两层瓶壁和瓶颈连接', RI, 'Object'),
    ('gas', '夹层示意　·　左 抽气前　右 抽气后',
     '相同的冷热壁，夹层粒子密度不同', '左侧有较多粒子跨越夹层，右侧明显稀疏', HEAT, '14.4 Conduction and Convection'),
    ('radiation', '热辐射　·　可穿过真空',
     '烤箱发热管与反光瓶壁', '发热管向外辐射，右侧瓶壁折回射线示意', RADIATION, '14.7 Radiation, emissivity'),
    ('neck', '瓶颈传导　·　敞口散热',
     '切开后的瓶口、塞子和口沿连接', '热路沿瓶颈转过，塞子上升后出现蒸发示意', RI, 'Object, sealed at the neck'),
    ('portable', '双层不锈钢　·　外盖可作杯',
     '现代瓶、可旋转的外盖和内塞', '外盖翻到桌面，内塞旋转下降至口沿', MODERN, 'FFX-901 Product details and thermal test conditions'),
    ('return', '双向减少热交换',
     '重新观察热茶、冰水和两只瓶的内胆', '冷热水进入敞口内胆示意预热和预冷', HEAT, '14.4 Heat Transfer Methods'),
)


# Measured CosyVoice takes and subtitle anchors from the accepted PCM.
SPEECH = {
    'table-1': (177, None, (
        (0, '一只保温瓶，早上能装热茶，下午也能带冰水。'),
        (198240, '它到底在保什么？'),
    )),
    'table-2': (255, None, (
        (0, '把两只瓶子放在同样的室温里，热茶会往外放热，'),
        (212160, '冰水却在从外面吸热。两边的热，走的是同几条路。'),
    )),
    'laboratory-1': (290, None, (
        (0, '把时间往前拨一百多年。'),
        (95520, '实验室里有人遇到了一个更麻烦的问题。'),
        (240480, '液化的气体刚做出来，放在普通容器里就容易吸热蒸发。'),
    )),
    'laboratory-2': (328, None, (
        (0, '一八九二年，杜瓦做了这样一只玻璃瓶。'),
        (198720, '把一个瓶套进另一个，瓶颈封在一起，'),
        (395520, '再抽走夹层里大部分空气。'),
    )),
    'gas-1': (219, None, (
        (0, '这和穿两件衣服，有一点像。空气被困在很窄的夹层里，'),
        (219840, '比让它绕着热表面自由流动要好。'),
    )),
    'gas-2': (286, 'clean-2', (
        (0, '但只要里面还有气体，'),
        (95040, '分子就能把能量从热的一边传给冷的一边。把气抽得足够稀，'),
        (368640, '这条路就会难走得多。'),
    )),
    'radiation-1': (308, None, (
        (0, '可中间都快空了，为什么还要把瓶壁做得像镜子？想想烤箱。'),
        (267840, '隔着一段距离，你也能感觉到发热管在烤你的手。'),
    )),
    'radiation-2': (248, None, (
        (0, '那是热辐射。它能穿过真空。'),
        (112320, '杜瓦后来给瓶壁加上银色反射层，明亮的表面少吸收、'),
        (326880, '也少发出一些热辐射。'),
    )),
    'neck-1': (218, None, (
        (0, '再看瓶口。内胆要能悬在外壳里，两层壁得在这里连起来。'),
        (231840, '热还可以顺着这段固体走。'),
    )),
    'neck-2': (313, None, (
        (0, '盖子同样重要。把塞子拿开，'),
        (135840, '热水就多了一个能和空气接触的面。'),
        (293760, '翻腾的空气和跑出去的水蒸气，都会带走能量。'),
    )),
    'portable-1': (245, None, (
        (0, '到了今天，很多保温瓶把玻璃换成了双层不锈钢。材料变了，'),
        (281760, '瓶壁之间的低压夹层还在。'),
    )),
    'portable-2': (317, None, (
        (0, '外盖取下来能当杯子，内塞拧紧还能把瓶口封住。'),
        (219360, '实验室想留住低温，出门的人想喝口热茶，'),
        (408960, '靠的都是让热交换慢一点。'),
    )),
    'return-1': (251, None, (
        (0, '所以冬天带热茶，夏天带冰水，同一个瓶子就够了。'),
        (220320, '往外走的热难出去，往里走的热也难进来。'),
    )),
    'return-2': (269, None, (
        (0, '还有个小办法。装热饮前先用热水温一下内胆，'),
        (173280, '装冷饮前先把内胆放凉。这样饮料一进去，'),
        (341760, '和瓶壁交换的热量就更少。'),
    )),
}


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def build():
    research = bind('research.md')
    narration = (HERE / 'narration.txt').read_text().strip().split('\n\n')
    plan = dict(shots=[], actions=[], narration=[])
    cuts, pacing, discoveries, beats = [], {}, [], []
    review = dict(evidence=research, verifier_sha256=filehash(HERE / 'mechanics_review.py'),
                  shots={}, claims={
        'insulated-shell': dict(source=RI, quote='双层瓶体在瓶颈相接，夹层把两层壁分开。',
                                expectation='壁间保持空隙，瓶颈连接件和两壁相接。'),
        'stopper': dict(source=MODERN, quote='封闭镜头测瓶口承接面和塞子的位置',
                        expectation='内塞与口沿处于接触或上升打开状态，兼用外杯在桌面上方运动。'),
    })
    cursor = 0
    for i, (spec, block) in enumerate(zip(SHOTS, narration, strict=True)):
        sid, label, target, change, source, locator = spec
        phrases = block.splitlines()
        start = cursor + 6
        voice_entries = []
        for n, phrase in enumerate(phrases, 1):
            segment_id = f'{sid}-{n}'
            frames, take, subtitles = SPEECH[segment_id]
            if ''.join(line for _, line in subtitles) != phrase:
                raise ValueError(f'Update subtitles and timing for {segment_id}')
            deadline = start + frames + 7
            plan['narration'].append(dict(
                id=segment_id, text=phrase, knowledge_ids=[sid],
                start_frame=start, deadline_frame=deadline,
                subtitles=[dict(text=line, offset_samples=offset) for offset, line in subtitles]))
            entry = dict(segment_id=segment_id)
            if segment_id == 'table-1':
                entry['emotion'] = 'curious'
            if take:
                entry['take'] = take
            voice_entries.append(entry)
            start = deadline + 1
        beats.append(dict(story_purpose=target, segments=voice_entries))
        end = start + (19 if sid == 'return' else 8)
        count = end - cursor
        duration = count / 30
        evidence = dict(research, source=source, position=locator)
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        plan['shots'].append(slot)
        cut = dict(id=sid, scene='scene.py', scene_shot=i, frames=count,
                   scene_inputs=['../quarter-turn-faucet/scene.py', '../../blender/cinematic.py'],
                   labels=[[.17, duration - .25, label]])
        cuts.append(cut)
        relations = {}
        if i in (1, 3, 4, 5):
            relations['insulated-shell'] = dict(channels=['wall_gap'])
        if i in (4, 5):
            sealed = {'stopper_gap': [-.0001, .001]}
            open_ = {'stopper_gap': [.88, .90]}
            order = [sealed, open_] if i == 4 else [open_, sealed]
            relations['stopper'] = dict(channels=['stopper_gap', 'cup_height'],
                source_events=[dict(ranges=limits, hold_frames=2) for limits in order])
            slot['action_views'] = {sid: 0}
            plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end,
                                        source_start_frame=0, source=bind('scene.py'),
                                        start_state=target, end_state=change,
                                        curve='塞子升降，外盖旋转', constraints='开口和接触顺序'))
        if relations:
            cut['mechanics'] = {'evidence': research['path']}
            coverage = dict(kind='core', relations=relations)
        else:
            coverage = dict(kind='auxiliary', basis='定性传热画面，无机械接口断言。')
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), i, block)
        review['shots'][signature] = coverage
        discoveries.append(dict(id=sid, discovery=change, relevance=target,
                                limitations='定性重建或图解，具体材料与数值适用条件见资料。', evidence=[evidence]))
        fact_start = cursor + round({'neck': 10.8, 'return': 9.1}.get(sid, .3) * 30)
        pacing[sid] = dict(watch_task=target, camera_reason='同画面保留当前科学或机械参照。',
                           mechanical_event=change, exit_condition='观察目标在画面中出现。',
                           increments=[dict(id=f'{sid}-finding', knowledge_id=sid, discovery=change,
                                            evidence=f'{source} {locator}', frames=[fact_start, end-10],
                                            visual=dict(target=target, action=change, payoff=target))],
                           observation=[], events=[])
        cursor = end
    plan['frame_count'] = cursor

    operations = '../../docs/plans/operations-growth-review-20261203.md'
    creative = dict(question=TITLE, phenomenon='同样的瓶子可以减慢冰融化，也能减慢热茶降温。',
                    decision='用相反热流提出问题，跨到低温实验与烤箱，再回瓶口和日常操作。',
                    research=research, treatment=bind('treatment.md'), discoveries=discoveries,
                    topic_selection=dict(decision=dict(
                        topic='vacuum-flask', mode='exploration', decided_at='2026-12-04T09:16:00+08:00',
                        stock_hypothesis='继续为日用产品受众解释一件常见物品的设计。',
                        growth_hypothesis='热与冷的同屏对照吸引有生活经验的非粉丝。',
                        verification='抖音同龄归因关注、千播归因关注及辐射段留存。',
                        uncertainty='缺保温瓶同龄及粉丝分层样本。',
                        compared=[
                            dict(topic='vacuum-flask', content='跨冷热、实验室历史与三种传热。',
                                 feasibility='馆藏和厂家资料可核，三维可演示所需关系。', disposition='本轮制作。'),
                            dict(topic='kettle', content='定点观察蒸汽如何触发断电。',
                                 feasibility='已有研究，触发部位取证需细查。', disposition='沿原台账保留。'),
                        ])),
                    selection_domain=dict(primary='家居用品', basis='双壁几何和传热',
                                          intended_audience='用过保温瓶并好奇冷热原理的人'),
                    operations=dict(observations=[dict(source=bind(operations),
                        location='抖音同龄作品与关注分析', finding='日用机构与精密题材均有关注转化案例。',
                        implication='用熟悉物品连接陌生科学，而后给能应用的方法。')],
                        uncertainty='本题分层需求与留存未知。',
                        hypothesis='相反热流和逐段换观察对象可延续开头的好奇。',
                        verification='看抖音同龄归因关注、千播归因关注及辐射段留存。',
                        shot_ids=['table', 'radiation', 'return']))
    writejson(HERE / 'voice_direction.json',
              plan_direction(plan, beats, load_profile(), ENGINE, source_root=HERE))
    writejson(HERE / 'timeline.json', dict(plan=plan, pacing=pacing, creative=creative))
    writejson(HERE / 'edit.json', dict(title=TITLE, output='保温瓶为什么能同时保热和保冷.mp4',
              composition='ffmpeg', bgm='assets/audio/bgm/君哥拆机器-V7.wav',
              timeline='timeline.json', voice_direction='voice_direction.json', preview_step=5, shots=cuts))
    writejson(HERE / 'mechanics-plan.json', review)


if __name__ == '__main__':
    build()
