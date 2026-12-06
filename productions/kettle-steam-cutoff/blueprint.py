"""Author an episode from measured dialogue and its visible evidence."""
import json
from math import ceil
from pathlib import Path
import re
import sys

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
WORK = Path("work/kettle-steam-cutoff/voice")
TITLE = "电热水壶为什么水开就断电？"
OUTPUT = "电热水壶为什么水开就断电.mp4"
TEARDOWN = "https://www.explainthatstuff.com/how-electric-kettles-work.html#switchoff"
HISTORY = "https://web.archive.org/web/20140401082637/http://mosi.org.uk/media/33871691/electrickettles.pdf"
COMPARE = "https://www.breville.com/en-us/product/bke820"
OPS = "../../docs/plans/operations-growth-review-20261204.md"
VERIFY = "抖音按约 24、72 小时和 7 天记录归因新增关注、千播归因关注、5 秒留存及非粉丝观看，小红书补充收藏和归因关注。"
SHOTS = (
    ("counter", 1, "厨房里的水壶", "壶嘴蒸汽和灯灭在同一个视野内发生", TEARDOWN, "拆机及自动断电说明", "cutoff"),
    ("question", 1, "水开了，谁关开关", "暖色指示灯已灭，壶口仍有余汽", TEARDOWN, "断电行为", None),
    ("history", 2, "1955 年 · 自动壶使用情境示意", "炉上壶与有电源线的自动壶共享泡茶任务", HISTORY, "第 2 页，1955 年 K1", None),
    ("duct", 2, "蒸汽路径 · 实物资料重建", "沿盖下取汽口向下找到手柄侧底部温控件", TEARDOWN, "实物照片左边黄色标记与底部橙色标记", "duct"),
    ("strips", 2, "双金属 · 热伸长和弯曲放大", "同一加热条件下比较两条材料的伸长，再看贴合后的外弧", TEARDOWN, "不同金属的热膨胀", None),
    ("snap", 1, "碟形双金属片 · 形变量放大", "开槽的金属舌片越过翻转点", TEARDOWN, "碟片近照及 snap and flex", "snap"),
    ("lid", 1, "弹性翻面类比", "浅拱瓶盖持续受压后突然翻向另一侧", TEARDOWN, "对比说明突然翻转", None),
    ("contacts", 2, "开关受力和触点 · 放慢的教学剖面", "舌片顶动绝缘推块，动触点离开定触点", TEARDOWN, "实物照片与 lever trips the circuit", "contacts"),
    ("protection", 2, "有水／空壶 · 过热路径定性示意", "有水壶的盖下有蒸汽，空壶的热集中在加热盘", COMPARE, "Auto shut off and boil dry protection", None),
    ("return", 2, "回到泡茶", "灯灭后壶离座，将水倒进杯子", TEARDOWN, "自动关断结果", None),
)
CLAIMS = {
    "cutoff": ("switches the kettle off", "壶开关的姿态和面板指示同一帧变化，停留在断电状态。", ["state"]),
    "duct": ("steam tube", "蒸汽由液面上方的取汽口沿连续路径到低处温控件。", ["steam", "height"]),
    "snap": ("snap and flex", "外圈保持在座内，舌片的曲率改变方向并保持翻转后的姿态。", ["lift"]),
    "contacts": ("pushes a lever", "舌片先触及推块，随后断开触点，开关保持在断开位置。", ["lift", "gap"]),
}


def bind(path):
    return dict(path=path, sha256=filehash(HERE / path))


def captions(sentence, samples):
    pieces = re.findall(r"[^，。？！、]+[，。？！、]?", sentence)
    result = []
    preceding = 0
    for piece in pieces:
        if result and len(result[-1]["text"] + piece) <= 20:
            result[-1]["text"] += piece
        else:
            result.append(dict(text=piece, offset_samples=round(samples * preceding / len(sentence))))
        preceding += len(piece)
    return result


