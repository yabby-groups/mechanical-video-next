"""Assemble the episode against the measured CosyVoice 3.0 audition."""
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
TITLE = "同样是白糖，怎么一串像玻璃，一串像雪？"
PAPER = "https://pmc.ncbi.nlm.nih.gov/articles/PMC11214042/"
CANDY = "https://annex.exploratorium.edu/cooking/candy/sugar.html"
SCATTERING = "https://nsidc.org/learn/parts-cryosphere/snow/science-snow"
SHOTS = (
    ("pair", "tap", "透明糖衣和白色糖衣", "探针敲破红串表面的薄片，白串上的糖粒仍可见。"),
    ("dip", "dip", "薄层从锅中升起", "山楂没入糖浆时滚动，提起后带走一层糖浆。"),
    ("glass", None, "冷却中的无序糖分子", "运动减弱，分子仍然没有规则排列。"),
    ("frost", "frost", "翻拌时糖衣变白", "小晶粒从糖衣中长出来。"),
    ("lattice", None, "晶粒和改变方向的光", "晶粒和空隙使光散向不同方向。"),
    ("humidity", "uptake", "同温下两种空气湿度", "右侧糖壳吸收空气中的水。"),
    ("response", "response", "相同探针的两次接触", "碎片掉落，潮湿糖壳拉丝。"),
    ("return", None, "两串山楂的近景", "两种糖衣回到同一画面。"),
)
LIMITS = "探针和分子运动为教学模型。相对湿度、颗粒尺度和吸湿时间仅作示意。"


