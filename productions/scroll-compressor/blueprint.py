"""Compile the scroll compressor film against the actual CosyVoice PCM."""
import argparse
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = "空调里这两道弯墙，怎么把冷媒挤向中央"
DISCOVERIES = {
    "intake": "从空调外机进入压缩机，外缘的气腔被涡壁关住。",
    "orbit": "涡盘中心做绕行，方向标持续平行。",
    "eccentric": "轴转一圈，偏心销驱动动涡盘中心绕行。",
    "keys": "防转环与上、下两个垂直约束分别作直线滑动。",
    "compress": "同一个气腔的边界向中心移动，截面积缩小。",
    "discharge": "早一批气腔接通中心口，外缘吸入新气。",
    "return": "回到外机，气腔的行程发生在壳体内。",
}
EMOTIONS = ("curious", "surprised", "explanatory", "explanatory", "satisfying", "reflective")
LIMITS = "原理模型。涡壁、气腔、销与导槽相位联动，省略泄漏、阀片、油路和实际尺寸。"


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
    for index, (line, emotion, picture) in enumerate(zip(lines, EMOTIONS, (
        ("intake",), ("orbit",), ("eccentric", "keys"), ("compress",), ("discharge",), ("return",),
    ), strict=True)):
        speech_id = f"part-{index+1}"
        duration = ceil(samples[speech_id] / 1600) if samples else len(line) * 12
        lead = 10 if index == 0 else 4
        tail = 29 if index == 5 else 11
        start, deadline = cursor + lead, cursor + lead + duration + 5
        end = deadline + tail
        splits = [cursor, *( [start + round(duration * .44)] if len(picture) == 2 else []), end]
        for shot_id, left, right in zip(picture, splits[:-1], splits[1:], strict=True):
            plan["shots"].append(dict(id=shot_id, start_frame=left, end_frame=right,
                                      source_start_frame=0, action_views={shot_id: 0}))
            plan["actions"].append(dict(id=shot_id, start_frame=left, end_frame=right,
                                        source_start_frame=0, source=bind("scene.py"),
                                        start_state=shot_id, end_state=DISCOVERIES[shot_id],
                                        curve="偏心轴角与独立摄影时钟", constraints=LIMITS))
            cuts.append(dict(id=shot_id, scene="scene.py", scene_shot=len(cuts), frames=right-left,
                             scene_inputs=["../../blender/cinematic.py", "geometry.json"],
                             mechanics={"evidence": "research.md"}))
        narration = dict(id=speech_id, text=line, start_frame=start, deadline_frame=deadline,
                         knowledge_ids=list(picture))
        narration["subtitles"] = caption_offsets(line, samples[speech_id] if samples else 5100 * len(line))
        plan["narration"].append(narration)
        beats.append(dict(story_purpose=DISCOVERIES[picture[0]],
                          segments=[dict(segment_id=speech_id, emotion=emotion)]))
        cursor = end
    plan["frame_count"] = cursor
    return plan, beats, cuts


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
        phenomenon="两个互相配合的卷形涡壁推动气腔沿向内的路径缩小。",
        decision="让观众先看到气被关住，再沿朝向标记往下找到偏心与防转，最后接回同一团气。",
        research=bind("research.md"), treatment=bind("treatment.md"), topic_selection=selection,
        discoveries=[dict(id=shot, discovery=finding, relevance=finding, limitations=LIMITS,
                          evidence=[dict(bind("research.md"), source="research.md", position="机械证据")])
                     for shot, finding in DISCOVERIES.items()]), sounds=[]))
    writejson(HERE / "edit.json", dict(title=TITLE, output=f"{TITLE}-画质优化.mp4", visual_pipeline=3,
        composition="ffmpeg", bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json", voice_direction="voice_direction.json", preview_step=4, shots=cuts))


if __name__ == "__main__":
    main()
