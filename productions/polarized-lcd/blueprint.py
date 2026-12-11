"""Assemble the episode from measured CosyVoice audition durations."""
import argparse
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = "偏光墨镜一转，屏幕上的字去哪了？"
OPENSTAX = "https://openstax.org/books/university-physics-volume-3/pages/1-7-polarization"
LCD = "https://www.explainthatstuff.com/lcdtv.html"
SHOTS = (
    ("bench", "instrument", "仪表读数与转动的墨镜", "只转镜片，读数先暗后亮。"),
    ("field", "field", "白色传播轴和蓝色局部电场", "蓝箭头横向来回，白箭头指向传播方向。"),
    ("layers", "layers", "LCD 与镜片的两个方向", "拆开屏幕后，从前偏光片追到镜片。"),
    ("projection", "projection", "电场、投影垂线和亮度", "转动透光轴，金色投影缩短并归零。"),
    ("water", "water", "反光压着水下石头", "减弱反光后可以辨认同一片水底。"),
    ("return", "instrument", "从抬镜见暗到读数清楚", "镜片回转，原读数恢复。"),
)
CLAIMS = {
    "instrument": (OPENSTAX, "平行最大，垂直理想为零"),
    "field": (OPENSTAX, "蓝色波形画电场值的空间分布，光传播轴单独画出"),
    "layers": (LCD, "将背光、后偏光片、液晶层和前偏光片按顺序画出"),
    "projection": (OPENSTAX, "分析器后电场振幅是沿透光轴的投影"),
    "water": (OPENSTAX, "竖直透光轴抑制其中的水平分量"),
}
LIMITS = "理想线偏振及教学示意。画面中的仪表和水面反光为原创重建。"


