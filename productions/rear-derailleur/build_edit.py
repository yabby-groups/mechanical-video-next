"""Build the joint edit against sample counts from the selected voice takes."""

import json
from math import ceil, exp, sin
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

from measure import OUTPUT as SPEECH_MEASUREMENTS, segments
from motion import CUTS, Path as ChainPath, bump_frame, closing_return_frames, command, shift_frames

HERE = Path(__file__).resolve().parent
INPUTS = ["geometry.py", "motion.py", "../../blender/cinematic.py"]
TITLE = "自行车换挡，链条又没变长，怎么绕上大飞轮？"
SPEC = "https://productinfo.shimano.com/index.html/product/RD-M5100-SGS"
DRAWING = "https://si.shimano.com/it/pdfs/ev/RD-M5100-4675/EV-RD-M5100-4675.pdf"
CLUTCH = "https://bike.shimano.com/en-SG/technologies/details/shimano-shadow-rdplus.html"
CLAIMS = {
    "chain_route": (DRAWING, "链条经上下导轮折回，换到大飞轮时上侧链路需要更多长度",
                    "链长固定，导向轮横移，导轮架分别放出和收回链长"),
    "capacity": (SPEC, "最大飞轮 51T、最小飞轮 11T，总容量 40T", "同机位剪切比较两档稳态"),
    "clutch": (CLUTCH, "原厂技术页列出弹簧与稳定器摩擦的作用", "相同示意输入下比较导轮架的摆幅"),
}
LABELS = {
    "guide": "上导轮 · 向轮辐侧移动",
    "pay-out": "固定侧视 · 放出链条",
    "take-up": "固定侧视 · 收回链条",
    "spring": "导轮架张紧弹簧 · 结构示意",
    "range-large": "51 齿稳态",
    "range-small": "11 齿稳态",
    "capacity": "单前牙盘 · 51 − 11 = 40 齿",
    "rough-off": "稳定器关闭 · 颠簸示意",
    "clutch": "稳定器摩擦带 · 结构示意",
    "rough-on": "稳定器开启 · 相同颠簸",
}
CHANNELS = ["guide_y", "lower_x", "cage_angle", "loop", "top_run", "return_run", "hop"]
SMALL = {"guide_y": [-.698, -.688], "lower_x": [.06, .09], "return_run": [4.42, 4.46]}
LARGE = {"guide_y": [-.659, -.649], "lower_x": [.27, .30], "return_run": [4.21, 4.25]}


def bound(name):
    return {"path": name, "sha256": filehash(HERE / name)}


def reviewed_states(name):
    endpoints = {
        "opening": [SMALL, LARGE],
        "guide": [SMALL, LARGE],
        "pay-out": [SMALL, LARGE],
        "take-up": [LARGE, SMALL],
        "spring": [LARGE, SMALL],
        "range-large": [{"guide_y": [-.62, -.61], "lower_x": [.44, .48]}],
        "range-small": [{"guide_y": [-1.01, -1.00], "lower_x": [-.89, -.85]}],
        "rough-off": [{"hop": [.04, .075], "cage_angle": [.01, .10]}],
        "rough-on": [{"hop": [.04, .075], "cage_angle": [-.15, -.10]}],
        "closing": [SMALL, LARGE, SMALL],
    }
    return [dict(ranges=state, hold_frames=2) for state in endpoints.get(name, [])]


def foley(shots):
    cues = []

    def cue(shot, name, local_frame, channel, sample, kind, event):
        start, end = shots[shot]
        previous, current = sample(local_frame - 1), sample(local_frame)
        tolerance = min(.00002, abs(current - previous) / 4)
        if tolerance <= 1e-7:
            raise ValueError(f"{name}: measured change is too small.")
        cues.append(dict(id=name, action_id=shot, kind=kind, event=event,
                         start_frame=start + local_frame, end_frame=min(end, start + local_frame + 5),
                         witness=dict(channel=f"review.chain_route.{channel}",
                                      previous_range=[previous - tolerance, previous + tolerance],
                                      range=[current - tolerance, current + tolerance])))

    for shot in ("opening", "guide", "pay-out", "take-up", "closing"):
        start, end = shots[shot]
        count = end - start
        a, b = shift_frames(shot, count)
        read = lambda frame: ChainPath(command(shot, frame, count)).centers[1][1]
        cue(shot, f"{shot}-shift", round(a + .71 * (b - a)), "guide_y", read, "mesh",
            "链条接入相邻飞轮片")
        if shot == "closing":
            a, b = closing_return_frames(count)
            cue(shot, "closing-return", round(a + .71 * (b - a)), "guide_y", read, "return",
                "链条回到相邻的小飞轮片")
    for shot in ("rough-off", "rough-on"):
        start, end = shots[shot]
        touch = bump_frame(end - start)

        def lift(frame):
            t = max(0, frame - touch) / 30
            return .105 * sin(12 * t) * exp(-4 * t)

        cue(shot, f"{shot}-bump", touch + 1, "hop", lift, "vibration", "相同幅度的车轮颠簸")
    return sorted(cues, key=lambda event: event["start_frame"])


