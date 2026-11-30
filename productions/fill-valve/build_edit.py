"""Build this episode's edit and exact source bindings from the shot story."""
from datetime import datetime
import json
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import ROOT, filehash, writejson

episode = Path(__file__).resolve().parent
story = json.loads((episode/"story.json").read_text())
evidence_path = ROOT/"output/audience-selection/2026-11-29-unified/account-evidence.json"
evidence = json.loads(evidence_path.read_text())
decision = evidence["decision"]
priority = next(row for row in decision["portfolio"] if row["topic"] == "fill-valve")
decision["portfolio"] = [priority] + [row for row in decision["portfolio"] if row is not priority]
decision.update(topic="fill-valve",mode="user_specified",decided_at=datetime.now().astimezone().isoformat(),
                stock_hypothesis=priority["stock_hypothesis"],growth_hypothesis=priority["growth_hypothesis"])
decision["operating_goal"].update(
    objective="验证家居流体题能否提高抖音前五秒留存与实用收藏，并扩展搜索触达。",
    reason="用户指定统一候选中的马桶进水阀。水位自停作为首屏发现，溢流和间歇补水作为同一水箱的诊断对照。")
decision["uncertainty"]="同题粉丝兴趣、搜索增长和分发因果 UNKNOWN。"
decision["compared"]=[dict(row,disposition="用户指定制作" if row["topic"]=="fill-valve" else "保留原运营比较")
                     for row in decision["compared"]]

def binding(name):
    return {"path":name,"sha256":filehash(episode/name)}

edit={
    "title":"马桶水箱水满了，谁把进水关掉？",
    "output":"马桶水箱水满了，谁把进水关掉.mp4",
    "timeline":"timeline.json",
    "composition":"ffmpeg",
    "preview_step":5,
    "bgm":"assets/audio/bgm/starter/quiet-link-discovery.flac",
    "shots":[],
}
creative={
    "phenomenon":"水位升起时浮杯只动一点，水箱内两条可见补水流都停下。",
    "question":"关住自来水的力从哪里来？",
    "decision":"开场保留敞开的陶瓷水箱、浮杯与溢流口，先看到停水。放大阀盖再用同向剖面对照泄压、关阀和复位。",
    "research":binding("research.md"),
    "alternatives":[{"approach":"先拆阀盖","decision":"将拆解放到第四镜，先交代水位与浮杯的动作。"}],
    "selection_domain":{"primary":"家居生活与流体机械","basis":"浮力控制水位，先导压差控制膜片",
                        "intended_audience":"用过马桶、遇过水箱持续进水或间歇响声、对机构好奇的观众"},
    "operations":{
        "observations":[{"source":binding("operations.md"),"location":"第二段皂液泵和陶瓷阀芯对照",
                         "finding":"皂液泵有收藏与归因关注旁证，四分之一转阀芯与本片核心问题不同。",
                         "implication":"用停水和故障对照验证新题的早段留存与搜索、收藏。"}],
        "hypothesis":"先看到水停再看到原因，能帮助泛观众进入并理解后续剖面。",
        "uncertainty":"同题需求及流量归因 UNKNOWN。",
        "verification":"抖音观察同龄 2 秒、5 秒、均播、收藏、搜索和 7 日播放过线。小红书单独核对。",
        "shot_ids":["hook","trigger","seal","overflow","leak"],
    },
    "topic_selection":{
        "account_evidence":{"path":"../../output/audience-selection/2026-11-29-unified/account-evidence.json",
                            "sha256":filehash(evidence_path)},
        "decision":decision,
    },
}
timeline={"creative":creative,"pacing":{},"plan":{"shots":[],"actions":[],"narration":[]}}
mechanics={
    "evidence":binding("research.md"),
    "verifier_sha256":filehash(episode/"mechanics_review.py"),
    "shots":{},
    "claims":{
        "exterior":{"quote":"浮杯沿立管上下移动，外置调节杆与阀盖摇臂相连",
                    "source":"https://www.plumbingsupply.com/images/fluidmaster400a.jpg",
                    "expectation":"浮杯与侧面调节杆保持同步，摇臂绕阀盖旁的固定轴摆动。"},
        "service":{"quote":"242 阀封为带中心孔的圆形橡胶组件",
                   "source":"https://www.plumbingsupply.com/images/fluidmaster-seal-242.jpg",
                   "expectation":"拆盖释放橡胶膜片，膜片由阀体上方抬出，再沿原轴返回。"},
        "hydraulics":{"quote":"关闭后主膜片贴合阀座，隔断主进水到水箱的路径",
                      "source":"research.md#剖面模型",
                      "expectation":"上缘受夹持的膜片中央挠动，泄压口关闭后膜片落座，开启时反向复位。"},
    },
}
labels = {
    "outside": "Fluidmaster 400A",
    "explode": "阀盖与膜片",
    "open": "原理示意 · 主水路",
    "bleed": "原理示意 · 上腔泄压",
    "trigger": "原理示意 · 关闭泄压口",
    "seal": "原理示意 · 水压关主阀",
    "reset": "原理示意 · 泄压后复位",
    "overflow": "故障对照 · 水越过溢流口",
    "leak": "故障对照 · 水面逐渐下降",
}
channels = {"exterior":["cup","water"],"service":["cover","seal"],
            "hydraulics":["lift","pilot","main","vent"]}
