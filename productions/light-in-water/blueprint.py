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
TITLE = "关掉这股水，光会照到哪里？"
SHOTS = (
    ("lab", "lab", "同一光源的两个接收位置", "关水后，光点由接水盘换到挡板。"),
    ("interface", "interface", "水和空气的分界", "一部分光反射，另一部分折向水面。"),
    ("critical", "interface", "垂直水面的虚线与两道光", "入射角连续增大，超过临界角后只有反射光。"),
    ("path", "path", "弯水柱上下边界", "光线两次在水空气界面改变方向。"),
    ("fiber", None, "外护套、包层和露出的芯", "缓推逐层指向两个折射率不同的玻璃区域。"),
    ("bend", "bend", "同样的入射方向和两种弯曲", "代表光线留在缓弯纤芯，越出急弯纤芯。"),
    ("return", "lab", "挡板与接水盘", "再开水后，接水处变亮。"),
)
PHYSICS = "https://www.physicsclassroom.com/class/refrn/Lesson-3/Total-Internal-Reflection"
OPENSTAX = "https://openstax.org/books/college-physics-2e/pages/25-4-total-internal-reflection"
FOA = "https://www.thefoa.org/tech/ref/basic/fiber.html"
CLAIMS = {
    "lab": (PHYSICS, "同一光源在有水和无水状态下照亮不同的接收位置"),
    "interface": (OPENSTAX, "折射光贴近界面之后，在入射角超过临界角时消失"),
    "path": (PHYSICS, "代表光线在连续水空气界面两次反射"),
    "bend": (FOA, "代表光线在缓弯仍满足全反射条件，在急弯进入包层"),
}
LIMITS = "教学几何光路。水柱、折射率和弯曲半径只对应片内示意。"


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
    if relation is None:
        return dict(kind="auxiliary", basis="静态剥层示意。不存在配合件和机械运动。")
    channels, events = {
        "lab": (["water", "card", "tray"], [
            dict(water=[.998, 1], card=[0, 0], tray=[1, 1]),
            dict(water=[0, .002], card=[1, 1], tray=[0, 0]),
        ]),
        "interface": (["incidence", "transmitted"], [dict(transmitted=[1, 1])]),
        "critical": (["incidence", "transmitted"], [
            dict(transmitted=[1, 1]), dict(transmitted=[0, 0]),
        ]),
        "path": (["ray0", "ray1", "ray2"], [
            dict(ray0=[0, .002], ray1=[0, .002], ray2=[0, .002]),
            dict(ray0=[.998, 1], ray1=[.998, 1], ray2=[.998, 1]),
        ]),
        "bend": (["gentle", "tight", "escaped"], [
            dict(gentle=[82.9, 83.1], tight=[73.9, 74.2], escaped=[.998, 1]),
        ]),
    }.get("lab" if shot == "return" else shot)
    if shot == "return":
        events.reverse()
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
        deadline = start + ceil(samples[segment] / 1600) + 4
        end = deadline + (23 if shot == "return" else 6)
        count = end - cursor
        plan["narration"].append(dict(id=segment, text=line, start_frame=start, deadline_frame=deadline,
                                       knowledge_ids=[shot], subtitles=captions(line, samples[segment])))
        span = dict(id=shot, start_frame=cursor, end_frame=end, source_start_frame=0)
        cut = dict(id=shot, scene="scene.py", scene_shot=index, frames=count,
                   scene_inputs=["optics.py", "../../blender/cinematic.py"])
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
                                evidence=[dict(research, source=CLAIMS.get(relation, (FOA,))[0],
                                               position="技术研究和教学简化")]))
        pacing[shot] = dict(watch_task=target, camera_reason="保留界面、光路和接收位置的对应关系。",
            mechanical_event=finding, exit_condition="保留变化后的状态。",
            observation=[], events=[], increments=[dict(id=f"{shot}-proof", knowledge_id=shot,
            discovery=finding, evidence="research.md", frames=[cursor+8,end-3],
            visual=dict(target=target, action=finding, payoff=finding))])
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), index, line)
        bindings[signature] = coverage(shot, relation)
        cursor = end
    plan["frame_count"] = cursor
    direction = plan_direction(plan, beats, load_profile(), "cosyvoice3", source_root=HERE)
    for row in direction["segments"]:
        previous = voices[row["segment_id"]]
        for field in ("emotion", "delivery", "speed", "selected_tts", "tts_parameters", "engine_controls"):
            if field in previous:
                row[field] = previous[field]
    writejson(HERE / "voice_direction.json", direction)
    decision = selection["decision"]
    creative = dict(question=TITLE, phenomenon="弯水柱中的光从水落下的位置出来。",
        decision="用同一光源的两个接收位置提出问题，沿界面追光，再比较光纤缓弯和急弯。",
        research=research, treatment=binding("treatment.md"), discoveries=discoveries,
        topic_selection=selection,
        selection_domain=dict(primary="数码设备", basis="水柱导光连接通信用光纤。",
                              intended_audience="见过水流、用过光纤网络的普通观众"),
        operations=dict(observations=[dict(source=selection["account_evidence"],
            location="decision.operating_goal", finding=decision["operating_goal"]["core_audience_evidence"],
            implication="把容易转述的水开关实验与光纤使用限制放进同一个问题。")],
            uncertainty=decision["uncertainty"], hypothesis=decision["growth_hypothesis"],
            verification=decision["verification"], shot_ids=["lab", "path", "bend", "return"]))
    writejson(HERE / "timeline.json", dict(plan=plan, creative=creative, pacing=pacing, sounds=[]))
    writejson(HERE / "edit.json", dict(title=TITLE, output="关掉这股水，光会照到哪里.mp4",
        visual_pipeline=1, composition="ffmpeg", bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json", voice_direction="voice_direction.json", preview_step=4, shots=cuts))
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
