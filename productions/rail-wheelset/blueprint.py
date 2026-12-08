"""Build the formal episode inputs using actual CosyVoice sentence durations."""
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
ROOT = HERE.parents[1]
VOICE = ROOT / 'work/rail-wheelset/voice/audition/timeline.json'
def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def captions(line, samples):
    pieces = re.findall(r'[^，。？！、]{1,15}[，。？！、]?', line)
    offset = 0
    result = []
    for piece in pieces:
        result.append(dict(text=piece, offset_samples=round(samples * offset / len(line))))
        offset += len(piece)
    return result


def prepare_audition():
    plan = dict(shots=[], actions=[], narration=[])
    beats = []
    cursor = 0
    for index, line in enumerate((HERE/'narration.txt').read_text().splitlines(), 1):
        segment = f'part-{index}'
        end = cursor + len(line)*13 + 60
        plan['shots'].append(dict(id=segment, start_frame=cursor, end_frame=end, source_start_frame=0))
        plan['narration'].append(dict(id=segment, text=line, start_frame=cursor, deadline_frame=end,
                                     knowledge_ids=[segment], subtitles=captions(line, 3300*len(line))))
        delivery = dict(segment_id=segment, emotion='curious' if index == 1 else 'explanatory')
        beats.append(dict(story_purpose=line, segments=[delivery]))
        cursor = end
    plan['frame_count'] = cursor
    work = VOICE.parents[1]
    work.mkdir(parents=True, exist_ok=True)
    writejson(work/'plan.json', plan)
    writejson(work/'direction.json', plan_direction(plan, beats, load_profile(), 'cosyvoice3', source_root=HERE))


TITLE = "火车过弯，两个车轮为什么能走不同的距离？"
REFERENCE = "https://www.youtube.com/watch?v=XzgryPhtc1Y"
SHOTS = (
    ("train", "沿弯轨行驶的客车和车底", "外轨与内轨绕同一弯心，真实场景下先看见整车。", "轨道和车身 · 教学重建"),
    ("flat", "平踏面轮对与暖冷两条钢轨", "标记同步转动，外轨的弧长大于内轨。", "橙色外轨 · 蓝色内轨"),
    ("profile", "车轮踏面上的两个色环", "两个色环随同一轮转动，靠轮缘的滚动圆更大。", "锥度放大 · 踏面上的两个圆"),
    ("shift", "同轴双轮、轨面色带和轮缘", "轮对向外轨偏移，在两边轨道上的踏面位置相反地变化。", "同一轮对向外侧偏移"),
    ("distance", "两段由左向右增长的色带", "同一转角下，较大的滚动半径展开得更长。", "同一转角 · 滚过的距离"),
    ("tight", "紧弯、两轨及轮缘", "画出更急的弯，说明可用横移范围的限制。", "紧弯 · 滚动半径差有上限"),
    ("return", "轮对沿彩色轨道通过弯道", "两轮相同转角，接触位置朝不同的滚动圆移动。", "同转角 · 两种滚动距离"),
)