def binding(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(line, samples):
    clauses = re.findall(r"[^，。？！、]+[，。？！、]?", line)
    pieces = []
    for clause in clauses:
        if pieces and len(pieces[-1] + clause) <= 20:
            pieces[-1] += clause
        else:
            pieces.append(clause)
    offset = 0
    result = []
    for piece in pieces:
        result.append(dict(text=piece, offset_samples=round(samples * offset / len(line))))
        offset += len(piece)
    return result


def coverage(shot, relation):
    events = {
        "bench": [dict(relative_light=[.999, 1.001]), dict(relative_light=[0, .002]),
                  dict(relative_light=[.999, 1.001])],
        "field": [dict(field_z=[-1.201, -.9]), dict(field_z=[.9, 1.201])],
        "layers": [dict(layer_span=[.629, .632]), dict(layer_span=[1.438, 1.442])],
        "projection": [dict(projected=[1.597, 1.602], relative_light=[.998, 1.002]),
                       dict(projected=[1.11, 1.15], relative_light=[.48, .52]),
                       dict(projected=[0, .023], relative_light=[0, .002])],
        "water": [dict(glare=[3.90, 3.94]), dict(glare=[.119, .121])],
        "return": [dict(relative_light=[0, .002]), dict(relative_light=[.999, 1.001])],
    }[shot]
    channels = sorted({key for event in events for key in event})
    return dict(kind="core", relations={relation: dict(
        channels=channels, events=[dict(ranges=event, hold_frames=3) for event in events])})


def assemble(audition, selection):
    samples = {row["id"]: row["end_sample"] - row["start_sample"] for row in audition["speech"]}
    voices = {row["segment_id"]: row for row in audition["voice_direction"]["segments"]}
    lines = (HERE / "narration.txt").read_text().splitlines()
    if lines != [row["text"] for row in audition["plan"]["narration"]]:
        raise ValueError("Regenerate the measured audition for the current narration")
    research = binding("research.md")
    plan = dict(shots=[], actions=[], narration=[])
    cuts, pacing, discoveries, beats, bindings = [], {}, [], [], {}
    cursor = 0
    for index, (shot, relation, target, finding) in enumerate(SHOTS):
        line = lines[index]
        segment = f"part-{index + 1}"
        start = cursor + (3 if index == 0 else 4)
        voice = voices[segment]
        pauses = (voice["pause_before_ms"] + voice["pause_after_ms"]) * 48
        deadline = start + ceil((samples[segment] + pauses) / 1600) + 2
        end = deadline + (22 if shot == "return" else 6)
        count = end - cursor
        plan["narration"].append(dict(id=segment, text=line, start_frame=start, deadline_frame=deadline,
                                       knowledge_ids=[shot], subtitles=captions(line, samples[segment])))
        span = dict(id=shot, start_frame=cursor, end_frame=end, source_start_frame=0)
        cut = dict(id=shot, scene="scene.py", scene_shot=index, frames=count,
                   scene_inputs=["../../blender/cinematic.py"])
        if relation:
            span["action_views"] = {shot: 0}
            plan["actions"].append(dict(span, source=binding("scene.py"), start_state=target,
                end_state=finding, curve="动画按镜头时钟连续推进，保留结果。",
                constraints=LIMITS))
            cut["mechanics"] = dict(evidence="research.md")
        plan["shots"].append(span)
        cuts.append(cut)
        beats.append(dict(story_purpose=finding, segments=[
            dict(segment_id=segment, emotion=voices[segment]["emotion"])]))
        discoveries.append(dict(id=shot, discovery=finding, relevance=target, limitations=LIMITS,
                                evidence=[dict(research, source=CLAIMS.get(relation, (OPENSTAX,))[0],
                                               position="技术研究和教学简化")]))
        pacing[shot] = dict(watch_task=target, camera_reason="保持正在比较的方向与读数在同一观察范围。",
            mechanical_event=finding, exit_condition="保留变化后的状态。",
            observation=[], events=[], increments=[dict(id=f"{shot}-proof", knowledge_id=shot,
            discovery=finding, evidence="research.md", frames=[cursor+8,end-3],
            visual=dict(target=target, action=finding, payoff=finding))])
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), index, line)
        bindings[signature] = coverage(shot, relation)
        cursor = end
    plan["frame_count"] = cursor
    direction = plan_direction(plan, beats, load_profile(), "cosyvoice3", source_root=HERE)
    direction["segments"] = [
        dict(voices[row["segment_id"]], scene_id=row["scene_id"],
             target_duration_ms=row["target_duration_ms"])
        for row in direction["segments"]
    ]
    writejson(HERE / "voice_direction.json", direction)
    decision = selection["decision"]
    creative = dict(question=TITLE, phenomenon="同一块液晶屏在墨镜转动时变暗。",
        decision="先让同一个仪表变暗并恢复，追出两条轴，再回到眼镜在水边和仪表前的用途。",
        research=research, treatment=binding("treatment.md"), discoveries=discoveries,
        topic_selection=selection,
        selection_domain=dict(primary="数码设备", basis="按常见透射 LCD 仪表追偏振光。",
                              intended_audience="戴墨镜时遇过手机或仪表变暗的观众"),
        operations=dict(observations=[dict(source=selection["account_evidence"],
            location="decision.operating_goal", finding=decision["operating_goal"]["core_audience_evidence"],
            implication="把可自行观察的转镜现象和水面用途放在同一副眼镜上。")],
            uncertainty=decision["uncertainty"], hypothesis=decision["growth_hypothesis"],
            verification=decision["verification"], shot_ids=["bench", "projection", "water", "return"]))
    writejson(HERE / "timeline.json", dict(plan=plan, creative=creative, pacing=pacing, sounds=[]))
    writejson(HERE / "edit.json", dict(title=TITLE, output="偏光墨镜一转，屏幕上的字去哪了.mp4",
        visual_pipeline=1, composition="ffmpeg", bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json", voice_direction="voice_direction.json", preview_step=4,
        ending_start_frame=plan["shots"][-1]["start_frame"], shots=cuts))
    writejson(HERE / "mechanics-plan.json", dict(evidence=research,
        verifier_sha256=filehash(HERE / "mechanics_review.py"),
        claims={key: dict(source=source, quote=quote, expectation=quote)
                for key, (source, quote) in CLAIMS.items()}, shots=bindings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audition", type=Path)
    parser.add_argument("selection", type=Path)
    args = parser.parse_args()
    receipt = json.loads(args.selection.read_text())["episode_topic_selection"]
    receipt["account_evidence"] = binding("account-evidence.json")
    assemble(json.loads(args.audition.read_text()), receipt)
