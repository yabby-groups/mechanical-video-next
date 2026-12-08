"""Build the formal episode inputs using actual CosyVoice sentence durations."""
import argparse
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VOICE = ROOT / 'work/breaker/voice/audition/timeline.json'
def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(line, samples):
    pieces = re.findall(r'[^，。？！、]{1,15}[，。？！、]?', line)
    offset = 0
    result = []
    for piece in pieces:
        result.append(dict(text=piece, offset_samples=round(samples * offset / len(line))))
        offset += len(piece)
    return result


def prepare_audition():
    plan = dict(shots=[], actions=[], narration=[])
    beats = []
    cursor = 0
    for index, line in enumerate((HERE/'narration.txt').read_text().splitlines(), 1):
        segment = f'part-{index}'
        end = cursor + len(line)*13 + 60
        plan['shots'].append(dict(id=segment, start_frame=cursor, end_frame=end, source_start_frame=0))
        plan['narration'].append(dict(id=segment, text=line, start_frame=cursor, deadline_frame=end,
                                     knowledge_ids=[segment], subtitles=captions(line, 3300*len(line))))
        delivery = dict(segment_id=segment, emotion='curious' if index == 1 else 'explanatory')
        beats.append(dict(story_purpose=line, segments=[delivery]))
        cursor = end
    plan['frame_count'] = cursor
    work = VOICE.parents[1]
    work.mkdir(parents=True, exist_ok=True)
    writejson(work/'plan.json', plan)
    writejson(work/'direction.json', plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE))


TITLE = "空气开关跳闸，为什么有时快，有时慢？"
ABB = "https://docs.rs-online.com/00aa/A700000010600812.pdf"
THERMAL = "https://search.abb.com/library/Download.aspx?DocumentID=9AKK108468A3912"
ARCS = "https://www.researchgate.net/publication/258261081_Low-voltage_circuit_breaker_arcs-simulation_and_measurements"
SHOTS = (
    ("opening", "配电箱中间的断路器", "手柄跳下，指示窗从红变绿。", ABB, "第 1 页产品图",
     "空气开关", (.5,1.7,2.08)),
    ("latch", "手柄、弹簧和银色触点", "触点闭合，弹簧与锁扣保持在机构中。", ABB, "第 1 页及研究中的通用机构",
     "教学剖面 · 动静触点", (3.2,5.8,6.35)),
    ("bimetal", "双色薄片的固定和自由端", "两层保持贴合，自由端逐步向金色拨杆侧移动。", THERMAL, "印刷页 4，热双金属片",
     "双金属片 · 两层一起弯", (3.8,7.4,8.7)),
    ("thermal", "双金属片、金色脱扣杆和触点", "自由端靠近并拨动脱扣杆，触点快速分开。", THERMAL, "印刷页 4 和 6，过载延时",
     "过载 · 热脱扣", (.4,5.9,7.1)),
    ("magnet", "铜线圈、银色铁芯和同一对触点", "铁芯推另一侧，动触点沿相同方向分开。", THERMAL, "印刷页 4 和 6，电磁脱扣",
     "足够大的短路电流 · 电磁脱扣", (3.8,4.92,5.8)),
    ("arc", "接触间隙和灭弧栅片", "间隙中的亮弧被引向栅片，板间短弧熄灭。", ARCS, "低压断路器起弧、移弧与分裂",
     "电弧过程放慢示意", (.20,.37,8.05)),
    ("result", "已断开的完整断路器", "回到面板，看到拨杆和断开指示；过流与漏电保护作用各有范围。", ABB, "第 1–2 页功能和额定数据",
     "微型断路器 · 过载与短路保护", (.0,.23,4.3)),
)


