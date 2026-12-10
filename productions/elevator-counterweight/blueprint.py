"""Schedule the original elevator animation against measured CosyVoice speech."""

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
TITLE = "电梯上楼时，井道里有什么正在往下走？"
KONE = "https://www.kone.com/en/glossary/"
NIDEC = "https://www.nidec.com/en/products/medium-large-motors/solution/solution/elevator/"
OPENSTAX = "https://openstax.org/books/university-physics-volume-1/pages/8-1-potential-energy-of-a-system"
COUNTERWEIGHT = "https://www.elevator.tr/en/glossary/counterweight/"
LIMITS = "教学井道采用 1∶1 悬挂。省略门机和控制。重力箭头比较相对大小。"
SHOTS = (
    ("lobby", "opposed", "大厅门与井道全景", "大厅剖开后，轿厢和对重沿同一参照等量反向运动。", KONE),
    ("opposite", "opposed", "同框的轿厢和对重", "大厅剖开后，轿厢和对重沿同一参照等量反向运动。", KONE),
    ("groove", "traction", "近景里的蓝色绳标", "蓝标随绳经过曳引轮上半圈，从另一侧离开。", NIDEC),
    ("empty", "empty", "空载轿厢和对重的重力箭头", "相同的上行行程中，增加载荷会改变轿厢与对重的重量关系。", COUNTERWEIGHT),
    ("loaded", "loaded", "载人轿厢和对重的重力箭头", "相同的上行行程中，增加载荷会改变轿厢与对重的重量关系。", COUNTERWEIGHT),
    ("seesaw", "lever", "转轴两侧等长的跷跷板", "等臂跷跷板把两端重量差表现为转动倾向。", OPENSTAX),
    ("arrival", "arrival", "第三层门槛", "轿厢先与第三层齐平，随后门才开启。", KONE),
)
WINDOWS = (
    ("travel", [(0, .01), (.91, .95)]),
    ("travel", [(.92, .95), (4.05, 4.07)]),
    ("lane", [(0, 0), (1, 1), (2, 2)]),
    ("travel", [(0, .01), (4.05, 4.07)]),
    ("travel", [(0, .01), (4.05, 4.07)]),
    ("tilt", [(-1.25, -1.20), (.93, .95)]),
    ("opening", [(0, 0), (.68, .70)]),
)
TAIL_FRAMES = (8, 12, 16, 21, 22, 18, 43)
LABELS = {
    "opposite": (3.9, "轿厢上行  ·  对重下行"),
    "groove": (4.6, "曳引轮"),
    "empty": (2.8, "空厢  ·  对重一侧更沉"),
    "loaded": (2.1, "载人  ·  轿厢一侧更沉"),
}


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
        channel, ranges = WINDOWS[index]
        geometry[shot_signature(HERE, dict(cut, source_start_frame=0), index, line)] = dict(
            kind="core", relations={relation: dict(channels=[channel], events=[
                dict(ranges={channel: list(bounds)}, hold_frames=2) for bounds in ranges])})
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
        question=TITLE, phenomenon="电梯上行时，井道侧面的对重同时下行。",
        decision="用同一井道和楼层参照追踪绳路，再用空厢与载人对照解释重量差。",
        research=bind("research.md"), treatment=bind("treatment.md"), discoveries=discoveries,
        topic_selection=selection, selection_domain=dict(primary="工程建筑", basis="乘梯体验连接曳引和重力势能",
            intended_audience="喜欢跟着可见运动看明白日常装置和设计取舍的观众"),
        operations=dict(observations=[dict(source=selection["account_evidence"],
            location="decision.operating_goal", finding=decision["operating_goal"]["core_audience_evidence"],
            implication="从日常入口揭示隐藏运动，延续 CoreXY 和卡尺的观看价值。")],
            uncertainty=decision["uncertainty"], hypothesis=decision["growth_hypothesis"],
            verification=decision["verification"], shot_ids=["lobby", "opposite", "empty", "loaded"]))
    writejson(HERE / "timeline.json", dict(plan=plan, creative=creative, pacing=pacing, sounds=[]))
    writejson(HERE / "edit.json", dict(title=TITLE, output="电梯上楼时，井道里有什么正在往下走.mp4",
        visual_pipeline=1, composition="ffmpeg", bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json", voice_direction="voice_direction.json", preview_step=4, shots=cuts))
    claims = {relation: dict(source=source, quote=finding, expectation=finding)
              for _, relation, _, finding, source in SHOTS}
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