def assemble(selection):
    audition = json.loads(VOICE.read_text())
    samples = {row["id"]: row["end_sample"]-row["start_sample"] for row in audition["speech"]}
    original = audition["plan"]["narration"]
    voices = {row["segment_id"]: row for row in audition["voice_direction"]["segments"]}
    research = bind("research.md")
    plan = dict(shots=[], actions=[], narration=[])
    cuts, clock, pacing, discoveries, beats, bindings = [], {}, {}, [], [], {}
    cursor = 0
    lead = 144
    for index, (sid,target,finding,label) in enumerate(SHOTS):
        row = original[index]
        segment, line = row["id"], row["text"]
        start = cursor + (lead+4 if index == 1 else 4)
        deadline = start+ceil(samples[segment]/1600)+4
        end = deadline+(25 if sid=="return" else 7)
        if index == 0:
            end = lead
        count = end-cursor
        action_seconds = min(count/30-1.0,(3.9,5.8,3.8,5.35,6.1,5.2,6.0)[index])
        clock[str(index)] = dict(id=sid,action_seconds=action_seconds)
        plan["narration"].append(dict(id=segment,text=line,start_frame=start,deadline_frame=deadline,
                                       knowledge_ids=[sid],subtitles=captions(line,samples[segment])))
        plan["shots"].append(dict(id=sid,start_frame=cursor,end_frame=end,source_start_frame=0,
                                   action_views={sid:0}))
        plan["actions"].append(dict(id=sid,start_frame=cursor,end_frame=end,source_start_frame=0,
          source=bind("scene.py"),start_state=target,end_state=finding,
          curve="动作按同一运动参数连续推进，保留结果。",
          constraints="轮和轴刚接。转角、路径和滚动半径对应教学几何。"))
        cut = dict(id=sid,scene="scene.py",scene_shot=index,frames=count,
                   scene_inputs=["visual-clock.json","../../blender/cinematic.py"],
                   mechanics=dict(evidence="research.md"),
                   labels=[[.18,count/30-.16,label]])
        cuts.append(cut)
        beats.append(dict(story_purpose=line,segments=[dict(segment_id=segment,emotion=voices[segment]["emotion"])]))
        discoveries.append(dict(id=sid,discovery=finding,relevance=target,
          limitations="通用教学几何，宽度、锥度和曲率均为定性放大。",
          evidence=[dict(research, source=REFERENCE,position="研究与推导。参考 02:44–03:38")]))
        pacing[sid]=dict(watch_task=target,camera_reason=target,mechanical_event=finding,
           exit_condition="保留终态可读后切换。",observation=[],events=[],
           increments=[dict(id=sid+"-proof",knowledge_id=sid,discovery=finding,
              evidence="research.md",frames=[cursor+10,end-3],
              visual=dict(target=target,action=finding,payoff=finding))])
        ranges={"outer":[.5999,.6001],"inner":[.5999,.6001]} if sid in {"flat","profile"} else {
            "outer":[.665,.703],"inner":[.497,.535]}
        covered = original[0]["text"]+"\n"+line if index==1 else line
        bindings[shot_signature(HERE,dict(cut,source_start_frame=0),index,covered)] = (
            dict(kind="core",relations=dict(rolling=dict(channels=["shift","outer","inner","turn","theta"],
                   source_events=[dict(ranges=ranges,hold_frames=2)]))))
        cursor=end
    plan["frame_count"] = cursor
    writejson(HERE/"visual-clock.json",clock)
    direction = plan_direction(plan,beats,load_profile(),"cosyvoice3",source_root=HERE)
    for row in direction["segments"]:
        previous=voices[row["segment_id"]]
        for field in ("emotion","delivery","speed","selected_tts","tts_parameters","engine_controls"):
            if field in previous:
                row[field]=previous[field]
    writejson(HERE/"voice_direction.json",direction)
    decision = selection["decision"]
    creative = dict(question=TITLE,phenomenon="一对铁路车轮固定在同一根轴上，弯道两侧路径却不等长。",
        decision="通过共同的转角、不同的滚动半径和色带对照，解释轮对利用几何通过弯道。",
        research=research,treatment=bind("treatment.md"), discoveries=discoveries,topic_selection=selection,
        selection_domain=dict(primary="汽车交通",basis="铁路交通中的轮轨关系",
          intended_audience="乘坐过轨道交通、好奇火车怎样转弯的观众"),
        operations=dict(observations=[dict(source=selection["account_evidence"],location="decision.operating_goal",
          finding="公开原作的观众指出此前没有想过共轴轮对的转弯差速。",
          implication="把具体的同轴反差和两条完整运动证据放在同一条内容里。")],
          uncertainty=decision["uncertainty"],hypothesis=decision["growth_hypothesis"],
          verification=decision["verification"],shot_ids=["train","flat","distance","return"]))
    writejson(HERE/"timeline.json",dict(plan=plan,creative=creative,pacing=pacing,sounds=[]))
    writejson(HERE/"edit.json",dict(title=TITLE,output="火车过弯为什么能用同一根车轴.mp4",
        composition="ffmpeg",bgm="assets/audio/bgm/君哥拆机器-V7.wav",timeline="timeline.json",
        voice_direction="voice_direction.json",preview_step=4,shots=cuts))
    writejson(HERE/"mechanics-plan.json",dict(evidence=research,
        verifier_sha256=filehash(HERE/"mechanics_review.py"),
        claims=dict(rolling=dict(source=REFERENCE,quote="向曲线外方偏移后，外轮靠轮缘侧的接触半径增大，内轮接触半径减小。",
        expectation="轮、轴共转。两个滚动圆沿不同长度轨道运行。紧弯下可用横移量不足。")),shots=bindings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audition",action="store_true")
    parser.add_argument("--selection",type=Path,
                        help="Fresh receipt from produce --next-topic, when rebuilding selection")
    args = parser.parse_args()
    if args.audition:
        prepare_audition()
    else:
        if args.selection:
            selection = json.loads(args.selection.read_text())["episode_topic_selection"]
        else:
            account = "account-evidence.json"
            selection = dict(decision=json.loads((HERE/account).read_text())["decision"],
                             account_evidence=bind(account))
        assemble(selection)
