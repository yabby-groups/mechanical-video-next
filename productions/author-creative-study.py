"""Bind the three films' measured dialogue and scene actions to the formal episode edit."""
import json
from math import ceil
from pathlib import Path
import re
import sys

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash

STORIES = {
    "prism-mirror": (
        "拨一下后视镜，为什么同一对车灯会暗下来？",
        "车内后视镜与几何光学",
        "镜中车灯变暗后仍然看得见。",
        "追踪同一对车灯和同一个眼位，从驾驶席切到侧剖。",
        "https://en.wikipedia.org/wiki/Rear-view_mirror#Anti-glare",
        [
            ("road", "同一对车灯的亮度变化", ""),
            ("section", "侧剖有一薄一厚的玻璃截面", "楔形玻璃 · 放大示意"),
            ("bright", "镀层回光落在眼位", "日间挡 · 镀层回光"),
            ("surface", "较弱的光从玻璃前表面返回", "琥珀色为镀层回光 · 青色为前表面回光"),
            ("angle", "沿两面的方向延长，能看见它们的夹角", "两面有夹角"),
            ("switch", "固定灯源和眼位，亮光移开，弱光进眼", "固定眼位 · 切换到夜间挡"),
            ("night", "眼位保留青色弱回光", "夜间挡 · 前表面回光"),
            ("room", "从日常窗玻璃上看到前表面反射", ""),
            ("auto", "自动防眩镜镜面渐变", "电致变色 · 外观示意"),
            ("drive", "镜中较暗的车灯与前路同时可见", ""),
        ],
    ),
    "microwave-turntable": (
        "微波炉转了这么久，为什么加热还不均匀？",
        "电磁波、食物与转盘机构",
        "同一盘食物的不同位置受热不同。",
        "始终追踪同一盘，从腔体强区转到两个食物位置的不同轨迹。",
        "https://www.fda.gov/radiation-emitting-products/resources-you-radiation-emitting-products/microwave-ovens",
        [
            ("oven", "同一盘的局部蒸汽", ""),
            ("still", "盘不转时位置固定，图中橙色强区和食物位置可对应", "固定盘 · 强区示意"),
            ("reflect", "代表性折线路径在金属炉壁反射", "炉腔反射示意"),
            ("waves", "反向传播的两个波分量相加，深浅变化留在固定位置", "上两行是分量 · 下行为合成"),
            ("field", "回到同一圆盘和固定通道", "炉腔强区示意"),
            ("orbit", "标记的盘边食物轮流进入和离开强区", "盘边标记 · 路过不同强区"),
            ("center", "同一转盘上，中心位置几乎不动", "青色中心 · 橙色盘边"),
            ("slice", "剖开食物后看到内部受热深浅", "食物截面 · 温度示意"),
            ("stirrer", "上方模式搅拌器与下方转盘用不同运动", "搅拌器与转盘 · 通用示意"),
            ("serve", "镜头回到桌上的一盘饭", ""),
        ],
    ),
    "taipei-damper": (
        "台北一零一为什么要吊一颗会晃的钢球？",
        "超高层建筑与振动",
        "钢球会动，带球的楼却能减少摆动。",
        "相同输入给两座模型，观察刚开始的相对位移，再看阻尼如何耗能。",
        "https://www.taipei-101.com.tw/en/observatory/feature/damper",
        [
            ("city", "在街景中找到层层外挑的塔楼", "台北 101"),
            ("bare", "外力过后，单独的楼仍然摆", "简化楼体 · 位移放大"),
            ("push", "两座楼先动，右边的球滞后", "相同初始推动 · 教学模型"),
            ("coupled", "球与楼顶出现相对位移", "相同初始推动 · 教学模型"),
            ("swing", "同方向的推力反复在近似的摆动位置出现", "秋千 · 节奏参照"),
            ("oil", "楼与钢球相对位移带动液压杆伸缩", "主油压阻尼器"),
            ("decay", "右侧楼顶的摆幅随时间更快收小", "相同初始推动 · 位移放大"),
            ("sphere", "把金色钢球放回参观层和阻尼器的尺度里", "钢球直径约 5.5 米"),
            ("limit", "球下移动件与限位装置之间有可见余量", "限位装置 · 连接示意"),
            ("street", "从装置回到整座塔楼和街道", ""),
        ],
    ),
}

CLAIMS = {
    "prism-mirror": {
        "optics": "白天对准镀层反射，夜间对准玻璃前表面的较弱反射",
    },
    "microwave-turntable": {
        "orbit": "为边缘食物和近中心食物分别画出实际绕轴路径",
    },
    "taipei-damper": {
        "response": "两个楼体初始速度相同，球初始速度为零",
        "cylinders": "球下有八支主油压黏滞阻尼器，另有摆动限位",
    },
}

RELATIONS = {
    "switch": ("optics", ["pitch", "front", "back"], [{"pitch":[-.01,.01],"back":[0,.01]},
                                                    {"front":[0,.01],"back":[.35,2.5]}]),
    "night": ("optics", ["pitch", "front", "back"], [{"front":[0,.01],"back":[.35,2.5]}]),
    "orbit": ("orbit", ["angle","center","edge"], [{"angle":[0,.04]}, {"angle":[6.15,6.29]}]),
    "center": ("orbit", ["angle","center","edge"], [{"angle":[0,.04]}, {"angle":[6.15,6.29]}]),
    "push": ("response", ["left","right","mass"], [{"left":[-.01,.01],"right":[-.01,.01],"mass":[-.01,.01]}]),
    "coupled": ("response", ["left","right","mass"], []),
    "decay": ("response", ["left","right","mass"], []),
    "oil": ("cylinders", ["first","opposite"], []),
    "sphere": ("cylinders", ["first","opposite"], []),
    "limit": ("cylinders", ["first","opposite"], []),
}


