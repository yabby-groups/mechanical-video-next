"""Build the vernier episode from a written script and measured narration."""
from math import ceil
from pathlib import Path
import json
import re
import sys

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = '游标卡尺，怎么从两排线读出小数？'
CATALOG = 'https://www.mitutoyo.com/webfoo/wp-content/uploads/D_section.pdf'
GUIDE = 'https://www.mitutoyo.com/Images/E12024_Check_Points_for_Measuring_Instruments.pdf'
SHOTS = (
    ('pin', '游标卡尺', '外量爪夹住金属销，下面的零线停在两格之间。', CATALOG, 'D-10–11', .45),
    ('integer', '先读主尺　·　12 mm', '主尺十二毫米在游标零线左侧。', CATALOG, 'D-34', .62),
    ('pitch', '刻线间距示意', '游标每格比主尺两毫米短零点零五毫米。', CATALOG, 'D-35', .53),
    ('align', '第 7 格对齐', '游标右移零点三五毫米，第七格对齐。', CATALOG, 'D-35', .72),
    ('result', '12 + 7 × 0.05 = 12.35 mm', '同一根销的整毫米和小数组成读数。', CATALOG, 'D-34–35', .72),
    ('zero', '合拢检查零点　·　薄屑放大示意', '清洁量面后轻合，零线重新对齐。', GUIDE, 'Vernier Calipers, p. 11, Fig. 1–3', .80),
    ('bore', '内量爪　·　24.60 mm', '两爪外侧张开到孔壁，沿用同样的读数。', CATALOG, 'D-11', .72),
)
CHANNELS = ('travel', 'jaw_clearance', 'alignment', 'pitch', 'touch_gap')
SOURCE_PASSAGES = {
    'pin': '外量爪相对的内侧平面',
    'integer': '若游标零线在主尺的 12.35 mm',
    'pitch': '长游标 20 格占 39 mm',
    'align': '间距每格短 0.05 mm',
    'result': '12.35 + 7 × 1.95 = 26 mm',
    'zero': '检查接触面清洁并轻合',
    'bore': '相背的量面触到环孔的直径两端',
}
EVENTS = {
    'pin': [{'travel': [16, 25]}, {'travel': [12.349, 12.351], 'touch_gap': [-.001,.001]}],
    'integer': [{'travel': [12.349, 12.351], 'alignment': [-.001,.001]}],
    'pitch': [{'travel': [-.001,.001], 'pitch': [1.949,1.951]}],
    'align': [{'travel': [-.001,.001]}, {'travel': [.349,.351], 'alignment': [-.001,.001]}],
    'result': [{'travel': [12.349,12.351], 'alignment': [-.001,.001]}],
    'zero': [{'travel': [.349,.351]}, {'travel': [-.001,.001]}],
    'bore': [{'travel': [5,20]}, {'travel': [24.599,24.601], 'touch_gap': [-.001,.001]}],
}


def bind(path):
    return dict(path=path, sha256=filehash(HERE / path))


