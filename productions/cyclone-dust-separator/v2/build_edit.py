"""Assemble the picture cut, positioned CosyVoice takes and action-synced foley."""

import json
import math
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import ROOT, filehash, writejson

from measure import segments

HERE = Path(__file__).resolve().parent
TITLE = "两根管怎样把木屑留在桶里？"
EPA = "https://www3.epa.gov/ttncatc1/dir1/fcyclon.pdf"
FILTER = "https://www3.epa.gov/ttncatc1/dir1/ff-pulse.pdf"
INPUTS = ["../scene.py", "assembly.py", *(
    f"../../../blender/{name}.py"
    for name in ("cinematic", "observation_path", "product_visuals")
)]
SHOTS = [
    (0, "pickup"), (119, "workshop"), (510, "tangent"), (677, "vortex"),
    (986, "coarse"), (1188, "drop"), (1330, "fine"), (1547, "filter"),
    (1685, "fibers"), (1947, "workshop-return"), (2215, "open-drum"), (2383, "filter-result"),
]
END = 2485
# The final take leads into the open-drum reveal.
VOICE_STARTS = (28, 280, 514, 751, 1024, 1321, 1580, 1920, 2195)
RELATIONS = {
    "tangent": ("inlet", ("x", "y", "offset"), EPA, "侧面切向入口和中心排气"),
    "vortex": ("vortex", ("outer_z", "inner_z"), EPA, "近壁下行与轴线上返"),
    "coarse": ("chips", ("z", "radius", "at_wall"), EPA, "木屑离开入口后接近外壁"),
    "drop": ("chips", ("z", "radius", "landed"), EPA, "木屑穿过落屑口进入桶"),
    "fine": ("fine", ("x", "z"), EPA, "中心回流可能携带细粉"),
    "filter": ("filter", ("x",), FILTER, "部分细灰留在滤芯的含尘面"),
}
QUOTES = {
    "inlet": "入口贴近筒壁偏置，排气管位于轴线上并向筒内伸入",
    "vortex": "典型逆流旋风的近壁气流沿锥筒下行，中心气流从排气管上返",
    "chips": "较粗的同类颗粒更难跟随急弯，可以移至外壁，沿壁进入集屑桶",
    "fine": "中心回流仍可能携带细粉",
    "filter": "有些细粉留在褶皱滤材的含尘侧",
}
LABELS = {
    "tangent": [[.5, 4.8, "隐去顶盖 · 切向进气"]],
    "vortex": [[1.2, 8.7, "示意"]],
    "coarse": [[.35, 3.1, "颗粒运动示意"]],
    "filter": [[.3, 3.7, "褶皱滤材 · 含尘侧"]],
    "fibers": [[.4, 4.3, "滤材纤维 · 放大示意"]],
}


def bound(name, root=HERE):
    return {"path": name, "sha256": filehash(root / name)}


def cue(shot, frame, channel, file, length, description):
    start = dict((name, start) for start, name in SHOTS)[shot] + frame
    path = (HERE / file).relative_to(ROOT).as_posix()
    return dict(id=file.removesuffix(".wav"), action_id=shot, start_frame=start,
                end_frame=start + length, kind="impact", event=description, sample=bound(path, ROOT),
                witness={"channel": f"review.chips.{channel}",
                         "previous_range": [0, 0], "range": [1, 1]})


