"""Compile the joint timeline from the episode's shot and speech clocks."""

import argparse
import json
import math
import re
from pathlib import Path

from measure import sections, voice_spec
from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
CARDAN = "https://www.mathworks.com/help/sm/ref/universaljoint.html"
RZEPPA = "https://doi.org/10.4271/2016-01-1135"
TORQUE = "https://doi.org/10.1299/transjsme.18-00381"
BOOT = "https://www.aa1car.com/library/cvjoint2.htm"
INPUTS = ["../../blender/cinematic.py", "../quarter-turn-faucet/scene.py"]

SHOTS = (
    ("steering", 255, 16, "", "轮胎自转时轮端轴改变指向", RZEPPA, ("cv",)),
    ("cross", 440, 14, "单十字轴 · 蓝轴匀速", "蓝轴匀速时橙轴一圈内有两次速度波动", CARDAN, ("cross",)),
    ("locate", 345, 10, "轮端球笼 · 教学模型", "收起防尘套后露出一圈钢球", RZEPPA, ("cv",)),
    ("ball-path", 395, 6, "滚道传力 · 示意", "用金球指示内滚道到外滚道的传力路径", TORQUE, ("cv",)),
    ("bisect", 560, 12, "俯视 · 角平分线", "轴夹角变化时白线保持两边半角相同", RZEPPA, ("cv",)),
    ("compare", 355, 8, "上方球笼 · 下方十字轴", "同一输入速度和夹角下观察橙色输出标记", CARDAN, ("cv", "cross", "compare")),
    ("boot", 295, 12, "橡胶防尘套", "褶皱防尘套包住轮端接头", BOOT, ("cv",)),
    ("return", 210, 12, "", "一边转向一边继续驱动前轮", RZEPPA, ("cv",)),
)
CHANNELS = {
    "cv": ["input", "output", "bend"],
    "cross": ["input", "output", "bend"],
    "compare": ["cv_input", "cardan_input", "cv_bend", "cardan_bend"],
}
# Approximate phrase onsets checked against the measured CosyVoice takes.
CAPTION_ONSETS = {
    ("line-03", 234240): 1.80,
    ("line-04", 291840): 5.10,
    ("line-06", 241792): 3.30,
    ("line-07", 264146): 2.70,
    ("line-08", 287064): 3.72,
    ("line-09", 305280): 4.98,
    ("line-12", 237804): 3.84,
    ("line-14", 303360): 3.42,
    ("line-15", 224640): 3.36,
}


def binding(name):
    return {"path": name, "sha256": filehash(HERE / name)}


