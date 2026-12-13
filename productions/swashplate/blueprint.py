"""Compile the swashplate pump film against the actual CosyVoice PCM."""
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
TITLE = "发动机转速一样，挖掘机的液压泵怎么改变油量"
DISCOVERIES = {
    "excavator": "挖掘机举臂与细调，引出泵内同转速的对照。",
    "comparison": "转轴同步，大斜角一侧的柱塞移动更远。",
    "shoe": "滑靴贴着斜盘，在一圈内顺次经过低点与高点。",
    "ports": "固定配流盘把扩张油腔接向入口，把收缩油腔接向出口。",
    "stroke": "斜盘角改变工作行程及每转理论排量。",
    "neutral": "斜盘到零角，缸体仍转，柱塞轴向往复消失。",
    "cylinder": "相同油缸和工况下，比较实际进入油缸的流量和伸杆速度。",
    "return": "用挖掘机斗尖的移动收束到开场的精细定位。",
}
PICTURES = (
    ("excavator", "comparison"), ("shoe",), ("ports",),
    ("stroke", "neutral"), ("cylinder", "return"),
)
CUT_AT = (.39, 0, 0, .60, .74)
EMOTIONS = ("curious", "explanatory", "explanatory", "explanatory", "reflective")
LIMITS = "单泵原理模型，轴向尺寸与斜盘角用于示意。忽略泄漏、过渡槽、控制回路与压力波动。"
KAWASAKI = "https://www.kawasakihydraulics.com/app/uploads/2019/10/k3vk5vSeries.pdf#page=4"
REXROTH = "https://www.boschrexroth.com/media/5233d013-40b6-4e74-9f94-ea466fded6d1"
LABELS = {
    "shoe": "滑靴贴着斜盘",
    "ports": "蓝吸油　橙排油",
    "stroke": "斜盘角度增大",
    "neutral": "理论排量归零",
    "cylinder": "上缸流量更大",
}


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def caption_offsets(text, samples):
    clauses = re.findall(r"[^，。？！、]{1,15}[，。？！、]?", text)
    captions = []
    cursor = 0
    for clause in clauses:
        if captions and len(captions[-1]["text"] + clause) <= 18:
            captions[-1]["text"] += clause
        else:
            captions.append(dict(text=clause, offset_samples=round(samples * cursor / len(text))))
        cursor += len(clause)
    return captions


def make_plan(samples=None):
    lines = (HERE / "narration.txt").read_text().splitlines()
    plan = dict(shots=[], narration=[], actions=[])
    beats, cuts = [], []
    cursor = 0
    for index, (line, emotion, picture) in enumerate(zip(lines, EMOTIONS, PICTURES, strict=True)):
        speech_id = f"part-{index+1}"
        duration = ceil(samples[speech_id] / 1600) if samples else len(line) * 18
        lead = 10 if index == 0 else 4
        tail = 35 if index == 4 else 11
        start, deadline = cursor + lead, cursor + lead + duration + 5
        end = deadline + tail
        splits = [cursor, *( [start + round(duration * CUT_AT[index])] if len(picture) == 2 else []), end]
        for shot_id, left, right in zip(picture, splits[:-1], splits[1:], strict=True):
            plan["shots"].append(dict(id=shot_id, start_frame=left, end_frame=right,
                                      source_start_frame=0, action_views={shot_id: 0}))
            plan["actions"].append(dict(id=shot_id, start_frame=left, end_frame=right,
                                        source_start_frame=0, source=bind("scene.py"),
                                        start_state=shot_id, end_state=DISCOVERIES[shot_id],
                                        curve="统一的缸体角与斜盘位姿函数", constraints=LIMITS))
            cuts.append(dict(id=shot_id, scene="scene.py", scene_shot=len(cuts), frames=right-left,
                             source_start_frame=0,
                             scene_inputs=["../../blender/cinematic.py"],
                             mechanics={"evidence": "research.md"}))
            if shot_id in LABELS:
                begin = (right - left) / 30 * .67 if shot_id == "neutral" else .20
                cuts[-1]["labels"] = [[begin, (right - left) / 30 - .12, LABELS[shot_id]]]
        narration = dict(id=speech_id, text=line, start_frame=start, deadline_frame=deadline,
                         knowledge_ids=list(picture))
        narration["subtitles"] = caption_offsets(line, samples[speech_id] if samples else 5100 * len(line))
        plan["narration"].append(narration)
        beats.append(dict(story_purpose=DISCOVERIES[picture[0]],
                          segments=[dict(segment_id=speech_id, emotion=emotion)]))
        cursor = end
    plan["frame_count"] = cursor
    return plan, beats, cuts