def main():

    samples = json.loads((HERE / "speech-measurements.json").read_text())
    subtitle_timing = json.loads((HERE / "subtitle-timing.json").read_text())
    voice_id = load_profile()["id"]
    narration, directions = [], []
    for start, row in zip(VOICE_STARTS, segments(), strict=True):
        name, line = row["segment_id"], row["text"]
        count = samples[name]
        timing = subtitle_timing[name]
        parts = timing["parts"]
        if "".join(part["text"] for part in parts) != line:
            raise ValueError(f"{name}: update subtitle timing against the new recording.")
        offsets = [part["offset_samples"] for part in parts]
        if not offsets or offsets[0] != 0 or offsets != sorted(set(offsets)) or offsets[-1] >= count:
            raise ValueError(f"{name}: subtitle cuts fall outside the measured recording.")
        narration.append(dict(id=name, text=line, start_frame=start,
                              deadline_frame=start + math.ceil(count / 1600) + 2,
                              knowledge_ids=[name], subtitles=parts,
                              subtitle_audio_sha256=timing["audio_sha256"]))
        scene = next(shot for at, shot in reversed(SHOTS) if at <= start)
        directions.append(dict(row, story_purpose=line, voice_id=voice_id, scene_id=scene,
                               pause_before_ms=0, pause_after_ms=0, target_duration_ms=math.ceil(count / 48),
                               selected_tts="cosyvoice3", review_required=True))

    cuts, slots, actions, reviews = [], [], [], {}
    claims = {}
    scene = bound("scene.py")
    for index, (start, name) in enumerate(SHOTS):
        end = SHOTS[index + 1][0] if index + 1 < len(SHOTS) else END
        cut = dict(id=name, scene="scene.py", scene_shot=index, scene_inputs=INPUTS, frames=end - start)
        slot = dict(id=name, start_frame=start, end_frame=end, source_start_frame=0)
        if name in LABELS:
            cut["labels"] = LABELS[name]
        if name in RELATIONS:
            relation, channels, source, description = RELATIONS[name]
            claims.setdefault(relation, dict(source=source, quote=QUOTES[relation], expectation=description))
            cut["mechanics"] = {"evidence": "research.md"}
            slot["action_views"] = {name: 0}
            actions.append(dict(id=name, start_frame=start, end_frame=end, source_start_frame=0,
                                source=scene, start_state="本镜的教学工况", end_state=description,
                                curve="逐帧求值", constraints="范围见 research.md"))
            observations = {"channels": list(channels)}
            if name == "vortex":
                observations["events"] = [
                    {"ranges": {"outer_z": [2.5, 2.65], "inner_z": [1.26, 1.6]}},
                    {"ranges": {"outer_z": [1.25, 1.58], "inner_z": [2.8, 3.2]}},
                ]
            review = dict(kind="core", relations={relation: observations})
        elif name == "fibers":
            review = dict(kind="auxiliary", basis="概念放大图，展示滤材含尘侧的纤维与截留。")
        elif name == "filter-result":
            review = dict(kind="auxiliary", basis="同一滤芯含尘侧的滞留细粉，作为定性结果展示。")
        else:
            review = dict(kind="exterior", basis="观察设备、使用动作与桶内收集到的木屑。")
        words = "\n".join(row["text"] for row in narration if row["start_frame"] < end
                          and row["start_frame"] * 1600 + samples[row["id"]] > start * 1600)
        reviews[shot_signature(HERE, dict(cut, source_start_frame=0), index, words)] = review
        cuts.append(cut)
        slots.append(slot)

    edit = dict(title=TITLE, output="cyclone-dust-separator-final.mp4", composition="ffmpeg",
                shots=cuts, timeline="timeline.json", voice_direction="voice_direction.json",
                preview_step=3, ending_start_frame=dict((name, start) for start, name in SHOTS)["open-drum"],
                bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    creative = dict(phenomenon="一条吸尘气路把桌面的混合物留在两处。", question=TITLE,
                    decision="跟随木屑和细粉，沿机器内外各看一次它们走过的路。",
                    research=bound("research.md"), treatment=bound("treatment.md"))
    timeline = dict(plan=dict(frame_count=END, shots=slots, actions=actions, narration=narration),
                    creative=creative, speech_clock="measured", sounds=[
                        cue("coarse", 96, "at_wall", "wood-on-cone.wav", 11, "代表性粗屑接触筒壁"),
                        cue("drop", 95, "landed", "wood-in-drum.wav", 19, "代表性粗屑落入桶底"),
                    ])
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", timeline)
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=directions))
    writejson(HERE / "mechanics-plan.json", dict(evidence=bound("research.md"), claims=claims, shots=reviews,
                                                 verifier_sha256=filehash(HERE / "mechanics_review.py")))


if __name__ == "__main__":
    main()