def subtitles(text, samples):
    phrases = re.findall(r"[^，。？！]+[，。？！]?", text)
    weights = [len(phrase) + (1 if phrase.endswith("，") else 2.5) for phrase in phrases]
    total = sum(weights)
    elapsed = 0
    rows = []
    for phrase, weight in zip(phrases, weights, strict=True):
        rows.append(dict(text=phrase, offset_samples=round(samples*elapsed/total)))
        elapsed += weight
    return rows


def author(slug):
    episode = Path("productions")/slug
    title, domain, phenomenon, decision, source, rows = STORIES[slug]
    timing = json.loads((episode/"speech-timing.json").read_text())
    lines = (episode/"narration.txt").read_text().splitlines()

    def ref(name):
        return dict(path=name, sha256=filehash(episode/name))

    def write(name, data):
        (episode/name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n")

    cursor = 0
    shots, actions, narration, cuts, beats, discoveries = [], [], [], [], [], []
    pacing, coverage = {}, {}
    research = ref("research.md")
    scene = ref("scene.py")
    for index, ((shot, discovery, label), line) in enumerate(zip(rows, lines, strict=True)):
        key = f"line-{index+1:02d}"
        take = timing[key]
        first = cursor + (5 if index == 0 else 3)
        speech_end = first + ceil(take["samples"]/1600)
        end = speech_end + (40 if index == len(rows)-1 else 7)
        count = end-cursor
        slot = dict(id=shot, start_frame=cursor, end_frame=end, source_start_frame=0)
        action = dict(slot, source=scene, start_state=phenomenon if not index else rows[index-1][1],
                      end_state=discovery, curve="30 fps 连续场景", constraints="模型范围见 research.md。")
        cut = dict(id=shot, frames=count, scene="scene.py", scene_shot=index,
                   scene_inputs=["../creative_study_stage.py", "../music-box-cylinder/stage.py", "../../blender/cinematic.py"])
        if label:
            cut["labels"] = [[.05, count/30-.06, label]]
        if shot in RELATIONS:
            actions.append(action)
            slot["action_views"] = {shot:0}
            name, channels, required = RELATIONS[shot]
            cut["mechanics"] = {"evidence":"research.md"}
            reviewed = dict(kind="core",relations={name:dict(
                channels=channels, source_events=[dict(ranges=item,hold_frames=2) for item in required])})
        else:
            reviewed = dict(kind="display",basis=discovery)
        coverage[shot_signature(episode,dict(cut,source_start_frame=0),index,line)] = reviewed
        start_observation = cursor+max(3, round(count*(.19 if index == 0 else .28)))
        pacing[shot] = dict(watch_task=discovery, camera_reason=decision, mechanical_event=discovery,
                            exit_condition=discovery, observation=[dict(frames=[start_observation,end-2],
                            task=discovery,evidence=discovery)],
                            increments=[dict(id=shot+"-increment",knowledge_id=shot,discovery=discovery,
                                             evidence="research.md",frames=[start_observation,end-2],
                                             visual=dict(target=discovery,action=discovery,payoff=discovery,**({"action_id":shot} if shot in RELATIONS else {})))],
                            events=[dict(id=shot+"-answer",kind="answer",frames=[start_observation,start_observation+4],
                                         description=discovery,opening=index==0)] if index in (0,5,6,9) else [])
        discoveries.append(dict(id=shot,discovery=discovery,relevance=discovery,limitations="片中动画为原理或外观复建。",evidence=[
            dict(research,source=source,position=discovery)]))
        shots.append(slot)
        cuts.append(cut)
        narration.append(dict(id=key,text=line,start_frame=first,deadline_frame=speech_end+2,
                              knowledge_ids=[shot],subtitles=subtitles(line,take["samples"])))
        beats.append(dict(story_purpose=discovery,segments=[take["direction"]]))
        cursor = end
    plan = dict(frame_count=cursor,shots=shots,narration=narration,actions=actions)
    creative = dict(question=title,phenomenon=phenomenon,decision=decision,
                    selection_domain=dict(primary=domain,basis=decision,intended_audience="认识物件并好奇于异常现象的观众"),
                    alternatives=[dict(approach="从名词和定义讲起",decision="从实际现象进入因果")],
                    research=research,treatment=ref("treatment.md"),discoveries=discoveries,
                    operations=dict(observations=[],uncertainty="真实观众理解与归因关注 UNKNOWN。",
                                    hypothesis="可追踪的对照能让观众把现象和解释连起来。",
                                    verification="发布后看 24、72、168 小时同龄归因关注、分享和收藏。",
                                    shot_ids=[rows[i][0] for i in (0,5,6,9)]))
    ending = shots[-2]["start_frame"] if slug == "taipei-damper" else shots[-1]["start_frame"]
    write("timeline.json",dict(plan=plan,pacing=pacing,creative=creative,sounds=[]))
    write("edit.json",dict(title=title,output=slug+".mp4",composition="ffmpeg",formal_duration_version=3,
                           bgm="assets/audio/bgm/君哥拆机器-V7.wav",timeline="timeline.json",
                           voice_direction="voice_direction.json",preview_step=5,ending_start_frame=ending,shots=cuts))
    write("voice_direction.json",plan_direction(plan,beats,load_profile(),"cosyvoice3",source_root=episode))
    claims = {name:dict(source=source,quote=quote,expectation=quote) for name,quote in CLAIMS[slug].items()}
    write("mechanics-plan.json",dict(evidence=research,claims=claims,shots=coverage,
                                   verifier_sha256=filehash(episode/"mechanics_review.py")))
    print(slug, round(cursor/30, 2))


if __name__ == "__main__":
    for slug in sys.argv[1:]:
        author(slug)
