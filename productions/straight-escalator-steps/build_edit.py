"""Compile the seven moving views and measured CosyVoice takes."""
import json
import math
import re
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson
from measure import sections, voice_spec

HERE = Path(__file__).resolve().parent
SOURCE = "https://en.wikipedia.org/wiki/Escalator#Components"
INPUTS = ["../../blender/cinematic.py", "../quarter-turn-faucet/scene.py"]
SHOTS = (
    ("exit", 8.4, "", "扶梯坡顶的相邻梯级变成同一高度"),
    ("cutaway", 12, "", "两只轮子各走一条轨道"),
    ("slope", 11.5, "", "斜坡上同一级的两只轮子保持齐平"),
    ("flatten", 10.8, "", "领先的梯级先上平段，落后的梯级追平"),
    ("comb", 13, "出口梳齿", "固定梳齿与移动踏板的槽交错"),
    ("return", 11, "", "金色梯级翻到地板下，踏面向下往回走"),
    ("entry", 12, "", "入口处相邻梯级逐渐拉开高度"),
)
CHANNELS = {
    "band": ["x", "z", "tread_normal", "wheel_height_difference", "next_step_height"],
    "comb": ["relative_position", "tread_normal"],
}


def bound(name):
    return {"path": name, "sha256": filehash(HERE / name)}


def captions(line, samples):
    consumed = 0
    parts = []
    for phrase in re.findall(r"[^，。！？、]+[，。！？、]?", line):
        if parts and len(parts[-1]["text"] + phrase) <= 22:
            parts[-1]["text"] += phrase
        else:
            parts.append({"text": phrase, "offset_samples": round(samples*consumed/len(line))})
        consumed += len(phrase)
    return parts


def main():
    measured = json.loads((HERE / "speech-measurements.json").read_text())
    evidence = bound("research.md")
    voice_id = load_profile()["id"]
    cuts, shots, actions, narration, segments, discoveries = [], [], [], [], [], []
    mechanics, pacing = {}, {}
    elapsed = index = 0
    for shot_index, ((name, seconds, label, discovery), lines) in enumerate(zip(SHOTS, sections(), strict=True)):
        cursor = elapsed + 8
        relations = ["band", "comb"] if name == "comb" else ["band"]
        for line in lines:
            index += 1
            segment = voice_spec(index, line)
            key = segment["segment_id"]
            row = measured[key]
            if row["text"] != line:
                raise ValueError(f"Remeasure {key}")
            samples = row["samples"]
            deadline = cursor + math.ceil(samples/1600) + 5
            narration.append(dict(id=key, text=line, start_frame=cursor, deadline_frame=deadline,
                                  knowledge_ids=[name], subtitles=captions(line, samples)))
            segments.append(dict(segment, story_purpose=discovery, voice_id=voice_id, scene_id=name,
                                 pause_before_ms=0, pause_after_ms=0, target_duration_ms=math.ceil(samples/48),
                                 selected_tts="cosyvoice3", review_required=True))
            if row.get("take"):
                segments[-1]["take"] = row["take"]
            cursor = deadline + 3
        frames = max(round(seconds*30), cursor-elapsed+(20 if name in ("exit","entry") else 10))
        stop = elapsed + frames
        scene = {"exit": "scene-landing.py", "slope": "scene-retake.py"}.get(name, "scene.py")
        scene_inputs = [*INPUTS]
        if scene != "scene.py":
            scene_inputs.append("scene.py")
        if name == "exit":
            scene_inputs.append("scene-retake.py")
        cut = dict(id=name, scene=scene, scene_shot=shot_index, frames=frames,
                   mechanics={"evidence": "research.md"}, scene_inputs=scene_inputs,
                   labels=[[.35, min(frames/30-.45, 4.9), label]] if label else [])
        cuts.append(cut)
        shots.append(dict(id=name, start_frame=elapsed, end_frame=stop,
                          source_start_frame=0, action_views={name: 0}))
        actions.append(dict(id=name, start_frame=elapsed, end_frame=stop, source_start_frame=0,
                            source=bound(scene), start_state="梯级链向前运动，沿金色梯级追踪", end_state=discovery,
                            curve="沿封闭导轨运行", constraints="同一梯级的两个轮轴固定于梯级"))
        discoveries.append(dict(id=name, discovery=discovery, relevance=discovery,
                                limitations="常见直线式扶梯的示意模型。",
                                evidence=[dict(evidence, source=SOURCE, position="梯级和闭环轨道")] ))
        pacing[name] = dict(watch_task=discovery, camera_reason=discovery,
                            exit_condition=discovery, mechanical_event=discovery,
                            increments=[dict(id=f"{name}-view", discovery=discovery, evidence="research.md",
                                             knowledge_id=name, frames=[elapsed, stop],
                                             visual=dict(target=label or "金色梯级", action=discovery,
                                                         payoff=discovery, action_id=name))],
                            events=[], observation=[])
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), shot_index, "\n".join(lines))
        mechanics[signature] = dict(kind="core", relations={
            relation: {"channels": CHANNELS[relation]} for relation in relations})
        elapsed = stop

    title = "扶梯一边爬坡，为什么还能把台阶铺平？"
    edit = dict(title=title, output="straight-escalator-steps-v2.mp4", composition="ffmpeg", shots=cuts,
                timeline="timeline.json", voice_direction="voice_direction.json", preview_step=5,
                ending_start_frame=shots[-1]["start_frame"], bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    creative = dict(phenomenon="扶梯出口的梯级由高低错开逐渐连成平面", question=title,
                    decision="跟随同一金色梯级，先看平段，再走一圈闭环",
                    research=evidence, treatment=bound("treatment.md"), discoveries=discoveries,
                    operations=dict(observations=[], uncertainty="抖音同题转化和独立观众理解待核。",
                                    hypothesis="常乘扶梯的人可以从坡顶的高差立即理解问题。",
                                    verification="复查首镜和坡顶追平动作，发布后核同龄归因关注。",
                                    shot_ids=[row["id"] for row in shots]))
    if (HERE / "topic-binding.json").exists():
        creative["topic_selection"] = json.loads((HERE / "topic-binding.json").read_text())
    claims = {
        "band": dict(source=SOURCE, quote="One track guides the front wheels of the steps",
                     expectation="同一级双滚轮轴距固定，乘客侧同高，回程踏面翻转。"),
        "comb": dict(source=SOURCE, quote="cleats on its edge which mesh with the matching cleats on each step",
                     expectation="梳齿交错伸入踏板的纵向间隙。"),
    }
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", dict(plan=dict(frame_count=elapsed, shots=shots, actions=actions,
                       narration=narration), creative=creative, pacing=pacing, speech_clock="measured"))
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=segments))
    writejson(HERE / "mechanics-plan.json", dict(evidence=evidence, claims=claims, shots=mechanics,
                                                 verifier_sha256=filehash(HERE / "mechanics_review.py")))
    print(f"{elapsed} frames, {elapsed/30:.2f}s")


if __name__ == "__main__":
    main()