def captions(text, samples):
    fragments = re.findall(r'[^，。？！]+[，。？！]?', text)
    lines = []
    for part in fragments:
        if lines and len(lines[-1] + part) <= 20:
            lines[-1] += part
        elif len(part) > 23:
            lines.extend([part[:len(part)//2], part[len(part)//2:]])
        else:
            lines.append(part)
    result, position = [], 0
    for line in lines:
        result.append(dict(text=line, offset_samples=round(position * samples / len(text))))
        position += len(line)
    return result


def build(measured=None):
    research = bind('research.md')
    blocks = (HERE / 'narration.txt').read_text().strip().split('\n\n')
    plan = dict(shots=[], actions=[], narration=[])
    cuts, pacing, discoveries, beats, clock = [], {}, [], [], {}
    cursor = 0
    signatures = []
    for index, (spec, block) in enumerate(zip(SHOTS, blocks, strict=True)):
        sid, label, discovery, source, locator, reveal = spec
        start = cursor + 6
        entries, starts = [], []
        for n, phrase in enumerate(block.splitlines(), 1):
            segment = f'{sid}-{n}'
            samples = measured[segment] if measured is not None else round((.9 + .31 * len(phrase)) * 48000)
            deadline = start + ceil(samples / 1600) + (9 if measured is not None else 50)
            plan['narration'].append(dict(id=segment, text=phrase, knowledge_ids=[sid], start_frame=start,
                deadline_frame=deadline, subtitles=captions(phrase, samples if measured is not None else 48000)))
            entries.append(dict(segment_id=segment, emotion='curious' if index == 0 and n == 1 else 'explanatory'))
            starts.append((start - cursor) / 30)
            start = deadline + 3
        beats.append(dict(story_purpose=discovery, segments=entries))
        end = start + (29 if sid == 'bore' else 6)
        count = end - cursor
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        plan['shots'].append(slot)
        clock[str(index)] = dict(id=sid, duration=count / 30, speech=starts)
        cut = dict(id=sid, scene='scene.py', scene_shot=index, frames=count, mechanics=dict(evidence='research.md'),
            scene_inputs=['../../blender/cinematic.py','visual-clock.json'],
            labels=[[max(.16, count / 30 * (reveal-.12)), count / 30 - .10, label]])
        if sid == 'pin':
            cut['labels'] = [[.12, 2.65, '游标卡尺']]
        if sid in {'pitch','zero'}:
            cut['labels'][0][0] = .18
        if sid == 'bore':
            cut['labels'] = []
        cuts.append(cut)
        if measured is not None:
            slot['action_views'] = {sid: 0}
            plan['actions'].append(dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0,
                source=bind('scene.py'), start_state='起始量爪或刻线位置', end_state=discovery,
                curve='沿主尺平移并保持读数', constraints='量爪间距与滑尺位移同步，刻线按真实节距排布。'))
            signatures.append((index, block, sid))
        discoveries.append(dict(id=sid, discovery=discovery, relevance=discovery,
            limitations='定性外形重建和理想尺寸示意。', evidence=[dict(research, source=source, position=locator)]))
        pacing[sid] = dict(watch_task=discovery, camera_reason='保持刻线或量爪的空间参照。',
            mechanical_event=discovery, exit_condition='结果保持在画面上。',
            increments=[dict(id=f'{sid}-finding', knowledge_id=sid, discovery=discovery, evidence=f'{source} {locator}',
                 frames=[cursor+round(count*reveal), end-7], visual=dict(target=label, action=discovery, payoff=discovery))],
            observation=[], events=[])
        cursor=end
    plan['frame_count']=cursor
    direction=plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE)
    if measured is None:
        out = HERE.parents[1] / 'work/vernier-caliper/voice'
        writejson(out / 'plan.json', plan)
        writejson(out / 'direction.json', direction)
        return
    writejson(HERE/'visual-clock.json', clock)
    checks = {
        shot_signature(HERE, dict(cuts[index], source_start_frame=0), index, block): dict(
            kind='core', relations={sid: dict(channels=list(CHANNELS),
                source_events=[dict(ranges=bounds, hold_frames=2) for bounds in EVENTS[sid]])})
        for index, block, sid in signatures
    }
    operations='../../docs/plans/operations-growth-review-20261204.md'
    creative=dict(question=TITLE, phenomenon='零线夹在两格之间，另一对刻线正好接齐。',
        decision='从量爪夹销切进同一把尺，沿零线和第七刻线演示读数，再换内量爪追实际用途。',
        research=research,treatment=bind('treatment.md'),discoveries=discoveries,
        topic_selection=dict(decision=dict(topic='vernier-caliper',mode='exploration',
            decided_at='2026-12-05T23:57:00+08:00',
            stock_hypothesis='爱看五金工具的观众可以把夹头之后的问题推进到如何读出工件直径。',
            growth_hypothesis='把一次外径读数演示放进开场和中段，实用发现有望推动关注。',
            verification='抖音 24/72/168 小时比较归因关注、千播关注和前段留存。',
            uncertainty='独立需求和粉丝分层数据未知。',
            compared=[
                dict(topic='vernier-caliper',content='真实量爪操作、双刻度几何、归零和测孔。',feasibility='原厂同型号规格、读法示意和测量动作。',disposition='本轮制作'),
                dict(topic='synchronizer',content='相差转速的轴由同步环先匹配。',feasibility='同型号拨套和同步环接触待补。',disposition='后续候选'),
                dict(topic='scroll-compressor',content='移动气室从边缘走向中央。',feasibility='同型号排气相位和防自转件待补。',disposition='后续候选'),
            ])),
        selection_domain=dict(primary='五金工具',basis='量爪滑移与游标差分读数',intended_audience='使用尺或好奇尺寸测量的观众'),
        operations=dict(observations=[dict(source=bind(operations),location='逐篇数据与同龄关注复盘',
            finding='皂液泵约 47 小时归因关注 8 个，放映机约 49 小时 1 个。',
            implication='从可辨用途开始，展示观众可以自己复算的答案。')],
            uncertainty='题材转化和作品年龄结果待测。',
            hypothesis='一次真实用途和一个可迁移的读数办法能带来关注。',
            verification='记录抖音作品同龄归因关注、千播关注和前段留存。',shot_ids=['pin','result','bore']))
    writejson(HERE/'voice_direction.json',direction)
    writejson(HERE/'timeline.json',dict(plan=plan,pacing=pacing,creative=creative))
    writejson(HERE/'edit.json',dict(title=TITLE, output='游标卡尺怎么从两排线读出小数.mp4',
        composition='ffmpeg',bgm='assets/audio/bgm/君哥拆机器-V7.wav',
        timeline='timeline.json',voice_direction='voice_direction.json',preview_step=5,shots=cuts))
    writejson(HERE/'mechanics-plan.json',dict(evidence=research,verifier_sha256=filehash(HERE/'mechanics_review.py'),
        claims={sid:dict(source=source,quote=SOURCE_PASSAGES[sid],position=locator,expectation=discovery)
                for sid, label, discovery, source, locator, reveal in SHOTS},shots=checks))


if __name__ == '__main__':
    build(None if '--audition' in sys.argv else json.loads((HERE/'speech-samples.json').read_text()))
