"""Build the picture clock from the selected CosyVoice takes."""

import json
from math import ceil
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import ROOT, filehash, writejson

from measure import OUTPUT, segments
from motion import AFTERDRIP_SHOT_FRAMES, SHOTS, drip_state, pour_rate, spray_drop

HERE = Path(__file__).resolve().parent
INPUTS = ["model.py", "motion.py", "mechanics_review.py", "../../blender/cinematic.py"]
TITLE = "没有电动水泵，咖啡机怎么把水送到上面？"
HAMMACK = "https://www.youtube.com/watch?v=4j4Q_YBRJEI"
IFIXIT = "https://www.ifixit.com/Guide/Mr.+Coffee+BVMC-SJX33GT+Valve+Replacement/40933"
DATE = "2026-12-17T15:10:00+08:00"
CLAIMS = {
    "fill": (IFIXIT, "同型号的加热管和保温盘位于底座",
             "从水箱向低处加热段补水"),
    "lift": (HAMMACK, "蒸汽在加热管内形成，膨胀推挤前侧液水",
             "气液界面前有有限长度的液态水并随演示上升"),
    "valve": (IFIXIT, "同型号拆解显示止回阀装在一根红色软管内部",
              "用几何状态标记和入口水段表示补水与阻断"),
    "gravity": (HAMMACK, "喷头停水时粉床与滤纸仍可排出先前进入的液水",
                "落点低于滤杯，停喷后仍出现可见的咖啡液滴"),
}
RELATIONS = {
    "pour": "fill", "first-spray": "gravity", "rise": "lift", "feed": "fill",
    "boil": "lift", "fork": "lift", "valve": "valve", "repeat": "lift",
    "filter": "gravity", "afterdrip": "gravity",
}
STATES = {
    "pour": [{"pouring": [1, 1]}],
    "first-spray": [{"spray": [1, 1]}, {"spray": [0, 0]}],
    "rise": [{"rise_tip": [.3, 1.4], "vapour": [1, 1]},
             {"rise_tip": [1.9, 2.93], "vapour": [1, 1]}, {"spray": [1, 1]}],
    "feed": [{"feed_tip": [.9, 2.]}, {"feed_tip": [.31, .46]}],
    "boil": [{"vapour": [0, 0]}, {"vapour": [1, 1]}],
    "fork": [{"vapour": [1, 1]}],
    "valve": [{"valve_closed": [0, 0], "valve_flow": [1, 1]},
              {"valve_closed": [1, 1], "valve_flow": [0, 0]}],
    "repeat": [{"spray": [1, 1]}, {"spray": [0, 0]}, {"spray": [1, 1]}],
    "filter": [{"spray": [1, 1]}, {"dripping": [1, 1]}],
    "afterdrip": [{"spray": [1, 1]}, {"spray": [0, 0], "dripping": [1, 1]}],
}
REFERENCE = {
    "whole-and-tube": (92, 99, "透明竖管和整机保留在同一景别",
                       "能把水段经过的刻度对应到滤杯和底座", ("rise", "repeat")),
    "height-marks": (114, 120, "局部特写保留固定标记和管路方向",
                     "能读出阀的运动与两根管的相对位置", ("valve",)),
}


def bound(name):
    return dict(path=name, sha256=filehash(HERE / name))


