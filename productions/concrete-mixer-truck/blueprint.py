"""Compile picture timing around the measured CosyVoice speech."""
import argparse
import json
import math
import re
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = "搅拌车滚筒一反转，混凝土怎么自己爬了出来"
BEATS = (
    ("tail", "车尾抬高的滚筒口正在落料，固定溜槽接住混凝土。", "curious"),
    ("section", "整套双螺旋贴着筒壁转，延伸到同一个筒口。", "explanatory"),
    ("tumble", "叶片拨起筒底料团，料团脱离叶片并落回。", "explanatory"),
    ("inward", "同一条螺旋依次扫过几个固定底点，过底位置朝车头。", "explanatory"),
    ("reverse", "同一构图中滚筒减速、停顿并反转，过底位置开始朝车尾。", "explanatory"),
    ("exit", "料经过筒口落到固定槽中并滑入工地模框。", "reflective"),
)
LIMITS = "原创教学剖视，料团为定性示踪，设备尺寸和材料流变为示意。"


def bind(name):
    return {"path": name, "sha256": filehash(HERE / name)}


def captions(line, samples):
    words = re.findall(r"[^，。？！、]{1,15}[，。？！、]?", line)
    rows = []
    position = 0
    for word in words:
        if rows and len(rows[-1]["text"] + word) <= 18:
            rows[-1]["text"] += word
        else:
            rows.append(dict(text=word, offset_samples=round(samples * position / len(line))))
        position += len(word)
    return rows


