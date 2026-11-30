"""Bind the authored cuts and source intervals used by the formal episode entry."""
import json
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

episode = Path(__file__).resolve().parent
source = "https://www.dtswiss.com/en/wheels/wheels-technology/ratchet-technology"
rows = (
    ("roll", 5.8, "飞轮慢下来时，后轮仍向前转", [(0.13, 5.4, "自行车松开脚，后轮还在转，飞轮却能慢下来。")]),
    ("position", 5.9, "后轮和飞轮在花鼓内靠两圈端面齿相接", [(0.15, 5.55, "答案就在后轮轴心，两圈齿分别连着飞轮和后轮。")]),
    ("parts", 5.7, "拆出两圈棘轮和沿同一根轴摆放的弹簧", [(0.4, 5.38, "从轴上取出来，每一圈背后，都有一个弹簧往中间推。")]),
    ("drive", 6.5, "同相接合时橙圈带着蓝圈同转", [(0.18, 5.93, "一踩，橙圈的齿同时咬住，带蓝圈一起转。")]),
    ("coast", 7.1, "后轮反超后，相对越齿让橙圈沿轴退让又复位", [(0.07, 6.98, "蓝圈超过橙圈，斜面就顶开橙圈，越过一齿再弹回。")]),
    ("rejoin", 6.2, "相位差缩小至两圈落座，从追赶转为共同传动", [(0.12, 5.70, "重新踩，橙圈追上就咬住，后轮又被带动。")]),
    ("return", 6.5, "回到后轮检查轮与飞轮在滑行中的相对运动", [(0.2, 5.9, "这款有三十六个齿。每越过一齿，棘轮就起落一次。")]),
)


def bind(name):
    return {"path": str(name), "sha256": filehash(episode/name)}


edit = dict(title="松开脚后，自行车后轮为什么还能转？", output="自行车后轮为什么还能转.mp4",
            timeline="timeline.json", composition="ffmpeg", preview_step=5,
            bgm="assets/audio/bgm/starter/quiet-link-discovery.flac", shots=[])
creative = {
    "phenomenon": rows[0][2],
    "question": "后轮为什么可以甩开飞轮继续向前？",
    "decision": "同车轮建立空间参照，直接进轴心，两圈同转后同机位看越齿与重新接住。",
    "research": bind("research.md"),
    "treatment": bind("treatment.md"),
    "topic_selection": {"decision": json.loads((episode/"topic-decision.json").read_text())},
    "alternatives": [{"approach":"从爆炸拆解起步","decision":"把实际越过的运动摆在前面，再到轴心。"}],
    "selection_domain": {"primary":"机械传动与精密机构","basis":"端面棘轮和超越离合",
                         "intended_audience":"骑车或对棘轮精巧设计好奇的观众"},
    "operations": {
        "observations": [{"source":bind("treatment.md"),"location":"末段",
                          "finding":"棘轮扳手和 CoreXY 在用户提供样本中累计播放高，皂液泵累计未过线但有归因关注。",
                          "implication":"保留熟悉的车轮作为参照，越齿后的轴向动作承担第二个发现。"}],
        "hypothesis":"由车轮进入棘轮接触的连续定位，与两种状态的同景别对照，能支持发现后的继续观看。",
        "uncertainty":"该题材需求、分层兴趣、推荐及归因因果 UNKNOWN。",
        "verification":"采抖音 24/72/168 小时的均播、后段曲线（可取得时）、收藏、分享、归因关注和累计播放。",
        "shot_ids":["roll","position","drive","coast","rejoin"],
    },
}
learning = episode/"learning.json"
if learning.is_file():
    creative["operations"]["experience"] = {
        "source":bind("learning.json"),"strategy":"state-contrast-20261130",
        "decision":"先展示两侧相对运动，再用相同尺度给出越齿与接合。"}
timeline = {"creative": creative, "pacing": {}, "plan": {"shots": [], "actions": [], "narration": []}}
mechanics = {
    "evidence": bind("research.md"),
    "claims": {"ratchet": {
        "quote": "两圈齿的驱动面在接合状态同时传力",
        "source": source,
        "expectation": "起步、超越和重新接合时保持两圈齿与对应载体的角相位及正确轴向间隙。"}},
    "shots": {},
}
verifier = episode/"mechanics_review.py"
if verifier.is_file():
    mechanics["verifier_sha256"] = filehash(verifier)
old_plan = episode/"mechanics-plan.json"
if old_plan.is_file():
    if prior := json.loads(old_plan.read_text()).get("presentation"):
        mechanics["presentation"] = prior
cursor = 0
for index, (slug, seconds, discovery, lines) in enumerate(rows):
    count = round(seconds*30)
    end = cursor+count
    cut = dict(id=slug, frames=count, source_frames=count, scene_shot=index,
               scene_inputs=["../quarter-turn-faucet/scene.py"])
    slot = dict(id=slug, start_frame=cursor, end_frame=end, source_start_frame=0)
    if slug in {"parts", "drive", "coast", "rejoin"}:
        cut["scene"] = "exploded_scene.py"
        cut["scene_inputs"].append("scene.py")
    if slug != "parts":
        cut["mechanics"] = {"evidence":"research.md"}
        slot["action_views"] = {slug:0}
        timeline["plan"]["actions"].append(dict(
            id=slug,start_frame=cursor,end_frame=end,source_start_frame=0,source=bind("scene.py"),
            start_state="可见起始装配",end_state=discovery,curve="当前机械状态连续推进",
            constraints="保持轴线和载体跟随关系。"))
    else:
        cut["labels"] = [[.25, 5.2, "两圈端面齿 · 两枚弹簧"]]
    edit["shots"].append(cut)
    timeline["plan"]["shots"].append(slot)
    for n, (start, stop, line) in enumerate(lines):
        timeline["plan"]["narration"].append(dict(
            id=f"{slug}-{n}", text=line, start_frame=cursor+round(start*30),
            deadline_frame=cursor+round(stop*30), knowledge_ids=[slug]))
    signature = shot_signature(episode, dict(cut,source_start_frame=0), index,
                               "\n".join(line for _,_,line in lines))
    events = {
        "roll": [{"gap":[0,.000001]},{"gap":[.055,.106]}],
        "position": [{"gap":[0,.000001]}],
        "drive": [{"gap":[0,.000001]}],
        "coast": [{"gap":[.055,.106]}],
        "rejoin": [{"gap":[.075,.095]},{"gap":[0,.000001]}],
        "return": [{"gap":[.055,.106]}],
    }
    mechanics["shots"][signature] = (
        dict(kind="auxiliary", basis="爆炸图为教学拆解，无运转和接触声明。") if slug=="parts"
        else dict(kind="core",relations={"ratchet":{
            "channels":["gap","phase"],
            "source_events":[{"ranges":value,"hold_frames":2} for value in events[slug]]}}))
    visible = cursor + (39 if slug=="roll" else 16)
    timeline["pacing"][slug] = {
        "watch_task":discovery, "mechanical_event":discovery,
        "camera_reason":"保留可比较的轮、载体或接触处。",
        "exit_condition":"下一镜提供新的观察对象或比较状态。",
        "increments":[dict(id=slug,discovery=discovery,evidence="research.md",
                           frames=[visible,end],knowledge_id=slug)],
        "observation":[],
        "events":[dict(id=slug+"-answer",kind="answer",description=discovery,
                        frames=[visible,visible+1],opening=index<2)],
    }
    cursor = end
timeline["plan"]["frame_count"] = cursor
writejson(episode/"edit.json", edit)
writejson(episode/"timeline.json", timeline)
writejson(episode/"mechanics-plan.json", mechanics)