def main():
    speech = json.loads(SPEECH_MEASUREMENTS.read_text())
    split_path = HERE / "subtitle-timing.json"
    splits = json.loads(split_path.read_text()) if split_path.exists() else {}
    voice_id = load_profile()["id"]
    narration, directions, starts = [], [], {}
    cursor = 13
    gaps = {1: 9, 3: 13, 6: 8, 7: 3, 8: 5, 10: 14, 12: 6, 13: 10, 15: 5,
            16: 14, 17: 11, 19: 16, 21: 13, 22: 10, 24: 6, 25: 10}
    for index, spec in enumerate(segments(), 1):
        name, line = spec["segment_id"], spec["text"]
        item = speech[name]
        if line != item["text"]:
            raise ValueError(f"The measured take for {name} is out of date.")
        frames = ceil(item["samples"] / 1600)
        cue = dict(id=name, text=line, start_frame=cursor, deadline_frame=cursor + frames,
                   knowledge_ids=[name], subtitle_audio_sha256=item["sha256"])
        if name in splits:
            if splits[name]["audio_sha256"] != item["sha256"]:
                raise ValueError(f"The subtitle cut for {name} belongs to a different take.")
            cue["subtitles"] = splits[name]["parts"]
        starts[index] = cursor
        narration.append(cue)
        directions.append(dict(spec, story_purpose=line, voice_id=voice_id, pause_before_ms=0,
                               pause_after_ms=0, target_duration_ms=item["samples"] // 48,
                               selected_tts="cosyvoice3", review_required=True))
        cursor += frames + gaps.get(index, 4)

    line22 = narration[21]
    # If word alignment is available, reveal the repeated bump as the narration describes its effect.
    rough_replay = starts[22] + round((line22["deadline_frame"] - starts[22]) * .55)
    if parts := line22.get("subtitles"):
        rough_replay = starts[22] + round(parts[1]["offset_samples"] / 1600) - 3
    positions = [
        0, starts[2] - 4, starts[4] - 5, starts[7] - 4, starts[11] - 5, starts[13] - 3,
        starts[15] - 3, starts[17] - 3, starts[18] - 4, starts[20] - 5, starts[22] - 5,
        rough_replay, starts[23] - 4,
    ]
    end_frame = cursor + 35
    shots = dict(zip(CUTS, zip(positions, positions[1:] + [end_frame], strict=True), strict=True))
    for direction, row in zip(directions, narration, strict=True):
        direction["scene_id"] = next(name for name, (a, b) in shots.items() if a <= row["start_frame"] < b)

    scene = bound("scene.py")
    cuts, slots, actions, reviews = [], [], [], {}
    sounded = {"opening", "guide", "pay-out", "take-up", "rough-off", "rough-on", "closing"}
    for index, (name, (start, end)) in enumerate(shots.items()):
        count = end - start
        cut = dict(id=name, scene="scene.py", scene_shot=index, scene_inputs=INPUTS, frames=count,
                   mechanics={"evidence": "research.md"})
        slot = dict(id=name, start_frame=start, end_frame=end, source_start_frame=0)
        if name in LABELS:
            cut["labels"] = [[0, count / 30, LABELS[name]]]
        if name in sounded:
            slot["action_views"] = {name: 0}
            actions.append(dict(id=name, start_frame=start, end_frame=end, source_start_frame=0,
                                source=scene, start_state="本镜开始时的传动位置",
                                end_state="本镜结束时的传动位置", curve="逐帧求解",
                                constraints="保持节距、链长和导轮架的轴距"))
        review = dict(kind="core", relations={"chain_route": dict(
            channels=CHANNELS, events=reviewed_states(name))})
        words = "\n".join(row["text"] for row in narration if row["start_frame"] < end
                          and row["start_frame"] * 1600 + speech[row["id"]]["samples"] > start * 1600)
        reviews[shot_signature(HERE, dict(cut, source_start_frame=0), index, words)] = review
        cuts.append(cut)
        slots.append(slot)

    edit = dict(title=TITLE, output="rear-derailleur.mp4", composition="ffmpeg", shots=cuts,
                timeline="timeline.json", voice_direction="voice_direction.json", preview_step=3,
                ending_start_frame=shots["closing"][0], bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    timeline = dict(plan=dict(frame_count=end_frame, shots=slots, narration=narration, actions=actions),
                    creative=dict(phenomenon="链条绕上相邻的大飞轮片",
                                  question="链条长度没变，怎么绕上大飞轮？",
                                  decision="沿同一个传动机构观察两次换挡和链路的变化。",
                                  research=bound("research.md"), treatment=bound("treatment.md")),
                    speech_clock="measured", sounds=foley(shots))
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", timeline)
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=directions))
    claims = {key: dict(source=source, quote=quote, expectation=expectation)
              for key, (source, quote, expectation) in CLAIMS.items()}
    writejson(HERE / "mechanics-plan.json", dict(evidence=bound("research.md"), claims=claims,
                                               shots=reviews, verifier_sha256=filehash(HERE / "mechanics_review.py")))
    print(f"{end_frame / 30:.2f} s", [(key, a, b - a) for key, (a, b) in shots.items()])


if __name__ == "__main__":
    main()
