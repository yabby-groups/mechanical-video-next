"""Place the measured dialogue, authored camera cuts and original coda on the film clock."""
from array import array
import ast
import json
from math import ceil, exp, sin, tau
from pathlib import Path
import re
import sys
import wave

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash


EPISODE = Path(__file__).resolve().parent
ROOT = EPISODE.parents[1]
TITLE = "光盘上的彩虹，和里面的歌有什么关系？"
OPTICS = "https://www.exploratorium.edu/explore/science/activity/reflecting-rainbows"
PLAYER = "https://www.repairfaq.org/sam/cdfaq.htm"
# Each row identifies the scene, viewer's task, camera choice and discovery.
STORY = [
    ("window", "同时看光盘和镜面的反光", "同一木桌、窗口和倾角", "彩带在圆盘上移动，镜面反出白光"),
    ("spiral", "沿着同一条轨迹走到相邻一圈", "先俯看盘心再推向局部", "看似同心圆的轨迹实际连成螺旋"),
    ("interference", "分别追踪蓝色和红色波峰", "俯视分离两个增强方向", "不同波长在不同方向增强"),
    ("spectrum", "比较同一张白卡上两组色带的分布", "保留灯、圆盘和卡的位置", "换光源可能改变反射亮带"),
    ("along", "视线顺轨道走，辨认中央轨迹的高低", "与跨轨镜头换观察方向，俯角逐步降低", "一条轨道由长短不同的坑和平面相间组成"),
    ("load", "跟着托盘把盘送进机身", "从可辨认的整机转入夹盘", "盘片入位后夹到中心转轴"),
    ("pickup", "在盘面下方定位物镜和径向导轨", "低位保留盘和机架的空间关系", "盘在物镜上方旋转，物镜沿径向向外"),
    ("return", "看坑边出现两条回光时反光指示变短", "在选中轨迹一侧看清坑边与物镜", "边缘附近的两部分回光可部分相消"),
    ("timing", "跟着光斑观察阶梯在何处跳变", "同一个横坐标呈现边界、光斑和阶梯", "相邻跳变的距离不同"),
    ("speed", "看同一转盘在两个读出位置的转速", "锁住中心和内外半径作为参照", "外圈的角速度下降，线速度近似保持"),
    ("samples", "看声音样本的点和扬声器振膜", "盘和扬声器在同一窗光色调内", "数字样本被还原为声音，振膜随之运动"),
    ("coda", "跟着锥盆起伏听完整七音旋律", "回到圆盘的虹彩，把空间留给乐句", "最后一音衰减，圆盘留在光里"),
]
CLAIMS = {
    "disc_transport": "托盘推动盘片入位，转轴与夹盘定心，物镜在盘面下方并沿径向移动。",
    "optical_readout": "电路根据跳变的间隔恢复通道数据，再经解调、纠错等还原声音样本。",
    "linear_readout": "音乐 CD 以近恒定线速度扫轨，外圈读出时角速度下降。",
    "loudspeaker": "扬声器锥盆表现位移及七音片段的起音包络，以慢动作便于看见。",
}
MOTION = {
    "load": ("disc_transport", ["tray_offset", "clamp_offset", "pickup_radius"],
             [{"tray_offset": [-2.78, -2.76]}, {"tray_offset": [-.001, .001], "clamp_offset": [.065, .069]}]),
    "pickup": ("disc_transport", ["pickup_radius", "angle"],
               [{"pickup_radius": [.499, .502]}, {"pickup_radius": [1.14, 1.17]}]),
    "return": ("optical_readout", ["scan", "light", "split"],
               [{"light": [.97, 1], "split": [0, 0]}, {"light": [.15, .48], "split": [1, 1]}]),
    "timing": ("optical_readout", ["scan", "spot_height"],
               [{"spot_height": [.041, .043]}, {"spot_height": [-.071, -.069]}, {"spot_height": [.041, .043]}]),
    "speed": ("linear_readout", ["radius", "angular", "linear"],
              [{"radius": [.509, .511], "angular": [3.15, 3.16]}, {"radius": [1.119, 1.121], "angular": [1.43, 1.45]}]),
    "samples": ("loudspeaker", ["displacement"], []),
    "coda": ("loudspeaker", ["displacement", "playing"],
             [{"playing": [0, 0]}, {"playing": [1, 1], "displacement": [-.09, .09]}]),
}


def read(name):
    return json.loads((EPISODE / name).read_text())


