"""Place measured narration and the cyclone picture edit on independent tracks."""

import json
import math
import re
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

from measure import sections, voice_spec

HERE = Path(__file__).resolve().parent
TITLE = "两根管怎样把木屑留在桶里？"
CYCLONE = "https://en.wikipedia.org/wiki/Cyclonic_separation"
CLAIMS = {
    "inlet": (CYCLONE, "侧面切向入口、近外壁下降的主旋流",
              "侧向进气绕开中心，顶端排气在中心。"),
    "vortex": (CYCLONE, "两股涡旋的轴向方向相反",
               "近壁气流沿锥筒下行，中心气流沿轴线上返。"),
    "chips": (CYCLONE, "可能移至筒壁后沿壁下落",
              "代表性粗颗粒沿外壁下行并穿过落料口。"),
    "dust": (CYCLONE, "中心回流仍可能携带细粉",
             "细颗粒从中心排气去往后级滤芯的含尘侧。"),
}

# Cut on picture discoveries, with speech often continuing over a cut.
SHOTS = (
    ("workshop", 0, (2, .62), "两路软管、集屑桶、木屑在同一个空间", {}),
    ("tangent", 1, (4, .26), "俯视切向入口和居中的排气管", {"inlet": ("x", "y", "inlet_offset")}),
    ("return-flow", 2, (6, .08), "建立同一锥筒中的两股相反流向", {"vortex": ("outer_z", "inner_z")}),
    ("turn", 3, (7, .13), "粗木屑在弯道上靠向外壁", {"inlet": ("x", "y")}),
    ("cart", 9, (7, .61), "转向需要一个横向的力", {}),
    ("drop", 4, (9, .18), "木屑穿过落屑口，排气仍走上方", {"chips": ("z", "radius")}),
    ("fine", 5, (10, .27), "细粉随回流去往滤芯", {"dust": ("x", "z")}),
    ("filter", 6, (11, .18), "细粉走到滤材外侧，洁净侧空气另有出口", {"dust": ("x", "z")}),
    ("two-stages", 8, (13, .35), "保留两个分离级的空间关系，交代风量和积灰取舍",
     {"vortex": ("outer_z", "inner_z"), "chips": ("z", "radius")}),
    ("back-to-shop", 7, None, "回到两根软管在木工吸尘场景中的用途", {}),
)
LABELS = {
    "tangent": (.7, 5.8, "侧面切向进气"),
    "return-flow": (2.4, 9.0, "外涡下行 · 内涡上返"),
    "drop": (3.0, 8.0, "粗木屑落入集屑桶"),
    "filter": (.65, 6.0, "滤材截留细粉"),
    "cart": (2.3, 4.9, "横向推力"),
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


def voice_tracks(measured):
    narration, segments = [], []
    by_line = [line for paragraph in sections() for line in paragraph]
    cursor = 13
    voice_id = load_profile()["id"]
    for index, line in enumerate(by_line, 1):
        segment = voice_spec(index, line)
        name = segment["segment_id"]
        take = measured[name]
        if take["text"] != line:
            raise ValueError(f"Remeasure {name}")
        samples = take["samples"]
        deadline = cursor + math.ceil(samples / 1600) + 3
        narration.append(dict(id=name, text=line, start_frame=cursor, deadline_frame=deadline,
                              knowledge_ids=[name], subtitles=captions(line, samples)))
        segments.append(dict(segment, story_purpose=line, voice_id=voice_id, scene_id="cyclone",
                             pause_before_ms=0, pause_after_ms=0, target_duration_ms=math.ceil(samples/48),
                             selected_tts="cosyvoice3", review_required=True))
        if take.get("take"):
            segments[-1]["take"] = take["take"]
        cursor = deadline + (8 if line.endswith("？") else 4)
    return narration, segments


def main():
    measured = json.loads((HERE / "speech-measurements.json").read_text())
    narration, segments = voice_tracks(measured)
    frame_count = narration[-1]["deadline_frame"] + 29
    scene = bound("scene.py")
    cuts, slots, actions, reviews = [], [], [], {}
    start = 0
    for index, (name, scene_index, marker, discovery, relations) in enumerate(SHOTS):
        stop = frame_count
        if marker:
            line, fraction = marker
            row = narration[line-1]
            stop = row["start_frame"] + round(measured[row["id"]]["samples"] * fraction / 1600)
        frames = stop - start
        cut = dict(id=name, scene=scene["path"], scene_shot=scene_index, frames=frames)
        slot = dict(id=name, start_frame=start, end_frame=stop, source_start_frame=0)
        if name in LABELS:
            first, last, label = LABELS[name]
            cut["labels"] = [[first, min(last, (frames-5)/30), label]]
        if name == "two-stages":
            cut["labels"] = [[4.8, 9.9, "加装旋风桶会增加流阻"],
                             [12.1, 18.6, "粗屑先落桶，滤芯少积灰"]]
        review = dict(kind="exterior", basis="完整设备使用场景，画面不展示内部动作。")
        if name == "cart":
            review = dict(kind="auxiliary", basis="推车轨迹说明横向施力，运动为定性示意。")
        if relations:
            cut["mechanics"] = {"evidence": "research.md"}
            slot["action_views"] = {name: 0}
            actions.append(dict(id=name, start_frame=start, end_frame=stop, source_start_frame=0,
                                source=scene, start_state="本镜的教学工况", end_state=discovery,
                                curve="逐帧求值", constraints="范围见 research.md"))
            review = dict(kind="core", relations={key: {"channels": list(channels)}
                                                  for key, channels in relations.items()})
            if "chips" in relations:
                review["relations"]["chips"]["events"] = [
                    {"ranges": {"z": [2.44, 2.50], "radius": [.86, .93]}},
                    {"ranges": {"z": [.25, 1.26], "radius": [0, .091]}},
                ]
        words = "\n".join(row["text"] for row in narration
                          if row["start_frame"] < stop
                          and row["start_frame"] * 1600 + measured[row["id"]]["samples"] > start * 1600)
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), index, words)
        reviews[signature] = review
        cuts.append(cut)
        slots.append(slot)
        print(f"{start / 30:6.2f}–{stop / 30:6.2f} {name}")
        start = stop

    edit = dict(title=TITLE, output="cyclone-dust-separator.mp4", composition="ffmpeg", shots=cuts,
                timeline="timeline.json", voice_direction="voice_direction.json", preview_step=6,
                visual_pipeline=1, ending_start_frame=slots[-1]["start_frame"],
                subtitle_center_y={name: .95 for name in ("return-flow", "drop", "fine", "two-stages")},
                bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    creative = dict(phenomenon="转弯的空气仍然往上走，粗木屑却留在桶里。",
                    question=TITLE, decision="从气流的两条轴向路径解释粒径分离和后级滤芯。",
                    research=bound("research.md"), treatment=bound("treatment.md"))
    timeline = dict(plan=dict(frame_count=frame_count, shots=slots, actions=actions, narration=narration),
                    creative=creative, speech_clock="measured", sounds=[])
    claims = {name: dict(source=source, quote=quote, expectation=expectation)
              for name, (source, quote, expectation) in CLAIMS.items()}
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", timeline)
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=segments))
    writejson(HERE / "mechanics-plan.json", dict(evidence=bound("research.md"), claims=claims, shots=reviews,
                                                 verifier_sha256=filehash(HERE / "mechanics_review.py")))


if __name__ == "__main__":
    main()
