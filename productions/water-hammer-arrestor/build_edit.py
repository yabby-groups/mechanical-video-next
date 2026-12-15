"""Place measured CosyVoice takes and the original Blender views on the joint timeline."""

import json
import math
import re
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

from measure import sections, voice_spec

HERE = Path(__file__).resolve().parent
TITLE = "洗衣机停了进水，墙里为什么会响？"
SHOTS = (
    ("laundry", 8.8, "停进水与墙内敲击在时间上相遇"),
    ("closure", 11, "阀前先减速，压力从关阀处升高"),
    ("wave", 15, "水原先向右流，压力变化向左越过两个观察点"),
    ("pipe", 11, "压力变化传过弯头，管子可能抖动"),
    ("install", 10, "洗衣机水路旁有一间密封的空气室"),
    ("piston", 16, "活塞上移腾出容积，气室压缩后将活塞推回"),
    ("return", 10, "用响声和停进水的时间关系开始排查"),
)
WHITE_PAPER = "https://cdn.siouxchief.com/prodscmwebsite/WhitePapers/WATER%20HAMMER%20CONTROL%20-%20WHITE%20PAPER.PDF"
SPEC = "https://cdn.siouxchief.com/prodscmwebsite/SpecSheets/660-HB%20-%20MINIRESTER%20WATER%20HAMMER%20ARRESTER%20-%20SPEC%20SHEET.PDF"
CLAIMS = {
    "laundry": (WHITE_PAPER, "管壁振动或管子碰到周围构件，都可能发出声音", "供水管可发生小幅衰减振动。"),
    "pipe_wave": (WHITE_PAPER, "压力升高的前沿继续往上游传", "关阀后压力变化远离阀门，依次越过标记。"),
    "bend": (WHITE_PAPER, "会改变弯头、接头及支撑位置的受力", "传播前沿沿弯头运动，弯头可发生小幅衰减振动。"),
    "piston": (SPEC, "一小部分水暂时进入支筒水侧，空气体积减小、压力升高", "水和封闭空气分居活塞两侧，压缩后回位。"),
}
OBSERVATIONS = {
    "laundry": ("laundry", ["pipe_shudder"]),
    "closure": ("pipe_wave", ["gate_z", "front_x", "front_visible"]),
    "wave": ("pipe_wave", ["gate_z", "front_x", "front_visible"]),
    "pipe": ("bend", ["elbow_z", "front_x", "front_z"]),
    "install": ("laundry", ["pipe_shudder"]),
    "piston": ("piston", ["piston_z", "water_top", "air_bottom", "air_height", "water_bottom"]),
    "return": ("laundry", ["pipe_shudder"]),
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
            parts.append({"text": phrase, "offset_samples": round(samples * consumed / len(line))})
        consumed += len(phrase)
    return parts


def main():
    measured = json.loads((HERE / "speech-measurements.json").read_text())
    voice_id = load_profile()["id"]
    cuts, shots, actions, narration, segments = [], [], [], [], []
    scene = bound("scene.py")
    inputs = ["../../blender/cinematic.py", "../quarter-turn-faucet/scene.py"]
    elapsed = index = 0
    for shot_index, ((name, seconds, discovery), lines) in enumerate(zip(SHOTS, sections(), strict=True)):
        cursor = elapsed + (29 if name == "laundry" else 8)
        for line in lines:
            index += 1
            segment = voice_spec(index, line)
            key = segment["segment_id"]
            row = measured[key]
            if row["text"] != line:
                raise ValueError(f"Remeasure {key}")
            samples = row["samples"]
            deadline = cursor + math.ceil(samples / 1600) + 4
            narration.append(dict(id=key, text=line, start_frame=cursor, deadline_frame=deadline,
                                  knowledge_ids=[name], subtitles=captions(line, samples)))
            segments.append(dict(segment, story_purpose=discovery, voice_id=voice_id, scene_id=name,
                                 pause_before_ms=0, pause_after_ms=0, target_duration_ms=math.ceil(samples / 48),
                                 selected_tts="cosyvoice3", review_required=True))
            if row.get("take"):
                segments[-1]["take"] = row["take"]
            cursor = deadline + 2
        frames = max(round(seconds * 30), cursor - elapsed + 8)
        stop = elapsed + frames
        cut = dict(id=name, scene=scene["path"], scene_shot=shot_index, frames=frames,
                   scene_inputs=inputs, mechanics={"evidence": "research.md"})
        if name in {"wave", "pipe", "piston"}:
            label = "压力传播 · 放慢示意" if name != "piston" else "活塞式水锤吸收器 · 剖面示意"
            cut["labels"] = [[.15, min(frames / 30 - .4, 7.5), label]]
        cuts.append(cut)
        shots.append(dict(id=name, start_frame=elapsed, end_frame=stop,
                          source_start_frame=0, action_views={name: 0}))
        actions.append(dict(id=name, start_frame=elapsed, end_frame=stop, source_start_frame=0,
                            source=scene, start_state="本镜建立的现象或教学工况", end_state=discovery,
                            curve="逐帧求值", constraints="范围见 research.md"))
        elapsed = stop

    edit = dict(title=TITLE, output="water-hammer-arrestor.mp4", composition="ffmpeg", shots=cuts,
                timeline="timeline.json", voice_direction="voice_direction.json", preview_step=5,
                ending_start_frame=shots[-1]["start_frame"], bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    creative = dict(phenomenon=SHOTS[0][2], question=TITLE,
                    decision="追踪同一次快关阀造成的压力变化，再给这股来势寻找容积。",
                    research=bound("research.md"), treatment=bound("treatment.md"))
    bang = math.floor(shots[0]["end_frame"] * .09) + 1
    sounds = [dict(kind="vibration", action_id="laundry", start_frame=bang, end_frame=bang + 8,
                   event="供水铜管开始振动",
                   witness=dict(channel="review.laundry.pipe_shudder",
                                previous_range=[-.000001, .000001], range=[.0000011, .019]))]
    timeline = dict(plan=dict(frame_count=elapsed, shots=shots, actions=actions, narration=narration),
                    creative=creative, speech_clock="measured", sounds=sounds)
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", timeline)
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=segments))
    configure_mechanics(cuts)
    print(f"{elapsed} frames, {elapsed / 30:.2f}s")


def configure_mechanics(cuts):
    """Bind episode measurements to the current edit and research."""
    rows = {}
    for index, (cut, lines) in enumerate(zip(cuts, sections(), strict=True)):
        name, channels = OBSERVATIONS[cut["id"]]
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), index, "\n".join(lines))
        rows[signature] = dict(kind="core", relations={name: {"channels": channels}})
    claims = {name: dict(source=source, quote=quote, expectation=expectation)
              for name, (source, quote, expectation) in CLAIMS.items()}
    writejson(HERE / "mechanics-plan.json", dict(evidence=bound("research.md"), claims=claims, shots=rows,
                                                 verifier_sha256=filehash(HERE / "mechanics_review.py")))


if __name__ == "__main__":
    main()