def binding(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(line, samples):
    clauses = re.findall(r"[^，。？！、]+[，。？！、]?", line)
    pieces = []
    for clause in clauses:
        if pieces and len(pieces[-1] + clause) <= 18:
            pieces[-1] += clause
        else:
            pieces.append(clause)
    cursor = 0
    cues = []
    for piece in pieces:
        cues.append(dict(text=piece, offset_samples=round(samples * cursor / len(line))))
        cursor += len(piece)
    return cues


def coverage(relation):
    if not relation:
        return dict(kind="auxiliary", basis="分子和光路的教学示意或食物近景。")
    channels, events = {
        "tap": (["release", "gap"], [dict(release=[0,0]), dict(release=[1,1],gap=[.58,.76])]),
        "dip": (["gap","coating"], [dict(gap=[-.4,-.16],coating=[0,0]),
                                     dict(gap=[.68,1.10],coating=[1,1])]),
        "frost": (["crystals"], [dict(crystals=[0,.01]),dict(crystals=[.98,1])]),
        "uptake": (["airborne"], [dict(airborne=[0,0]),dict(airborne=[3,22]),dict(airborne=[0,0])]),
        "response": (["gap","strand"], [dict(gap=[0,.02],strand=[0,0]),dict(strand=[.46,.63])]),
    }[relation]
    return dict(kind="core", relations={relation:dict(channels=channels,
        events=[dict(ranges=row, hold_frames=2) for row in events])})


def assemble(audition, receipt):
    samples = {row["id"]: row["end_sample"] - row["start_sample"] for row in audition["speech"]}
    voices = {row["segment_id"]: row for row in audition["voice_direction"]["segments"]}
    lines = (HERE/"narration.txt").read_text().splitlines()
    if lines != [row["text"] for row in audition["plan"]["narration"]]:
        raise ValueError("The audition must match the complete narration")

    cursor = 0
    plan = dict(shots=[], actions=[], narration=[])
    cuts, beats, discoveries, sounds = [], [], [], []
    pacing, bindings = {}, {}
    for i, line in enumerate(lines):
        part = f"part-{i+1}"
        start = cursor + (10 if i == 0 else 2)
        deadline = start + ceil(samples[part] / 1600) + 4
        end = deadline + (29 if i == 6 else 5)
        indices = [i] if i < 3 else [i+1]
        boundaries = [cursor,end]
        if i == 3:
            indices = [3,4]
            text_before_cut = line[:line.index("光经过")]
            boundaries.insert(1, start + round(samples[part] * len(text_before_cut) /len(line)/1600) - 4)
        plan["narration"].append(dict(id=part,text=line,start_frame=start,deadline_frame=deadline,
                                      knowledge_ids=[SHOTS[j][0] for j in indices],
                                      subtitles=captions(line,samples[part])))
        beats.append(dict(story_purpose=SHOTS[indices[0]][3],segments=[
            dict(segment_id=part,emotion=voices[part]["emotion"])]))
        for index, first, last in zip(indices,boundaries[:-1],boundaries[1:],strict=True):
            shot,relation,target,finding = SHOTS[index]
            count = last-first
            span = dict(id=shot,start_frame=first,end_frame=last,source_start_frame=0)
            cut = dict(id=shot,scene="scene.py",scene_shot=index,frames=count,
                       scene_inputs=["../../blender/cinematic.py"])
            if relation:
                span["action_views"] = {shot:0}
                plan["actions"].append(dict(id=shot,start_frame=first,end_frame=last,source_start_frame=0,source=binding("scene.py"),
                    start_state=target,end_state=finding,curve="镜头时间上连续观察变化。",constraints=LIMITS))
                cut["mechanics"] = dict(evidence="research.md")
            if shot == "glass":
                cut["labels"] = [[2.5,count/30,"糖玻璃  ·  无定形"]]
            if shot == "lattice":
                cut["labels"] = [[.2,count/30,"晶粒与空隙  ·  光向不同方向散射"]]
            if shot == "humidity":
                cut["labels"] = [[1.9,count/30,"相同温度  ·  左侧较干，右侧较潮"]]
            if shot == "response":
                cut["labels"] = [[count*.83/30,count/30,"碎片                         糖丝"]]
            if shot == "pair":
                impact = first + ceil((count-1)*.12)
                sounds.append(dict(kind="release",action_id=shot,start_frame=impact,end_frame=impact+7,
                    event="探针触到薄糖壳并碎裂",witness=dict(channel="review.tap.release",
                        previous_range=[0,0],range=[1,1])))
            plan["shots"].append(span)
            cuts.append(cut)
            source = {"frost": CANDY, "lattice": SCATTERING}.get(shot, PAPER)
            discoveries.append(dict(id=shot,discovery=finding,relevance=target,limitations=LIMITS,
                evidence=[dict(binding("research.md"),source=source,position="糖衣研究与模型说明")]))
            pacing[shot] = dict(watch_task=target,camera_reason="保留食物、工具与可见结果之间的空间关系。",
                mechanical_event=finding,exit_condition="留时间观察状态变化。",observation=[],events=[],
                increments=[dict(id=f"{shot}-discovery",knowledge_id=shot,discovery=finding,
                    evidence="research.md",frames=[first+6,last-3],
                    visual=dict(target=target,action=finding,payoff=finding))])
            signature = shot_signature(HERE,dict(cut,source_start_frame=0),index,line)
            bindings[signature] = coverage(relation)
        cursor = end
    plan["frame_count"] = cursor
    direction = plan_direction(plan,beats,load_profile(),"cosyvoice3",source_root=HERE)
    for row in direction["segments"]:
        previous = voices[row["segment_id"]]
        for field in ("emotion","delivery","speed","selected_tts","tts_parameters","engine_controls"):
            if field in previous:
                row[field] = previous[field]
    writejson(HERE/"voice_direction.json",direction)
    decision = receipt["decision"]
    creative = dict(question=TITLE,phenomenon="同样用白糖的两串山楂，糖衣质地和颜色不同。",
        decision="在脆响和白粒之外，用同温湿度对照解释生活里常见的糖衣发黏。",
        research=binding("research.md"),treatment=binding("treatment.md"),discoveries=discoveries,
        topic_selection=receipt,selection_domain=dict(primary="家居生活",basis="常见零食连接材料科学",
            intended_audience="吃过冰糖葫芦或对做糖衣感兴趣的观众"),
        operations=dict(observations=[dict(source=receipt["account_evidence"],
            location="decision.operating_goal",finding=decision["operating_goal"]["core_audience_evidence"],
            implication="用同样的探针给出冷却结构和存放湿度都能改变糖衣的可转述发现。")],
            uncertainty=decision["uncertainty"],hypothesis=decision["growth_hypothesis"],
            verification=decision["verification"],shot_ids=["pair","response","return"]))
    writejson(HERE/"timeline.json",dict(plan=plan,creative=creative,pacing=pacing,sounds=sounds))
    writejson(HERE/"edit.json",dict(title=TITLE,output="同样是白糖，一串像玻璃一串像雪.mp4",
        visual_pipeline=1,composition="ffmpeg",bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json",voice_direction="voice_direction.json",preview_step=4,shots=cuts))
    claims = {relation:dict(source=CANDY if relation=="frost" else PAPER,quote=finding,expectation=finding)
              for _,relation,_,finding in SHOTS if relation}
    writejson(HERE/"mechanics-plan.json",dict(evidence=binding("research.md"),
        verifier_sha256=filehash(HERE/"mechanics_review.py"),claims=claims,shots=bindings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audition",type=Path)
    parser.add_argument("selection",type=Path)
    args = parser.parse_args()
    receipt = json.loads(args.selection.read_text())["episode_topic_selection"]
    receipt["account_evidence"] = binding("account-evidence.json")
    assemble(json.loads(args.audition.read_text()),receipt)