events = {
    "hook": [{"cup":[3.66,3.70],"water":[3.33,3.38]},{"cup":[4.01,4.04],"water":[3.95,4.00]}],
    "cycle": [{"cup":[4.01,4.04]},{"cup":[3.66,3.70]}],
    "outside":[{"cup":[3.66,3.70]},{"cup":[4.01,4.04]}],
    "explode":[{"cover":[1.50,1.56],"seal":[.72,.77]},{"cover":[0,.01],"seal":[0,.01]}],
    "open":[{"lift":[.27,.29],"main":[1,1]}],
    "bleed":[{"lift":[.27,.29],"main":[1,1],"vent":[1,1]}],
    "trigger":[{"pilot":[.15,.18],"lift":[.27,.29],"vent":[1,1]},
               {"pilot":[-.0001,.01],"lift":[.22,.29],"vent":[0,0]},
               {"pilot":[-.0001,.01],"lift":[.07,.09],"main":[1,1]}],
    "seal":[{"lift":[.07,.09]},{"pilot":[-.0001,.01],"lift":[-.0001,.01],"main":[0,0]}],
    "reset":[{"lift":[-.0001,.01],"vent":[0,0]},{"lift":[-.0001,.02],"vent":[1,1]},
             {"lift":[.27,.29],"main":[1,1],"vent":[1,1]}],
    "overflow":[{"water":[3.81,3.90]},{"water":[4.24,4.34]}],
    "leak":[{"water":[3.78,3.83]},{"water":[1.78,1.88],"cup":[3.66,3.70]}],
    "recap":[{"water":[3.33,3.38]},{"water":[3.95,4.00]}],
}
transcript = []
cursor = 0
for index,(slug,seconds,discovery,lines) in enumerate(story):
    count = round(seconds*30)
    end = cursor+count
    cut={"id":slug,"frames":count,"source_frames":count,"scene_shot":index,
         "scene_inputs":["../quarter-turn-faucet/scene.py"],
         "mechanics":{"evidence":"research.md"}}
    if slug in labels:
        cut["labels"]=[[0,count/30,labels[slug]]]
    slot={"id":slug,"start_frame":cursor,"end_frame":end,"source_start_frame":0,"action_views":{slug:0}}
    action={"id":slug,"start_frame":cursor,"end_frame":end,"source_start_frame":0,
            "source":binding("scene.py"),"start_state":"见本镜初始状态","end_state":discovery,
            "curve":"按动作观察时间编排","constraints":"根据机械研究和源场景实际状态核验。"}
    timeline["plan"]["actions"].append(action)
    edit["shots"].append(cut)
    timeline["plan"]["shots"].append(slot)
    for n,(start,stop,line) in enumerate(lines,1):
        timeline["plan"]["narration"].append({
            "id":f"{slug}-{n}","text":line,"start_frame":cursor+round(start*30),
            "deadline_frame":cursor+round(stop*30),"knowledge_ids":[slug]})
    text="\n".join(line for _,_,line in lines)
    transcript.append(text)
    relation="hydraulics" if 4<=index<=8 else ("service" if index==3 else "exterior")
    coverage={"kind":"core","relations":{relation:{
        "channels":channels[relation],"source_events":[{"ranges":row,"hold_frames":2}
                                                        for row in events[slug]]}}}
    mechanics["shots"][shot_signature(episode,dict(cut,source_start_frame=0),index,text)]=coverage
    visible=cursor+(38 if slug=="hook" else 15)
    timeline["pacing"][slug]={
        "watch_task":discovery,"mechanical_event":discovery,
        "camera_reason":"保留动作部件和相邻参照，用状态变化引导视线。",
        "exit_condition":"动作已见，下一镜进入另一处接触或对照。",
        "increments":[{"id":slug,"discovery":discovery,"evidence":"research.md",
                       "frames":[visible,end],"knowledge_id":slug}],
        "observation":[],
        "events":[{"id":slug+"-answer","kind":"answer","description":discovery,
                  "frames":[visible,visible+1],"opening":index<2}],
    }
    cursor=end
timeline["plan"]["frame_count"]=cursor
(episode/"narration.txt").write_text("\n\n".join(transcript)+"\n")
writejson(episode/"edit.json",edit)
writejson(episode/"timeline.json",timeline)
writejson(episode/"mechanics-plan.json",mechanics)