def mechanics_plan(cuts, lines):
    source = "https://www.xinghuotec.com/products/Construction-Equipment/Concrete-Machinery_1560163/concrete-mixer-truck.html"
    claims = {
        "helix": dict(source=source, quote="双螺旋叶片随液压驱动滚筒转动",
                      expectation="核对叶根与筒壁、两片相位和过底位置的扫掠方向"),
        "lift": dict(source=source, quote="搅拌方向不断抬起和翻动物料",
                     expectation="示踪料团在滚筒内抬落，换向后向尾口移动"),
        "discharge": dict(source="research.md", quote="倾斜筒身、尾架、料斗和固定溜槽",
                          expectation="料流从抬高的尾口沿固定槽下降，落入模框"),
    }

    def event(hold, **ranges):
        return dict(ranges=ranges, hold_frames=hold)

    mixing = event(10, speed=[.89, .91], sweep=[-.64, -.60])
    unloading = event(10, speed=[-.91, -.89], sweep=[.60, .64])
    stationary = event(20, speed=[-.001, .001], sweep=[-.001, .001])
    shots = {}
    for index, (cut, line) in enumerate(zip(cuts, lines, strict=True)):
        phases = [unloading] if index in (0, 5) else [mixing]
        if index == 4:
            phases = [event(10, speed=[.62, .89], sweep=[-.62, -.42]), stationary, unloading]
        relations = {"helix": dict(channels=["speed", "sweep"], events=phases)}
        if index in (0, 5):
            relations["discharge"] = dict(channels=["fall"], events=[event(30, fall=[2.1, 2.7])])
        elif index in (2, 3, 4):
            evidence = (
                [event(2, height=[-1.30, -1.08]), event(2, height=[-.8, -.43]),
                 event(2, height=[-1.30, -1.08])] if index == 2 else
                [event(3, axial=[1.35, 1.85]), event(3, axial=[-1.20, -.75])] if index == 3 else
                [event(3, axial=[-1.35, -.80]), event(3, axial=[2.50, 2.85])]
            )
            relations["lift"] = dict(channels=["height", "axial"], events=evidence)
        shots[shot_signature(HERE, cut, index, line)] = dict(kind="core", relations=relations)
    return dict(evidence=bind("research.md"), verifier_sha256=filehash(HERE / "mechanics_review.py"),
                claims=claims, shots=shots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--audition", type=Path)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    audition = json.loads(args.audition.read_text()) if args.audition else None
    measured = {row["id"]: row["end_sample"] - row["start_sample"]
                for row in audition["speech"]} if audition else {}
    plan = dict(shots=[], narration=[], actions=[])
    direction_beats, cuts = [], []
    cursor = 0
    lines = (HERE / "narration.txt").read_text().splitlines()
    for index, ((shot, change, emotion), line) in enumerate(zip(BEATS, lines, strict=True)):
        key = f"part-{index + 1}"
        samples = measured.get(key, len(line) * 12000)
        lead = (11, 4, 10, 8, 11, 7)[index]
        tail = (16, 16, 20, 15, 26, 45)[index]
        start = cursor + lead
        deadline = start + math.ceil(samples / 1600) + 6
        end = deadline + tail
        plan["shots"].append(dict(id=shot, start_frame=cursor, end_frame=end,
                                  source_start_frame=0, action_views={shot: 0}))
        plan["actions"].append(dict(id=shot, start_frame=cursor, end_frame=end,
                                    source_start_frame=0, source=bind("scene.py"),
                                    start_state=shot, end_state=change,
                                    curve="筒体角度和示踪物轨迹", constraints=LIMITS))
        plan["narration"].append(dict(id=key, text=line, start_frame=start, deadline_frame=deadline,
                                       knowledge_ids=[shot]))
        if audition:
            plan["narration"][-1]["subtitles"] = captions(line, samples)
        direction_beats.append(dict(story_purpose=change, segments=[dict(segment_id=key, emotion=emotion)]))
        cut = dict(id=shot, scene="scene.py", scene_shot=index, frames=end - cursor,
                   source_start_frame=0, scene_inputs=["../../blender/cinematic.py", "shot-lengths.json"],
                   mechanics=dict(evidence="research.md"))
        if 1 <= index <= 4:
            cut["labels"] = [[.48, 3.9, ("剖视 · 料流示意", "搅拌方向 · 料流示意",
                                        "车头在左 · 筒口在右", "换向 · 料流示意")[index - 1]]]
        cuts.append(cut)
        cursor = end
    plan["frame_count"] = cursor
    direction = plan_direction(plan, direction_beats, load_profile(), "cosyvoice3", source_root=HERE)
    if not audition:
        for action in plan["actions"]:
            action["source"]["path"] = str(HERE / action["source"]["path"])
        writejson(args.work / "voice-plan.json", plan)
        writejson(args.work / "voice-direction.json", direction)
        return
    for row, original in zip(direction["segments"], audition["voice_direction"]["segments"], strict=True):
        if row["text"] != original["text"]:
            raise ValueError("Read needs to match the approved narration text")
        for field in ("delivery_style", "emotion", "emotion_intensity", "speaking_rate", "emphasis_words",
                      "selected_tts", "take", "tts_parameters", "engine_controls"):
            if field in original:
                row[field] = original[field]

    writejson(HERE / "voice_direction.json", direction)
    writejson(HERE / "shot-lengths.json", [cut["frames"] for cut in cuts])
    writejson(HERE / "mechanics-plan.json", mechanics_plan(cuts, lines))
    writejson(HERE / "timeline.json", dict(plan=plan, creative=dict(
        question=TITLE,
        phenomenon="双螺旋随滚筒一起转，搅拌和卸料时扫过筒底的顺序相反。",
        decision="以车架为参照观察出料，再固定剖视比较同一螺旋的两个方向。",
        research=bind("research.md"), treatment=bind("treatment.md"),
        discoveries=[dict(id=shot, discovery=change, relevance=change, limitations=LIMITS,
                          evidence=[dict(bind("research.md"), source="research.md", position="机械证据")])
                     for shot, change, _ in BEATS]), sounds=[]))
    writejson(HERE / "edit.json", dict(title=TITLE, output=f"{TITLE}.mp4", visual_pipeline=1,
        composition="ffmpeg", bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json", voice_direction="voice_direction.json", preview_step=4, shots=cuts))


if __name__ == "__main__":
    main()
