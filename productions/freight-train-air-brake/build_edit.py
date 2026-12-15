"""Place measured narration and the episode's views on a common timeline."""

import json
import math
import re
from pathlib import Path

from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

from measure import lines, voice_spec

HERE = Path(__file__).resolve().parent
TITLE = "货运列车为什么一放气就刹车？"
SHOTS = (
    ("opening", 1, 1, "长货列与车厢分离的问题"),
    ("separation", 2, 3, "软管脱开和压力降低"),
    ("direct", 4, 5, "直通式制动失去机车供气"),
    ("charge", 6, 7, "列车管为各车储气筒充气"),
    ("valve", 8, 9, "制动管与储气筒的压差改变阀位"),
    ("brake", 10, 12, "储气进入制动缸、杠杆将闸瓦压向轮面"),
    ("emergency", 13, 15, "软管分离使两侧列车管失压并启动制动"),
    ("delay", 16, 17, "压力变化从车头向车尾传播"),
    ("coupler", 18, 19, "车钩间隙依次收紧"),
    ("relay", 20, 21, "沿途车辆接力排气传递紧急制动"),
    ("release", 22, 24, "制动缸排气松闸、储气筒重新充气"),
    ("electric", 25, 26, "电控命令与气动执行的分工"),
    ("recharge", 27, 27, "制动时供气管继续补充各车储气"),
    ("ending", 28, 29, "整列近同步制动并继续补气"),
)
def bound(name):
    return {"path": name, "sha256": filehash(HERE / name)}


def captions(line, samples):
    consumed = 0
    parts = []
    for phrase in re.findall(r"[^，。！？、]+[，。！？、]?", line):
        if parts and len(parts[-1]["text"] + phrase) <= 21:
            parts[-1]["text"] += phrase
        else:
            parts.append({"text": phrase, "offset_samples": round(samples * consumed / len(line))})
        consumed += len(phrase)
    return parts


def main():
    measured = json.loads((HERE / "speech-measurements.json").read_text())
    narration_lines = lines()
    voice_id = load_profile()["id"]
    scene = bound("scene.py")
    cuts, shots, actions, narration, segments = [], [], [], [], []
    elapsed = 0
    for shot_index, (name, first, last, discovery) in enumerate(SHOTS):
        cursor = elapsed + (10 if shot_index == 0 else 6)
        for index in range(first, last + 1):
            line = narration_lines[index - 1]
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
        stop = cursor + (55 if shot_index == len(SHOTS) - 1 else 8)
        frames = stop - elapsed
        cut = dict(id=name, scene="scene.py", scene_shot=shot_index, frames=frames,
                   scene_inputs=["../../blender/cinematic.py", "rail.py"])
        if shot_index:
            cut["mechanics"] = {"evidence": "research.md"}
        cuts.append(cut)
        shots.append(dict(id=name, start_frame=elapsed, end_frame=stop,
                          source_start_frame=0, action_views={name: 0} if shot_index else {}))
        if shot_index:
            actions.append(dict(id=name, start_frame=elapsed, end_frame=stop, source_start_frame=0,
                                source=scene, start_state="本镜初始工况", end_state=discovery,
                                curve="逐帧求值", constraints="教学简化和资料依据见 research.md"))
        elapsed = stop

    edit = dict(title=TITLE, output="freight-train-air-brake.mp4", composition="ffmpeg", visual_pipeline=1, shots=cuts,
                timeline="timeline.json", voice_direction="voice_direction.json", preview_step=5,
                ending_start_frame=shots[-1]["start_frame"], bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    creative = dict(phenomenon=SHOTS[0][3], question=TITLE,
                    decision="从列车断连切入，追踪各车储气和压力命令，再观察全列协同及电控。",
                    research=bound("research.md"), treatment=bound("treatment.md"))
    separation = shots[1]["start_frame"]
    air = bound("air-foley.flac")
    air["path"] = f"productions/{HERE.name}/{air['path']}"
    sounds = [dict(action_id="separation", kind="release", event="两侧软管管口开始排气",
                   start_frame=separation + 54, end_frame=separation + 87, sample=air,
                   witness=dict(channel="review.train.vent_count", previous_range=[0, 0], range=[10, 10]))]
    timeline = dict(plan=dict(frame_count=elapsed, shots=shots, actions=actions, narration=narration),
                    creative=creative, speech_clock="measured", sounds=sounds)
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", timeline)
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=segments))
    writejson(HERE / "shot-lengths.json", [cut["frames"] for cut in cuts])
    print(f"{elapsed} frames, {elapsed / 30:.2f}s")


if __name__ == "__main__":
    main()