def mechanics_plan(plan, cuts):
    claims = {
        "paired_pumps": (REXROTH, "以相同角速度同步转动", "两个绿标同相，右侧行程更长"),
        "shoe_contact": (KAWASAKI, "滑靴接触面始终贴着斜盘", "跟踪球头、滑靴接触面与缸孔轴线"),
        "port_phasing": (KAWASAKI, "缸孔随缸体依次扫过两条弧形通口", "吸油时油腔扩大，排油时油腔缩小"),
        "displacement": (REXROTH, "柱塞的理论轴向行程和几何排量为零", "斜盘改角，归零后轴仍转"),
        "cylinder_flow": ("research.md", "位移增加对应更大的进油体积", "相同缸径下进油体积和伸杆位移同步"),
        "excavator_tip": ("research.md", "简化动臂、铰点和举升缸", "斗尖随动臂上升且铰点相连"),
    }

    def event(**ranges):
        return dict(ranges=ranges, hold_frames=2)

    relation_rows = (
        ("excavator_tip", ["height"], [event(height=[.25, 1.2]), event(height=[1.4, 3.0])]),
        ("paired_pumps", ["az", "bz", "x"], [event(x=[.94, 1.0]), event(x=[-1.0, -.94])]),
        ("shoe_contact", ["height", "contact"], [event(height=[-.34, -.28]), event(height=[-1.15, -1.09])]),
        ("port_phasing", ["side", "length"], [event(side=[.95, 1.231]), event(side=[-1.231, -.95])]),
        ("displacement", ["slope", "height", "shaft_x"], [event(slope=[.14, .15]), event(slope=[.33, .35])]),
        ("displacement", ["slope", "height", "shaft_x"], [
            event(slope=[0, .0001], shaft_x=[.65, 1.0]),
            event(slope=[0, .0001], shaft_x=[-1.0, -.65]),
        ]),
        ("cylinder_flow", ["low", "high"], [event(low=[.10, .25], high=[.25, .52]),
                                           event(low=[.45, .465], high=[.94, .965])]),
        ("excavator_tip", ["height"], [event(height=[.25, 1.2]), event(height=[1.45, 3.0])]),
    )
    rows = {}
    for index, (cut, relation) in enumerate(zip(cuts, relation_rows, strict=True)):
        name, channels, events = relation
        narration = "\n".join(row["text"] for row in plan["narration"] if cut["id"] in row["knowledge_ids"])
        signature = shot_signature(HERE, cut, index, narration)
        rows[signature] = dict(kind="core", relations={name: dict(channels=channels, events=events)})
    return dict(evidence=bind("research.md"), verifier_sha256=filehash(HERE / "mechanics_review.py"),
                claims={key: dict(source=source, quote=quote, expectation=expectation)
                        for key, (source, quote, expectation) in claims.items()}, shots=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--audition", type=Path)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    audition = json.loads(args.audition.read_text()) if args.audition else None
    samples = {row["id"]: row["end_sample"] - row["start_sample"] for row in audition["speech"]} if audition else None
    plan, beats, cuts = make_plan(samples)
    direction = plan_direction(plan, beats, load_profile(), "cosyvoice3", source_root=HERE)
    if not audition:
        for action in plan["actions"]:
            action["source"]["path"] = str(HERE / action["source"]["path"])
        writejson(args.work / "voice-plan.json", plan)
        writejson(args.work / "voice-direction.json", direction)
        return
    for row, original in zip(direction["segments"], audition["voice_direction"]["segments"], strict=True):
        if row["text"] != original["text"]:
            raise ValueError("The audition must match the final narration")
        for field in ("delivery_style", "emotion", "emotion_intensity", "speaking_rate", "emphasis_words",
                      "selected_tts", "take", "tts_parameters", "engine_controls"):
            if field in original:
                row[field] = original[field]
    selection = json.loads(args.selection.read_text())["episode_topic_selection"]
    selection["account_evidence"] = bind("account-evidence.json")
    writejson(HERE / "voice_direction.json", direction)
    writejson(HERE / "timeline.json", dict(plan=plan, creative=dict(
        question=TITLE,
        phenomenon="转速相同，斜盘角度不同，柱塞往复行程和每转排量随之改变。",
        decision="从同速的两根柱塞入手，追滑靴和配流口，再比较归零和液压缸的可见结果。",
        research=bind("research.md"), treatment=bind("treatment.md"), topic_selection=selection,
        discoveries=[dict(id=shot, discovery=finding, relevance=finding, limitations=LIMITS,
                          evidence=[dict(bind("research.md"), source="research.md", position="机械证据")])
                     for shot, finding in DISCOVERIES.items()]), sounds=[]))
    writejson(HERE / "edit.json", dict(title=TITLE, output=f"{TITLE}.mp4", visual_pipeline=1,
        composition="ffmpeg", bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json", voice_direction="voice_direction.json", preview_step=4, shots=cuts))
    writejson(HERE / "mechanics-plan.json", mechanics_plan(plan, cuts))


if __name__ == "__main__":
    main()