def assemble(selection):
    audition = json.loads(VOICE.read_text())
    original = {row["id"]: row for row in audition["plan"]["narration"]}
    samples = {row["id"]: row["end_sample"]-row["start_sample"] for row in audition["speech"]}
    voices = {row["segment_id"]: row for row in audition["voice_direction"]["segments"]}
    research = bind("research.md")
    plan = dict(shots=[], narration=[], actions=[])
    cuts, motion, pacing, discoveries, beats, bindings = [], {}, {}, [], [], []
    sounds=[]
    cursor=0
    speech_lead=67
    events={
        "opening": [dict(gap=[0,.001]),dict(gap=[.77,.91])],
        "latch": [dict(gap=[.77,.91]),dict(gap=[0,.001])],
        "bimetal": [dict(bend=[-.001,.001],gap=[0,.001]),dict(bend=[.20,.24],gap=[0,.001])],
        "thermal": [dict(gap=[0,.001],plunger=[-.001,.001]),dict(bend=[.37,.39],latch=[.35,.39],gap=[.77,.91])],
        "magnet": [dict(plunger=[-.001,.001],gap=[0,.001]),dict(plunger=[.20,.27],bend=[-.001,.001],gap=[.77,.91])],
        "arc": [dict(arc=[0,0],gap=[0,.001]),dict(arc=[1,1]),dict(arc=[2,2]),dict(arc=[0,0],gap=[.77,.91])],
        "result": [dict(gap=[.77,.91],arc=[0,0])],
    }
    for index,(sid,target,finding,ref,location,label,timing) in enumerate(SHOTS):
        segment=f"part-{index+1}"
        line=original[segment]["text"]
        start=cursor+(4 if sid=="opening" else speech_lead+3 if sid=="latch" else 3)
        speech_end=start+ceil(samples[segment]/1600)+4
        end=speech_end+(23 if sid=="result" else 6)
        shot_end=end-speech_lead if sid=="opening" else end
        count=shot_end-cursor
        plan["narration"].append(dict(id=segment,text=line,start_frame=start,deadline_frame=speech_end,
             knowledge_ids=[sid],subtitles=captions(line,samples[segment])))
        plan["shots"].append(dict(id=sid,start_frame=cursor,end_frame=shot_end,source_start_frame=0,action_views={sid:0}))
        plan["actions"].append(dict(id=sid,start_frame=cursor,end_frame=shot_end,source_start_frame=0,
             source=bind("scene.py"),start_state=target,end_state=finding,
             curve="同一轴和位置参照下移动，动作过程用易观察的时长演示。",
             constraints="各触点与支点保持装配，机制示意范围见研究。"))
        motion[str(index)]=dict(id=sid,timing=timing)
        cut=dict(id=sid,scene="scene.py",scene_shot=index,frames=count,
            scene_inputs=["visual-clock.json","../../blender/cinematic.py"],mechanics=dict(evidence="research.md"))
        cut["labels"]=[[.16,min(count/30-.18,4.0 if sid=="opening" else count/30-.18),label]]
        if sid in {"bimetal","thermal","magnet","arc"}:
            cut["labels"][0][2] = "教学示意 · " + label
        if sid=="bimetal":
            cut["labels"]=[[.16,4.7,"教学示意 · 双金属片"],[4.7,count/30-.18,"虚线 · 受热前的位置"]]
        if sid=="result":
            cut["labels"]=[[.16,6.6,label],[8.6,count/30-.18,"漏电保护 · 看器件是否具备该功能"]]
        cuts.append(cut)
        if sid in {"opening","thermal","magnet"}:
            click = cursor+ceil(30*(timing[1]+.085))
            sounds.append(dict(action_id=sid,kind="latch",event="触点跳开",
                start_frame=click,end_frame=click+3,witness=dict(channel="review.mechanism.trip",
                previous_range=[0,0],range=[1,1])))
        fields=("emotion","take")
        beats.append(dict(story_purpose=line,segments=[dict(segment_id=segment,**{k:voices[segment][k] for k in fields if k in voices[segment]})]))
        discoveries.append(dict(id=sid,discovery=finding,relevance=target,
            limitations="外观取产品资料，内部位置、行程和时间为定性教学。",
            evidence=[dict(research,source=ref,position=location)]))
        reveal=cursor+round((timing[0] if sid in {"bimetal","thermal"} else timing[1])*30)
        if sid=="result":
            reveal=cursor+8
        pacing[sid]=dict(watch_task=target,camera_reason=target,mechanical_event=finding,
            exit_condition="保持结果可辨后切换。",observation=[],events=[],
            increments=[dict(id=sid+"-discovery",knowledge_id=sid,discovery=finding,evidence=ref+" "+location,
                 frames=[reveal,shot_end-4],visual=dict(target=target,action=finding,payoff=finding))])
        covered_text = original["part-1"]["text"] + "\n" + line if sid == "latch" else line
        bindings.append((index,cut,covered_text,dict(kind="core",relations={"mechanism":dict(
           channels=["arm","gap","bend","plunger","latch","arc","spring"],
           source_events=[dict(ranges=r,hold_frames=2) for r in events[sid]])})))
        cursor=shot_end
    plan["frame_count"]=cursor
    writejson(HERE/"visual-clock.json",motion)
    direction=plan_direction(plan,beats,load_profile(),"cosyvoice3",source_root=HERE)
    for row in direction["segments"]:
        previous=voices[row["segment_id"]]
        for field in ("emotion","delivery","speed","selected_tts","tts_parameters","engine_controls"):
            if field in previous:
                row[field]=previous[field]
    writejson(HERE/"voice_direction.json",direction)
    decision=selection["decision"]
    creative=dict(question=TITLE,phenomenon="同一只空气开关可以很快跳闸，也可以过一会儿才跳。",
        decision="沿慢速热弯与快速磁动作，观察共用触点和跳闸之后的电弧。",
        research=research,treatment=bind("treatment.md"),discoveries=discoveries,topic_selection=selection,
        selection_domain=dict(primary="工程建筑",basis="家庭配电与电气保护",
            intended_audience="见过配电箱或遇过跳闸的普通观众"),
        operations=dict(observations=[dict(source=selection["account_evidence"],location="decision.operating_goal",
           finding="历史熟悉操作作品的关注效率有正反例，公开搜索反复出现快和慢的具体问题。",
           implication="先让面板状态变化建立语境，再以共用触点对照两条路径。")],
           uncertainty=decision["uncertainty"],hypothesis=decision["growth_hypothesis"],
           verification=decision["verification"],shot_ids=["opening","thermal","magnet","result"]))
    writejson(HERE/"timeline.json",dict(plan=plan,creative=creative,pacing=pacing,sounds=sounds))
    writejson(HERE/"edit.json",dict(title=TITLE,output="空气开关为什么有时快跳有时慢跳.mp4",
        composition="ffmpeg",bgm="assets/audio/bgm/君哥拆机器-V7.wav",timeline="timeline.json",
        voice_direction="voice_direction.json",preview_step=4,shots=cuts))
    writejson(HERE/"mechanics-plan.json",dict(evidence=research,
        verifier_sha256=filehash(HERE/"mechanics_review.py"),
        claims={"mechanism":dict(source=THERMAL,quote="原厂文字确认同时有延时热脱扣和短路电磁脱扣。",
            expectation="已闭合触点保持接触。热片、铁芯各有固定方向，分闸后的共用触点打开，弧光与栅片关系只作示意。")},
        shots={shot_signature(HERE,dict(cut,source_start_frame=0),index,line):row for index,cut,line,row in bindings}))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audition",action="store_true")
    args=parser.parse_args()
    if args.audition:
        prepare_audition()
    else:
        account=ROOT/"output/operations/topic-discovery/breaker-account-evidence.json"
        selected=ROOT/"output/operations/topic-discovery/breaker-selected.json"
        receipt=json.loads(selected.read_text())
        selection=receipt.get("episode_topic_selection") or dict(
            decision=receipt["last_decision"],account_evidence=dict(path=str(account),sha256=filehash(account)))
        assemble(selection)