def reference_learning():
    evidence = dict(path=str((HERE / "reference-observations.md").relative_to(ROOT)),
                    sha256=filehash(HERE / "reference-observations.md"))
    techniques, principles, mapping = [], [], []
    for key, (start, end, method, effect, names) in REFERENCE.items():
        techniques.append(dict(id=key, source_range=[start, end], visual_method=method,
                               use_condition="隐藏在同一台设备内的运动",
                               viewer_effect=effect, implementation=method))
        row = dict(reference_id="hammack-coffee", technique_id=key,
                   production_requirement=method, expected_observable_effect=effect)
        principles.append(dict(row, principle="保留可追踪的空间参照", scene_ids=list(names)))
        mapping.append(dict(row, shot_ids=list(names)))
    candidate = dict(id="hammack-coffee", url=HAMMACK, observed_at=DATE,
                     viewing=dict(status="PARTIAL_VIDEO_VIEWED", time_ranges=[[92, 99], [114, 120]],
                                  evidence=[evidence], limitation="实际播放分段取图，未听审"),
                     observations=[row["visual_method"] for row in techniques],
                     transfer_rationale="沿原创建模的水路显示水团位移和入口阀开闭",
                     techniques=techniques)
    writejson(HERE / "reference-analysis.json",
              dict(observed_at=DATE, candidates=[candidate], selected_ids=[candidate["id"]]))
    writejson(HERE / "reference-treatment.json",
              dict(scenes=[dict(id=name) for name in SHOTS], reference_principles=principles))
    return dict(analysis=bound("reference-analysis.json"), treatment=bound("reference-treatment.json"),
                reference_principles=mapping)


def sound_cues(shots):
    cues = []
    samples = ROOT / "work/drip-coffee-bubble-pump/foley"
    for shot, (start, end) in shots.items():
        if shot not in RELATIONS:
            continue
        count = end - start

        def visibility(key, frame):
            seconds = frame / 30
            if key == "pouring":
                return pour_rate(seconds, count / 30) > .003
            if key == "drip_contact":
                return any(drip_state(shot, seconds, count / 30, i)[2] for i in range(3))
            return any(spray_drop(shot, seconds, count / 30, i)[1] for i in range(9))

        effects = {
            "pour": [("pouring", "pour", "冷水落进水箱", 80)],
            "first-spray": [("spray", "spray", "第一股水打到粉面", 20)],
            "rise": [("spray", "spray", "水段到达喷头", 20)],
            "repeat": [("spray", "spray", "下一阵喷头出水", 17)],
            "afterdrip": [("drip_contact", "drip", "停喷后滤液落入壶里", 7)],
        }.get(shot, [])
        for channel, sample, event, length in effects:
            frames = [f for f in range(1, count) if visibility(channel, f) and not visibility(channel, f-1)]
            if shot == "afterdrip":
                frames = [f for f in frames if 2.0 < f / 30 < 5.0][:2]
            path = samples / f"{sample}.wav"
            for seq, frame in enumerate(frames, 1):
                cues.append(dict(id=f"{shot}-{channel}-{seq}", action_id=shot,
                                 kind="contact", event=event, start_frame=start + frame,
                                 end_frame=min(end, start + frame + length),
                                 sample=dict(path=str(path.relative_to(ROOT)), sha256=filehash(path)),
                                 witness=dict(channel=f"review.{RELATIONS[shot]}.{channel}",
                                              previous_range=[0, 0], range=[1, 1])))
    return cues


