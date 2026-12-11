"""Schedule the braided grip demonstration against measured CosyVoice speech."""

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
TITLE = "一个越拉越紧的指套，怎么帮电工拉电缆？"
SOURCE = "https://www.legrand.us/wiring-devices/wire-mesh-grips/pulling-grips/junior-duty-flexible-eye/p/pj100"
LIMITS = "原创几何示意。固定编织转数，省略实际载荷和接触应力。"
SHOTS = tuple((shot, relation, target, finding, SOURCE) for shot, relation, target, finding in (
    ("trap", "tighten", "网套两端和两根手指", "手指外抽时网套变长变细，接触指面。"),
    ("release", "release", "网套口和退出的指尖", "两端内推时网套变短变宽，手指退出。"),
    ("diamond", "diamond", "一个菱形的四个角", "上下两角离开时两侧靠拢，四条边等长。"),
    ("tube", "tube", "围成圆筒的两组斜线", "同一螺旋长度下，圆筒轴长增加，半径缩小。"),
    ("thread", "thread", "护套端面和牵引环", "电缆端面先进入宽松的网套。"),
    ("pull", "transfer", "交叠区、牵引环和端面", "网套先缩径接触缆皮，再与电缆同向移动。"),
    ("hold", "hold", "收紧的网套与电缆", "收紧状态保留，便于看清网套与护套交叠区。"),
))
WINDOWS = (
    [dict(radius=[.6199, .6201]), dict(radius=[.4599, .4601], finger_gap=[-.0001, .0001])],
    [dict(radius=[.4599, .4601]), dict(radius=[.6199, .6201], finger_exit=[.08, .10])],
    [dict(height=[1.759, 1.761], width=[3.09, 3.11]),
     dict(height=[3.059, 3.061], width=[1.81, 1.83])],
    [dict(radius=[.6199, .6201], length=[2.999, 3.001]),
     dict(radius=[.4599, .4601], length=[3.67, 3.70])],
    [dict(tip_x=[.09, .11], gap=[.159, .161]), dict(tip_x=[.97, .99], gap=[.159, .161])],
    [dict(gap=[.159, .161]), dict(gap=[-.0001, .0001], axial_midpoint=[0, .002]),
     dict(gap=[-.0001, .0001], axial_midpoint=[.6199, .6201], tip_x=[1.599, 1.601])],
    [dict(axial_midpoint=[.6199, .6201], gap=[-.0001, .0001], tip_x=[1.599, 1.601])],
)
TAIL_FRAMES = (11, 14, 16, 10, 11, 15, 26)
LABELS = {"thread": (3.3, "电缆牵引网套")}

def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(text, length):
    clauses = re.findall(r"[^，。？！、]+[，。？！、]?", text)
    captions = []
    cursor = 0
    for index, clause in enumerate(clauses):
        if index and captions and len(captions[-1]["text"] + clause) <= 17:
            captions[-1]["text"] += clause
        else:
            captions.append(dict(text=clause, offset_samples=round(length * cursor / len(text))))
        cursor += len(clause)
    return captions