def caption_parts(line, samples):
    # Measured total duration with proportional phrase starts until word alignment is available.
    consumed = 0
    parts = []
    for phrase in re.findall(r"[^，。！？、]+[，。！？、]?", line):
        if parts and len(parts[-1]["text"] + phrase) <= 24:
            parts[-1]["text"] += phrase
        else:
            parts.append({"text": phrase, "offset_samples": round(samples * consumed / len(line))})
        consumed += len(phrase)
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--estimate", action="store_true", help="Use draft speech timings before PCM exists")
    args = parser.parse_args()
    measurements = {} if args.estimate else json.loads((HERE / "speech-measurements.json").read_text())
    profile = load_profile()
    research = binding("research.md")
    scene = binding("scene.py")
    elapsed = index = 0
    cuts, slots, actions, narration, segments, discoveries = [], [], [], [], [], []
    plan_shots, pacing = {}, {}
    for scene_index, (shot, lines) in enumerate(zip(SHOTS, sections(), strict=True)):
        name, frames, lead, label, outcome, source, _ = shot
        shot_lines = []
        gap = {"cross": 1, "locate": 2, "ball-path": 0}.get(name, 5)
        cursor = elapsed + lead
        if name == "cross":
            # Set up the alternative while the steering wheel is still visible.
            cursor = max(elapsed - 44, narration[-1]["deadline_frame"] + 2)
        for line in lines:
            index += 1
            spec = voice_spec(index, line)
            key = spec["segment_id"]
            measured = {"text": line, "samples": round(len(line) * 48000 / 5.9)} if args.estimate else measurements[key]
            if measured["text"] != line:
                raise ValueError(f"Remeasure the updated line {key}")
            samples = measured["samples"]
            deadline = cursor + math.ceil(samples / 1600) + 5
            subtitles = caption_parts(line, samples)
            if key == "line-03":
                first, second = line.split("。", 1)
                second_start = round(samples * (len(first) + 1) / len(line))
                subtitles = [dict(text=first + "。", offset_samples=0),
                             dict(text=second, offset_samples=second_start)]
            if onset := CAPTION_ONSETS.get((key, samples)):
                subtitles[1]["offset_samples"] = round(onset * 48000)
            shot_lines.append(dict(id=key, text=line, start_frame=cursor, deadline_frame=deadline,
                                   knowledge_ids=[name], subtitles=subtitles))
            start_shot = slots[-1]["id"] if cursor < elapsed else name
            segments.append(dict(spec, story_purpose=outcome, pause_before_ms=0, pause_after_ms=0,
                                 target_duration_ms=math.ceil(samples / 48), scene_id=start_shot,
                                 voice_id=profile["id"], selected_tts="cosyvoice3", review_required=True))
            if measured.get("take"):
                segments[-1]["take"] = measured["take"]
            cursor = deadline + gap

        tail = {"cross": 2, "locate": 3, "ball-path": 6, "compare": 6, "return": 24}.get(name, 12)
        frames = max(frames, cursor - elapsed + tail)
        stop = elapsed + frames
        cut = dict(id=name, scene="scene.py", scene_shot=scene_index, frames=frames,
                   mechanics={"evidence": "research.md"}, scene_inputs=INPUTS,
                   labels=[[.2, frames / 30 - .25, label]] if label else [])
        cuts.append(cut)
        slots.append(dict(id=name, start_frame=elapsed, end_frame=stop,
                          source_start_frame=0, action_views={name: 0}))
        actions.append(dict(id=name, start_frame=elapsed, end_frame=stop, source_start_frame=0,
                            source=scene, start_state="画面显示当前机构的朝向和相位", end_state=outcome,
                            curve="用三维求值验证画面中的轴和球心", constraints="教学模型使用示意尺寸与固定输入速度"))
        narration.extend(shot_lines)
        discoveries.append(dict(id=name, discovery=outcome, relevance=label or outcome,
                                limitations="轴与球心的理想运动，真实滚道接触待核。",
                                evidence=[dict(research, source=source, position="来源与观察边界")]))
        pacing[name] = dict(watch_task=outcome, camera_reason=label or "回到开头的观察位置",
                            exit_condition=outcome, mechanical_event=outcome,
                            increments=[dict(id=f"{name}-view", discovery=outcome, evidence="research.md",
                                             knowledge_id=name, frames=[elapsed, stop],
                                             visual=dict(target=label or "前轮", action=outcome,
                                                         payoff=outcome, action_id=name))],
                            events=[], observation=[])
        elapsed = stop

    for scene_index, (cut, slot, shot) in enumerate(zip(cuts, slots, SHOTS, strict=True)):
        script = "\n".join(row["text"] for row in narration
                           if row["start_frame"] < slot["end_frame"]
                           and row["deadline_frame"] - 5 > slot["start_frame"])
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), scene_index, script)
        plan_shots[signature] = {"kind": "core", "relations": {
            relation: {"channels": CHANNELS[relation]} for relation in shot[-1]
        }}

    output = "outer-cv-joint.mp4"
    edit = dict(title="车轮拐着弯，半轴怎么传动力？", output=output, composition="ffmpeg",
                timeline="timeline.json", voice_direction="voice_direction.json", preview_step=5,
                ending_start_frame=slots[-1]["start_frame"], bgm="assets/audio/bgm/君哥拆机器-V7.wav", shots=cuts)
    creative = dict(phenomenon="前轮边滚边转向，轮端持续受驱动",
                    question="车轮拐着弯，半轴怎么传动力？",
                    decision="沿轮端追到钢球，再用同条件台架对照速度变化",
                    research=research, treatment=binding("treatment.md"), discoveries=discoveries,
                    operations=dict(observations=[], uncertainty="本题实发反馈和独立观众理解 UNKNOWN。",
                                    hypothesis="先看前轮运动，容易找到轮端接头。",
                                    verification="检查第一镜静音时的辨认与动作。", shot_ids=[s[0] for s in SHOTS]))
    claims = {
        "cv": dict(source=RZEPPA, quote="球心在两轴的角平分面内，转轴两侧的半角相同。",
                   expectation="轴端相位相同，六个球心在两轴角平分面内。"),
        "cross": dict(source=CARDAN, quote="The fluctuation increases as the bend angle increases.",
                      expectation="十字销与各自轴垂直，输出相位遵循单十字轴关系。"),
        "compare": dict(source=CARDAN, quote="两套台架以相同输入速度和相同的固定夹角做比较。",
                        expectation="同帧输入相位及偏折角度在两台模型上相等。"),
    }
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", dict(plan=dict(frame_count=elapsed, shots=slots, actions=actions,
                                                    narration=narration), creative=creative, pacing=pacing,
                                           speech_clock="estimated" if args.estimate else "measured"))
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=segments))
    writejson(HERE / "mechanics-plan.json", dict(evidence=research, claims=claims, shots=plan_shots,
                                                 verifier_sha256=filehash(HERE / "mechanics_review.py")))
    print(f"{elapsed} frames, {elapsed / 30:.2f}s, {'estimated' if args.estimate else 'measured'} speech")


if __name__ == "__main__":
    main()