def main():
    speech = json.loads(OUTPUT.read_text())
    splits = json.loads((HERE / "subtitle-timing.json").read_text())
    narration, directions, starts = [], [], {}
    cursor = 11
    voice_id = load_profile()["id"]
    for index, spec in enumerate(segments(), 1):
        line, name = spec["text"], spec["segment_id"]
        item = speech[name]
        if item["text"] != line:
            raise ValueError(f"Voice take changed for {name}")
        count = ceil(item["samples"] / 1600)
        starts[index] = cursor
        narration.append(dict(id=name, text=line, start_frame=cursor, deadline_frame=cursor+count,
                              knowledge_ids=[name], subtitle_audio_sha256=item["sha256"]))
        if name in splits:
            if splits[name]["sha256"] != item["sha256"]:
                raise ValueError(f"Subtitle timing belongs to a different take for {name}")
            narration[-1]["subtitles"] = splits[name]["parts"]
        directions.append(dict(spec, story_purpose=line, voice_id=voice_id, pause_before_ms=0,
                               pause_after_ms=0, target_duration_ms=round(item["samples"]/48),
                               selected_tts="cosyvoice3", review_required=True))
        cursor += count + (9 if index in (3, 8, 14, 19, 25) else 3)
    # Let the water start rising before the first question finishes.
    positions = [("pour", 0), ("first-spray", 151), ("rise", 247), ("feed", starts[4]-4),
                 ("boil", starts[6]-5), ("fork", starts[9]-3), ("valve", starts[11]-4),
                 ("repeat", starts[15]-6), ("filter", starts[20]-6),
                 ("afterdrip", starts[23]-15), ("answer", starts[25]-4)]
    end_frame = cursor + 31
    shots = {name: (start, end) for (name, start), (_, end)
             in zip(positions, positions[1:] + [("", end_frame)], strict=True)}
    cuts, slots, actions, reviews = [], [], [], {}
    for name, (start, end) in shots.items():
        count = end - start
        index = SHOTS.index(name)
        cut = dict(id=name, scene="scene.py", scene_shot=index, scene_inputs=INPUTS, frames=count)
        slot = dict(id=name, scene_id=name, start_frame=start, end_frame=end, source_start_frame=0)
        if name not in ("pour", "answer"):
            label = {
                "first-spray": "加热后 · 原理示意",
                "rise": "原理示意 · 回看上升水段",
                "valve": "止回阀 · 通断示意",
            }.get(name, "原理示意")
            cut["labels"] = [[0, count/30, label]]
        if name == "afterdrip" and count != AFTERDRIP_SHOT_FRAMES:
            raise ValueError("Align the final drip clock to the afterdrip shot duration")
        if relation := RELATIONS.get(name):
            cut["mechanics"] = {"evidence": "research.md"}
            slot["action_views"] = {name: 0}
            actions.append(dict(id=name, start_frame=start, end_frame=end, source_start_frame=0,
                                source=bound("scene.py"), start_state="本镜起点的水路状态",
                                end_state=CLAIMS[relation][2], curve="按定性水路逐帧求值",
                                constraints="示意用的时间、几何和阀位范围见 research.md"))
            events = [dict(ranges=ranges, hold_frames=1) for ranges in STATES[name]]
            channels = sorted({key for event in STATES[name] for key in event}
                              | ({"dripping", "drip_contact"} if name == "afterdrip" else set()))
            review = dict(kind="core", relations={relation: dict(channels=channels, events=events)})
        else:
            review = dict(kind="exterior", basis="使用情境与整机剪影")
        words = "\n".join(row["text"] for row in narration if row["start_frame"] < end
                          and row["start_frame"]*1600 + speech[row["id"]]["samples"] > start*1600)
        reviews[shot_signature(HERE, dict(cut, source_start_frame=0), index, words)] = review
        cuts.append(cut)
        slots.append(slot)
    for direction, row in zip(directions, narration, strict=True):
        direction["scene_id"] = next(name for name, (a, b) in shots.items()
                                     if a <= row["start_frame"] < b)
    edit = dict(title=TITLE, output="drip-coffee-bubble-pump-revision-1.mp4",
                composition="ffmpeg", shots=cuts, preview_step=3, timeline="timeline.json",
                voice_direction="voice_direction.json", ending_start_frame=shots["answer"][0],
                bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    timeline = dict(plan=dict(frame_count=end_frame, shots=slots, narration=narration, actions=actions),
                    creative=dict(phenomenon="底座里的液态水间歇上升到滤杯上方",
                                  question=TITLE, decision="跟一段水上升，看开阀和关阀，再对照重力滴滤",
                                  research=bound("research.md"), treatment=bound("treatment.md")),
                    speech_clock="measured", sounds=sound_cues(shots),
                    reference_learning=reference_learning())
    claims = {key: dict(source=source, quote=quote, expectation=expectation)
              for key, (source, quote, expectation) in CLAIMS.items()}
    writejson(HERE / "edit.json", edit)
    writejson(HERE / "timeline.json", timeline)
    writejson(HERE / "voice_direction.json", dict(schema_version=1, script_feedback=[], segments=directions))
    writejson(HERE / "mechanics-plan.json", dict(evidence=bound("research.md"), claims=claims,
              shots=reviews, verifier_sha256=filehash(HERE / "mechanics_review.py")))
    print(f"{end_frame / 30:.2f} s", [(key, a/30, b/30) for key, (a, b) in shots.items()])


if __name__ == "__main__":
    main()