def build(measured=None):
    sentences = iter((HERE / "narration.txt").read_text().split())
    plan = dict(shots=[], narration=[], actions=[])
    shots, clock, pacing, reviews, discoveries, beats, sounds = [], {}, {}, [], [], [], []
    takes = json.loads((HERE / "voice-takes.json").read_text()) if (HERE / "voice-takes.json").exists() else {}
    cursor = 0
    research = bind("research.md") if measured else None
    for index, (sid, count, label, finding, source, location, relation) in enumerate(SHOTS):
        start = cursor + (12 if sid == "counter" else 5)
        spoken, words, segments = [], [], []
        for number in range(1, count + 1):
            sentence = next(sentences)
            words.append(sentence)
            segment_id = f"{sid}-{number}"
            spoken.append(round((start - cursor) / 30, 6))
            samples = measured[segment_id] if measured else round((1.8 + .41 * len(sentence)) * 48000)
            deadline = start + ceil(samples / 1600) + (6 if measured else 60)
            plan["narration"].append(dict(id=segment_id, text=sentence, start_frame=start,
                deadline_frame=deadline, knowledge_ids=[sid], subtitles=captions(sentence, samples) if measured else []))
            segments.append(dict(segment_id=segment_id, **takes.get(segment_id, {})))
            start = deadline + 1
        end = start + (48 if sid == "return" else 14)
        slot = dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0)
        plan["shots"].append(slot)
        frames = end - cursor
        clock[str(index)] = dict(id=sid, frames=frames, speech=spoken)
        shot = dict(id=sid, scene="scene.py", scene_shot=index, frames=frames,
                    scene_inputs=["visual-clock.json", "../quarter-turn-faucet/scene.py"])
        if sid in {"history", "duct", "strips", "snap", "lid", "contacts", "protection"}:
            shot["labels"] = [[.17, (frames-4)/30, label]]
        if relation and measured:
            shot["mechanics"] = dict(evidence="research.md")
            slot["action_views"] = {sid: 0}
            plan["actions"].append(dict(id=sid, start_frame=cursor, end_frame=end, source_start_frame=0,
                source=bind("scene.py"), start_state="动作输入", end_state=finding,
                curve="按状态演示，关键接触慢放", constraints=CLAIMS[relation][1]))
            if relation == "cutoff":
                sounds.append(dict(action_id=sid, kind="latch", event="开关脱扣", start_frame=cursor+37,
                    end_frame=cursor+40, witness=dict(channel="review.cutoff.state", previous_range=[0,0], range=[1,1])))
            row = dict(kind="core", relations={relation: dict(channels=CLAIMS[relation][2])})
        else:
            row = dict(kind="auxiliary", basis="厨房使用、年代情境、材料类比或定性对照。")
        shots.append(shot)
        reviews.append((row, "\n".join(words)))
        reveal = cursor + max(6, round(frames * .35))
        pacing[sid] = dict(watch_task=finding, camera_reason=label, mechanical_event=finding,
            exit_condition="画面给出本段结果。", observation=[], events=[], increments=[dict(
                id=f"{sid}-finding", knowledge_id=sid, discovery=finding,
                evidence=f"{source} {location}", frames=[reveal, end-4],
                visual=dict(target=label, action=finding, payoff=finding))])
        discoveries.append(dict(id=sid, discovery=finding, relevance=finding,
            limitations="重建、定性图示及类比的范围见本集研究。", evidence=[dict(research or {}, source=source, position=location)]))
        beats.append(dict(story_purpose=finding, segments=segments))
        cursor = end
    assert next(sentences, None) is None
    plan["frame_count"] = cursor
    direction = plan_direction(plan, beats, load_profile(), "cosyvoice3", source_root=HERE)
    if measured is None:
        WORK.mkdir(parents=True, exist_ok=True)
        writejson(WORK / "plan.json", plan)
        writejson(WORK / "direction.json", direction)
        return
    creative = dict(question=TITLE, phenomenon="开关没人碰，水滚后指示灯却灭了。",
        decision="从水壶蒸汽追到金属形变和触点，再通过空壶反例看出第二种保护为何存在。",
        research=research, treatment=bind("treatment.md"), discoveries=discoveries,
        selection_domain=dict(primary="家居生活", basis="熟悉的电水壶操作连接热学、结构与电气状态",
            intended_audience="每天烧水，认得水滚和咔哒声的观众"),
        topic_selection=dict(decision=dict(topic="kettle", mode="exploration",
            decided_at="2026-12-06T10:34:00+08:00",
            stock_hypothesis="沿皂液泵的日常操作，把输出和隐藏触发放在同一条因果链上。",
            growth_hypothesis="沸腾断电与无蒸汽时的第二种保护可形成能带回厨房的发现。",
            verification=VERIFY, uncertainty="同题作品归因与非粉丝分层缺失。",
            compared=[
                dict(topic="kettle", content="沿蒸汽从厨房走进薄片、开关和空壶反例。", feasibility="馆方历史、原厂功能与实物拆解照片互补。", disposition="制作"),
                dict(topic="zipper", content="两排齿在滑块后合拢。", feasibility="频道已有核心动作成片。", disposition="查重后移"),
                dict(topic="tape", content="尺带横向弧度和伸出距离。", feasibility="已发布卷尺，另角度需独立补充试验。", disposition="查重后移")])),
        operations=dict(observations=[dict(source=bind(OPS), location="涨粉目标与逐篇数据",
                finding="皂液泵约 47 小时有 8 个归因关注，放映机约 49 小时有 1 个，后者五秒留存更高。",
                implication="从能认出的操作进入，把第二个发现留给空壶条件。")],
            uncertainty="题材和曝光来源不同，日期更近的导出另见研究记录。",
            hypothesis="用有水与空壶的实际条件区分两种功能有后段转化价值。",
            verification=VERIFY, shot_ids=["counter", "protection", "return"]))
    writejson(HERE / "visual-clock.json", clock)
    writejson(HERE / "voice_direction.json", direction)
    writejson(HERE / "timeline.json", dict(plan=plan, creative=creative, pacing=pacing, sounds=sounds))
    writejson(HERE / "edit.json", dict(title=TITLE, output=OUTPUT, composition="ffmpeg",
        bgm="assets/audio/bgm/君哥拆机器-V7.wav", timeline="timeline.json",
        voice_direction="voice_direction.json", preview_step=4, visual_pipeline=1, shots=shots))
    signatures = {
        shot_signature(HERE, dict(shot, source_start_frame=0), index, words): row
        for index, (shot, (row, words)) in enumerate(zip(shots, reviews, strict=True))
    }
    writejson(HERE / "mechanics-plan.json", dict(evidence=research, shots=signatures,
        verifier_sha256=filehash(HERE / "mechanics_review.py"),
        claims={key: dict(source=TEARDOWN, quote=quote, expectation=expectation)
                for key, (quote, expectation, _) in CLAIMS.items()}))


if __name__ == "__main__":
    build(None if "--audition" in sys.argv else json.loads((HERE / "speech-samples.json").read_text()))