def write(name, data):
    (EPISODE / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def reference(name):
    return dict(path=name, sha256=filehash(EPISODE / name))


def coda_sample():
    source = ast.parse((EPISODE / "scene.py").read_text())
    notes_node = next(row.value for row in source.body if isinstance(row, ast.Assign)
                      and row.targets[0].id == "CODA_NOTES")
    first = notes_node.elts[0].elts
    first[0] = ast.Constant(value=8/30)
    notes = ast.literal_eval(notes_node)
    sample = array("h", [0]) * (133*1600)
    for onset, length, pitch in notes:
        start = round((onset-8/30)*48000)
        frequency = 440*2**((pitch-69)/12)
        for i in range(round(length*48000)):
            t = i/48000
            envelope = min(1, t/.018, (length-t)/.22)*exp(-2.7*t)
            phase = tau*frequency*t
            timbre = .76*sin(phase)+.20*sin(2*phase)+.075*exp(-17*t)*sin(3*phase)
            sample[start+i] += round(12500*envelope*timbre)
    if sys.byteorder != "little":
        sample.byteswap()
    audio = EPISODE/"coda.wav"
    with wave.open(str(audio), "wb") as wav:
        wav.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(sample.tobytes())
    return dict(path=str(audio.relative_to(ROOT)), sha256=filehash(audio))


def subtitle_offsets(line, samples):
    phrases = re.findall(r"[^，。？！]+[，。？！]?", line)
    weights = [len(phrase) + (1.6 if phrase.endswith("，") else 3.1) for phrase in phrases]
    total = sum(weights)
    offsets = []
    cursor = 0
    for phrase, weight in zip(phrases, weights, strict=True):
        offsets.append(dict(text=phrase, offset_samples=round(samples*cursor/total)))
        cursor += weight
    return offsets


def main():
    lengths, takes = read("speech-samples.json"), read("voice-takes.json")
    lines = (EPISODE/"narration.txt").read_text().splitlines()
    beats = read("voice-beats.json")["beats"]
    speech, cuts, actions, shots = [], [], [], []
    pacing, discoveries, directions, coverage = {}, [], [], {}
    cursor = 0
    order = [["window"], ["spiral"], ["interference"], ["spectrum"], ["along"],
             ["load", "pickup"], ["return"], ["timing"], ["speed"], ["samples"]]
    ranges = {}
    for number, (ids, line, beat) in enumerate(zip(order, lines, beats, strict=True), 1):
        sid = f"line-{number:02d}"
        start = cursor+(6 if number == 1 else 3)
        stop = start+ceil(lengths[sid]/1600)
        speech.append(dict(id=sid, text=line, start_frame=start, deadline_frame=stop+2,
                           knowledge_ids=ids, subtitles=subtitle_offsets(line, lengths[sid])))
        entry = dict(beat, segment_id=sid, speaking_rate=1.)
        if takes[sid]:
            entry["take"] = takes[sid]
        directions.append(dict(story_purpose=next(row[3] for row in STORY if row[0] == ids[0]),
                               segments=[entry]))
        end = stop+(14 if number == 10 else 5)
        if len(ids) == 2:
            change = start+178
            ranges[ids[0]], ranges[ids[1]] = (cursor, change), (change, end)
        else:
            ranges[ids[0]] = (cursor, end)
        cursor = end
    ranges["coda"] = (cursor, cursor+155)
    for i, (sid, task, camera, discovery) in enumerate(STORY):
        start, end = ranges[sid]
        part = dict(id=sid, start_frame=start, end_frame=end, source_start_frame=0)
        cut = dict(id=sid, frames=end-start, scene="scene.py", scene_shot=i,
                   scene_inputs=["../../blender/cinematic.py", "../music-box-cylinder/stage.py"])
        if sid in {"window", "spectrum", "samples", "coda"}:
            cut["scene"] = "scene_refinements.py"
            cut["scene_inputs"].append("scene.py")
        elif sid == "load":
            cut["scene"] = "scene_load.py"
            cut["scene_inputs"].append("scene.py")
        if sid in MOTION:
            part["action_views"] = {sid: 0}
            actions.append(dict(part, source=reference(cut["scene"]), start_state=task,
                                end_state=discovery, curve="30 fps 连续姿态",
                                constraints="通用播放器或定性放大。光线、信号和声音为教学表达。"))
            del actions[-1]["action_views"]
            cut["mechanics"] = {"evidence": "research.md"}
        if sid == "coda":
            part["silence_reason"] = "旁白结束后，留空间听七音乐句与尾音。"
        shots.append(part)
        cuts.append(cut)
        watch = [start+max(1, int((end-start)*.35)), end-2]
        visual = dict(target=task, action=discovery, payoff=discovery)
        if sid in MOTION:
            visual["action_id"] = sid
        events = []
        if sid in {"window", "interference", "return", "coda"}:
            events = [dict(id=sid+"-reveal", kind="answer", frames=[watch[0], watch[0]+8],
                           description=discovery, opening=sid=="window")]
        pacing[sid] = dict(watch_task=task, camera_reason=camera, mechanical_event=discovery,
                           exit_condition=discovery, events=events,
                           observation=[dict(frames=watch, task=task, evidence=discovery)],
                           increments=[dict(id=sid+"-discovery", knowledge_id=sid, discovery=discovery,
                                            evidence="research.md", frames=watch, visual=visual)])
        source = OPTICS if i < 4 else PLAYER
        discoveries.append(dict(id=sid, discovery=discovery, relevance=task,
                                limitations="通用原理与定性再现。单一型号的实测数据 UNKNOWN。",
                                evidence=[dict(reference("research.md"), source=source, position=task)]))
        wording = "\n".join(row["text"] for row in speech if row["start_frame"] < end
                            and row["start_frame"]*1600+lengths[row["id"]] > start*1600)
        signature = shot_signature(EPISODE, dict(cut, source_start_frame=0), i, wording)
        if sid in MOTION:
            name, channels, ranges_to_check = MOTION[sid]
            relation = dict(channels=channels, events=[dict(ranges=r, hold_frames=3) for r in ranges_to_check])
            coverage[signature] = dict(kind="core", relations={name: relation})
        else:
            coverage[signature] = dict(kind="display", basis=task+"。"+discovery+"。")

    plan = dict(frame_count=ranges["coda"][1], shots=shots, narration=speech, actions=actions)
    creative = dict(
        question=TITLE, phenomenon=STORY[0][3],
        decision="在同一片光盘上切换跨轨和沿轨两个方向，再用真实可听的原创旋律收束。",
        selection_domain=dict(primary="光学、机械读出与数字声音",
                              basis="用同一张压制音乐 CD 连续比较三种尺度",
                              intended_audience="对旧光盘和彩虹好奇的观众，也包括未用过 CD 机的人"),
        alternatives=[dict(approach="从光盘发明史起讲", decision="把篇幅留给桌面实验和读出的可观察因果")],
        research=reference("research.md"), treatment=reference("treatment.md"), discoveries=discoveries,
        operations=dict(observations=[], uncertainty="同题冷启动分层和归因关注 UNKNOWN。参考内容的高播放与涨粉关系 UNKNOWN。",
                        hypothesis="同一个圆盘上有两种轨迹尺度，能引起观众把解释转述给有共同记忆的人。",
                        verification="发布后比较抖音 24、72、168 小时归因关注与千播关注，同时记录分享、账号净增与触达。小红书分别记录。",
                        shot_ids=["window", "along", "timing", "coda"]))
    cue = dict(id="seven-notes", action_id="coda", start_frame=cursor+8, end_frame=cursor+141,
               kind="vibration", event="扬声器开始播放本集七音旋律", sample=coda_sample(),
               witness=dict(channel="review.loudspeaker.playing", previous_range=[0,0], range=[1,1]))
    write("timeline.json", dict(plan=plan, pacing=pacing, creative=creative, sounds=[cue]))
    write("edit.json", dict(title=TITLE, output="cd-rainbow.mp4", composition="ffmpeg",
                            bgm="assets/audio/bgm/君哥拆机器-V7.wav", timeline="timeline.json",
                            voice_direction="voice_direction.json", preview_step=5,
                            ending_start_frame=ranges["samples"][0]+255, shots=cuts))
    write("voice_direction.json", plan_direction(plan, directions, load_profile(), "cosyvoice3",
                                                  source_root=EPISODE))
    claims = {name: dict(source=PLAYER, quote=quote, expectation=quote) for name, quote in CLAIMS.items()}
    write("mechanics-plan.json", dict(evidence=reference("research.md"), claims=claims, shots=coverage,
                                     verifier_sha256=filehash(EPISODE/"mechanics_review.py")))


if __name__ == "__main__":
    main()