def assemble(audition, selection):
    lines = (HERE / "narration.txt").read_text().splitlines()
    if lines != [row["text"] for row in audition["plan"]["narration"]]:
        raise ValueError("The audition must match the complete narration")
    samples = {row["id"]: row["end_sample"] - row["start_sample"] for row in audition["speech"]}
    voices = {row["segment_id"]: row for row in audition["voice_direction"]["segments"]}
    plan = dict(shots=[], actions=[], narration=[])
    cuts, discoveries, beats = [], [], []
    pacing, geometry = {}, {}
    cursor = 0
    for index, ((shot, relation, target, finding, source), line) in enumerate(zip(SHOTS, lines, strict=True)):
        part = f"part-{index+1}"
        start = cursor + (9 if index == 0 else 3)
        deadline = start + ceil(samples[part] / 1600) + 5
        end = deadline + TAIL_FRAMES[index]
        count = end - cursor
        plan["shots"].append(dict(id=shot, start_frame=cursor, end_frame=end,
                                  source_start_frame=0, action_views={shot: 0}))
        plan["actions"].append(dict(id=shot, start_frame=cursor, end_frame=end,
                                    source_start_frame=0, source=bind("scene.py"),
                                    start_state=target, end_state=finding,
                                    curve="镜头内连续观察动作。", constraints=LIMITS))
        plan["narration"].append(dict(id=part, text=line, start_frame=start, deadline_frame=deadline,
                                      knowledge_ids=[shot], subtitles=captions(line, samples[part])))
        cut = dict(id=shot, scene="scene.py", scene_shot=index, frames=count,
                   scene_inputs=["../../blender/cinematic.py", "mechanics_review.py"],
                   mechanics=dict(evidence="research.md"))
        if shot in LABELS:
            label_start, label = LABELS[shot]
            cut["labels"] = [[label_start, count / 30, label]]
        cuts.append(cut)
        ranges = WINDOWS[index]
        channels = sorted({channel for event in ranges for channel in event})
        geometry[shot_signature(HERE, dict(cut, source_start_frame=0), index, line)] = dict(
            kind="core", relations={relation: dict(channels=channels, events=[
                dict(ranges=event, hold_frames=2) for event in ranges])})
        discoveries.append(dict(id=shot, discovery=finding, relevance=target, limitations=LIMITS,
                                evidence=[dict(bind("research.md"), source=source, position="画面核实记录")]))
        pacing[shot] = dict(watch_task=target, camera_reason="同一构图内保留动作与参照。",
                            mechanical_event=finding, exit_condition="可见变化落定后切镜。",
                            observation=[], events=[], increments=[
                                dict(id=f"{shot}-discovery", knowledge_id=shot, discovery=finding,
                                     evidence="research.md", frames=[cursor + 6, end - 3],
                                     visual=dict(target=target, action=finding, payoff=finding))])
        beats.append(dict(story_purpose=finding,
                          segments=[dict(segment_id=part, emotion=voices[part]["emotion"])]))
        cursor = end
    plan["frame_count"] = cursor
    direction = plan_direction(plan, beats, load_profile(), "cosyvoice3", source_root=HERE)
    for row in direction["segments"]:
        previous = voices[row["segment_id"]]
        for name in ("emotion", "emotion_intensity", "delivery_style", "speaking_rate", "emphasis_words",
                     "take", "selected_tts", "tts_parameters", "engine_controls"):
            if name in previous:
                row[name] = previous[name]
    writejson(HERE / "voice_direction.json", direction)
    decision = selection["decision"]
    creative = dict(
        question=TITLE, phenomenon="指套被拉长就会变窄，电缆牵引网套借助同一形变抱住护套。",
        decision="从抽和推的相反结果出发，用菱形的变化解释网管直径，再看工业网套的接触过程。",
        research=bind("research.md"), treatment=bind("treatment.md"), discoveries=discoveries,
        topic_selection=selection, selection_domain=dict(primary="工程建筑", basis="指套体验连接编织几何和电缆牵引",
            intended_audience="喜欢跟着可见运动看明白日常装置和设计取舍的观众"),
        operations=dict(observations=[dict(source=selection["account_evidence"],
            location="decision.operating_goal", finding=decision["operating_goal"]["core_audience_evidence"],
            implication="用同一组编织线和护套端面追踪几何与接触的变化。")],
            uncertainty=decision["uncertainty"], hypothesis=decision["growth_hypothesis"],
            verification=decision["verification"], shot_ids=["trap", "release", "pull"]))
    writejson(HERE / "timeline.json", dict(plan=plan, creative=creative, pacing=pacing, sounds=[]))
    writejson(HERE / "edit.json", dict(title=TITLE, output="一个越拉越紧的指套，怎么帮电工拉电缆.mp4",
        visual_pipeline=1, composition="ffmpeg", bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json", voice_direction="voice_direction.json", preview_step=4, shots=cuts))
    claims = {relation: dict(
        source=f"productions/braided-cable-grip/research.md#教学模型的可观察关系" if index < 4 else source,
        quote=finding, expectation=finding)
        for index, (_, relation, _, finding, source) in enumerate(SHOTS)}
    writejson(HERE / "mechanics-plan.json", dict(evidence=bind("research.md"),
        verifier_sha256=filehash(HERE / "mechanics_review.py"), claims=claims, shots=geometry))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audition", type=Path)
    parser.add_argument("selection", type=Path)
    args = parser.parse_args()
    selection = json.loads(args.selection.read_text())["episode_topic_selection"]
    selection["account_evidence"] = bind("account-evidence.json")
    assemble(json.loads(args.audition.read_text()), selection)
