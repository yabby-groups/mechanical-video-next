"""Bind the seven observations to measured CosyVoice speech and shutoff events."""
import argparse
import json
from math import ceil, floor
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
TITLE = "油量表还没到满格，加油枪怎么就停了？"
HUSKY = "https://www.husky.com/wp-content/uploads/2020/07/pressure-act-int-nozzle.pdf"
LIMITS = "枪体、阀口和加注管使用定性教学剖视。动作放慢，气粒为路径示踪。"
SHOTS = (
    ("forecourt", "early", "枪嘴与加注口", "油箱主体液面很低时，枪嘴仍然突然停油。",
     [dict(fuel_level=[-2.911,-2.909], stream=[1,1]), dict(fuel_level=[-2.911,-2.909],closure=[.99,1])]),
    ("aperture", "air_entry", "银色枪嘴上的检测孔", "同一管端，大口出油，小孔补气。",
     [dict(blocked=[0,0],air_motion=[1,1])]),
    ("suction", "venturi", "窄口和蓝色感知气路", "流动的油为感知气路产生低压，小孔持续补气。",
     [dict(blocked=[0,0],air_motion=[1,1],diaphragm=[-.00002,.00002])]),
    ("occlusion", "trip", "小孔、低压腔和支点", "先遮住小孔，随后膜片移向低压侧，最后解锁支点。",
     [dict(blocked=[0,0],slide=[0,0]),dict(blocked=[1,1],diaphragm=[-.00002,.00002]),
      dict(blocked=[1,1],diaphragm=[.16,.18],slide=[0,0]),dict(slide=[.99,1])]),
    ("valve", "poppet", "黄铜阀芯与阀座", "脱扣后弹簧关闭主阀，直至阀芯落座。",
     [dict(slide=[1,1],gap=[.23,.232]),dict(gap=[.001,.21]),dict(gap=[-.00002,.00002])]),
    ("splash", "rebound", "低液面和管内回溅", "油箱主体液面仍低，管内回溅触及小孔并触发停油。",
     [dict(blocked=[0,0],fuel_level=[-2.911,-2.909],stream=[1,1]),
      dict(blocked=[1,1],liquid_at_port=[1,1]),dict(stream=[0,0],closure=[.99,1])]),
    ("pair", "comparison", "两支枪嘴的共同位置", "两种液面条件遮住同一高度的孔，出现相同的停油动作。",
     [dict(stream=[1,1]),dict(closure=[.99,1],stream=[0,0])]),
)
# Caption boundaries measured against the seven takes. The caption text
# follows the authored narration where the recognizer confuses homophones.
CAPTIONS = (
    [(0, "咔哒。"), (1.20, "油量表还没到满格，"), (3.02, "加油枪怎么就停了？")],
    [(0, "顺着这根弯管往前看。"), (1.70, "枪嘴下面藏着一个小孔。"),
     (3.78, "加油的时候，油从大口出去，"), (5.64, "这个小孔却在往里吸空气。")],
    [(0, "吸力从哪儿来？"), (1.68, "油流过枪里的窄口，"), (3.41, "带走旁边气道里的空气。"),
     (5.47, "只要枪嘴的小孔还露着，"), (7.53, "外面的空气就能顺着细管补进来。")],
    [(0, "油面涨到枪嘴，堵住小孔。"), (3.18, "补气断了，腔里压力降下去。"),
     (5.77, "外侧的空气把膜片推过去，"), (8.05, "小小的一下，松开了扳机的支点。")],
    [(0, "手还可以握着扳机，"), (1.89, "可支点一松，弹簧就把主阀压回去。"),
     (4.96, "刚才还在流的一大股油，"), (6.71, "就这样被一个小气孔叫停了。")],
    [(0, "再看一遍。这回油箱的液面还低，"), (3.45, "一股油在加注管里回溅，"),
     (5.46, "先盖住了同一个孔。"), (7.19, "空气一样补不进来，枪也会跳停。")],
    [(0, "站在油箱外面，我们想知道还剩多少空间。"), (3.42, "枪嘴能感到的，"),
     (4.77, "只有身边这口空气还进不进得来。"), (7.55, "两次咔哒，听起来一模一样。")],
)
TAILS = (8, 9, 9, 8, 10, 12, 27)
LABELS = {
    "aperture": (3.1, "枪嘴上的感知孔"),
    "suction": (1.6, "橙色 · 油流    蓝色 · 补气"),
    "occlusion": (3.4, "教学剖视 · 动作放慢"),
    "valve": (0.0, "主阀与阀座"),
    "splash": (2.4, "低液面 · 管内回溅"),
    "pair": (0.0, "左 · 液面涨到枪嘴    右 · 管内回溅"),
}
# Fractions at which the main valve starts to travel in scene.set_motion.
CLICKS = {0: .058 + .025, 4: .25, 5: .62 + .025, 6: .79 + .025}


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def assemble(audition, selection):
    lines = (HERE / "narration.txt").read_text().splitlines()
    if lines != [row["text"] for row in audition["plan"]["narration"]]:
        raise ValueError("The audition must use the complete narration")
    voice_rows = audition["voice_direction"]["segments"]
    plan = dict(shots=[], actions=[], narration=[])
    cuts, discoveries, beats, sounds = [], [], [], []
    pacing, geometry, claims = {}, {}, {}
    cursor = 0
    for index, (shot, relation, target, finding, windows) in enumerate(SHOTS):
        voice = voice_rows[index]
        line = lines[index]
        span = audition["speech"][index]
        start = cursor + (1 if index == 0 else 3)
        deadline = start + ceil((span["end_sample"] - span["start_sample"]) / 1600) + 3
        end = deadline + TAILS[index]
        count = end - cursor
        plan["shots"].append(dict(id=shot, start_frame=cursor, end_frame=end,
                                  source_start_frame=0, action_views={shot: 0}))
        plan["actions"].append(dict(id=shot, start_frame=cursor, end_frame=end, source_start_frame=0,
                                    source=bind("scene.py"), start_state=target, end_state=finding,
                                    curve="观察同一位置上的连续变化。", constraints=LIMITS))
        plan["narration"].append(dict(id=voice["segment_id"], text=line, start_frame=start,
                                      deadline_frame=deadline, knowledge_ids=[shot], subtitles=[
                                          dict(text=value,offset_samples=round(t*48000))
                                          for t,value in CAPTIONS[index]]))
        cut = dict(id=shot, scene="scene.py", scene_shot=index, frames=count,
                   scene_inputs=["../../blender/cinematic.py", "mechanics_review.py"],
                   mechanics=dict(evidence="research.md"))
        if shot in LABELS:
            t, label = LABELS[shot]
            cut["labels"] = [[t, count/30, label]]
        cuts.append(cut)
        channels = sorted({channel for window in windows for channel in window} |
                          ({"trip_sound"} if index in CLICKS else set()))
        geometry[shot_signature(HERE, dict(cut, source_start_frame=0), index, line)] = dict(
            kind="core", relations={relation: dict(channels=channels, events=[
                dict(ranges=window, hold_frames=2) for window in windows])})
        claims[relation] = dict(source=HUSKY, quote=finding, expectation=finding)
        discoveries.append(dict(id=shot, discovery=finding, relevance=target, limitations=LIMITS,
                                evidence=[dict(bind("research.md"), source=HUSKY, position="画面核实记录")]))
        pacing[shot] = dict(watch_task=target, camera_reason="用同一枪嘴和管路方向保持位置参照。",
                            mechanical_event=finding, exit_condition="动作或对照清晰后切镜。",
                            observation=[], events=[], increments=[
                                dict(id=f"{shot}-discovery", knowledge_id=shot, discovery=finding,
                                     evidence="research.md", frames=[cursor+2,end-2],
                                     visual=dict(target=target,action=finding,payoff=finding))])
        beats.append(dict(story_purpose=finding,
                          segments=[dict(segment_id=voice["segment_id"],emotion=voice["emotion"])]))
        if index in CLICKS:
            click = cursor + floor(CLICKS[index]*(count-1)) + 1
            sounds.append(dict(action_id=shot, kind="latch", event="阀开始关闭",
                               start_frame=click, end_frame=click+3, witness=dict(
                                   channel=f"review.{relation}.trip_sound",
                                   previous_range=[0,0],range=[1,1])))
        cursor = end
    plan["frame_count"] = cursor
    direction = plan_direction(plan, beats, load_profile(), "cosyvoice3", source_root=HERE)
    for row, voice in zip(direction["segments"],voice_rows,strict=True):
        for name in ("emotion","emotion_intensity","delivery_style","speaking_rate","emphasis_words",
                     "take","selected_tts","tts_parameters","engine_controls"):
            if name in voice:
                row[name] = voice[name]
    writejson(HERE/"voice_direction.json", direction)
    decision = selection["decision"]
    creative = dict(
        question=TITLE, phenomenon="油箱仍有空间，自动加油枪已经停油。",
        decision="先找油路旁的补气孔，让观众沿空气到主阀，再在同高度并置液面上涨和局部回溅。",
        research=bind("research.md"), treatment=bind("treatment.md"), discoveries=discoveries,
        topic_selection=selection, selection_domain=dict(primary="汽车交通",basis="加油经历连接流体与反馈设计",
            intended_audience="遇到过自动跳枪、好奇身边设备如何感知的观众"),
        operations=dict(observations=[dict(source=selection["account_evidence"],
            location="decision.operating_goal", finding=decision["operating_goal"]["core_audience_evidence"],
            implication="沿同一看得见的参照解释隐藏路径。")], uncertainty=decision["uncertainty"],
            hypothesis=decision["growth_hypothesis"],verification=decision["verification"],
            shot_ids=["forecourt","aperture","splash","pair"]))
    writejson(HERE/"timeline.json",dict(plan=plan,creative=creative,pacing=pacing,sounds=sounds))
    writejson(HERE/"edit.json",dict(title=TITLE,output="油量表还没到满格，加油枪怎么就停了.mp4",
        visual_pipeline=1,composition="ffmpeg",bgm="assets/audio/bgm/君哥拆机器-V7.wav",
        timeline="timeline.json",voice_direction="voice_direction.json",preview_step=4,shots=cuts))
    writejson(HERE/"mechanics-plan.json",dict(evidence=bind("research.md"),
        verifier_sha256=filehash(HERE/"mechanics_review.py"),claims=claims,shots=geometry))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audition",type=Path)
    parser.add_argument("selection",type=Path)
    args = parser.parse_args()
    selection = json.loads(args.selection.read_text())["episode_topic_selection"]
    selection["account_evidence"] = bind("account-evidence.json")
    assemble(json.loads(args.audition.read_text()), selection)
