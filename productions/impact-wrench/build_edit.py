"""Assemble the episode from the recorded CosyVoice takes and scene contact clocks."""

import json
from math import ceil, floor, sin, tau
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_engines import load_profile
from scripts.common import ROOT, filehash, writejson

from foley import impact_train, motor, save, torque_click
from measure import segments
from motion import (CUTS, HIT_PHASE, OPEN_HIT_PERIOD, OPEN_SEAT, REVERSE_HIT_PERIOD,
                    REVERSE_RELEASE, REVERSE_START, click_frame, closing, ease, lever_frame,
                    opening_clock, reverse, reverse_offset, slow, strike, times)

HERE = Path(__file__).resolve().parent
MAKITA = "https://makita-dv.ru/parts-pdf/TW100D-TE.pdf#page=4"
PAPER = "https://doi.org/10.1007/s42452-021-04149-8"
MANUAL = "https://makita.in/wp-content/uploads/2020/01/TW100D_Manual.pdf"
BOLT = "https://www.boltscience.com/pages/tighten.htm"
INPUTS = ["geometry.py", "motion.py", "../../blender/cinematic.py", "../../blender/product_visuals.py"]
TITLE = "电动冲击扳手"
CLAIMS = {
    "driven": (MAKITA,"砧座方头带动冲击套筒","同轴方头与套筒传动，套筒带动螺母"),
    "ball_cam": (PAPER,"两颗钢球连接二者","钢球凸轮使锤退让，错开后回位并碰撞"),
    "drill": ("https://www.protoolreviews.com/impact-driver-vs-hammer-drill/",
              "冲击钻向钻头轴向敲击","钻头在转动时沿轴线往复"),
    "lever": ("https://openstax.org/books/university-physics-volume-1/pages/11-2-angular-momentum",
              "接触时间越短，给定角动量变化对应的平均接触扭矩越大","同一柄端推力与敲击"),
    "clamp": (BOLT,"夹紧力对应螺栓预紧力","螺栓拉伸，承压面保持贴合"),
    "click": (MANUAL,"随后用一把咔嗒式扭矩扳手按规定值紧固","咔嗒式扭矩扳手在示例工位紧固"),
}
RELATIONS = {
    "opening": {"driven": ["angle","feed"]},
    "engaged": {"driven": ["angle","feed"], "ball_cam": ["spindle","hammer","retreat"]},
    "cam": {"ball_cam": ["spindle","retreat","ball_x"]},
    "clear": {"ball_cam": ["spindle","hammer","retreat"]},
    "strike": {"ball_cam": ["output","retreat"]},
    "replay": {"ball_cam": ["spindle","hammer","retreat"], "driven": ["angle"]},
    "drill": {"drill": ["stroke","rotation"]},
    "lever": {"lever": ["angle"]},
    "energy": {"ball_cam": ["hammer","output","retreat"]},
    "reverse": {"driven": ["angle","feed"]},
    "clamp": {"clamp": ["bearing_gap"]},
    "friction": {"clamp": ["bearing_gap"]},
    "click": {"click": ["release","nut_angle"]},
}
LABELS = {
    "opening": [[0, 2.20, "工况演示"], [5.70, 9.76, "同一瞬间 · 慢放"], [9.78, 13.2, "慢放"]],
    "engaged": [[.25, 4.0,"按 TW100D 维修资料重建 · 原理示意"]],
    "cam": [[.3, 5.9,"凸轮钢球 · 原理示意"]],
    "clear": [[.4, 4.2,"慢放 · 原理示意"]],
    "strike": [[.4, 4.2,"慢放 · 原理示意"]],
    "replay": [[.3, 3.0,"套筒 · 绕轴受冲击"], [3.0, 6.2,"正常播放 · 节拍为示意"]],
    "drill": [[.3, 6.0,"冲击钻 · 沿轴受冲击"]],
    "lever": [[2.0, 5.7,"同一点 · 持续推"], [9.2, 12.8,"同一点 · 短促敲击"]],
    "energy": [[.3, 4.3,"旋转动能 · 原理示意"]],
    "reverse": [[.4, 3.3,"拆卸 · 反转"]],
    "clamp": [[2.9, 5.02,"螺栓受拉"], [5.03, 10.5,"蓝色：螺栓受拉    橙色：钢板受压"]],
    "friction": [[.60, 2.19,"螺纹摩擦"], [2.20, 6.3,"蓝色：螺纹    橙色：螺母承面"]],
    "click": [[10.15, 13.75,"咔嗒式扭矩扳手 · 按规定扭矩设定"]],
}


def bound(name, root=HERE):
    return dict(path=name, sha256=filehash(root / name))


def assemble_foley(shots):
    sounds = []

    def cue(shot, name, frame, samples, channel, prior, current, event, kind="impact"):
        shot_start, shot_end = shots[shot]
        end = min(shot_end, shot_start + frame + ceil(len(samples) / 1600))
        target = HERE / f"{name}.wav"
        save(target, samples[:(end-shot_start-frame)*1600])
        spread = min(.00001, abs(prior-current) / 4)
        if spread <= 1e-8:
            raise ValueError(f"{event}: no visible movement at frame {frame}.")
        sounds.append(dict(id=name, action_id=shot, start_frame=shot_start + frame,
                           end_frame=end, kind=kind, event=event,
                           sample=bound(target.relative_to(ROOT).as_posix(), ROOT),
                           witness=dict(channel=f"review.{channel}",
                                        previous_range=[prior-spread, prior+spread],
                                        range=[current-spread, current+spread])))

    def train(shot, name, hits, read, channel, event, gain=.73, duration=None):
        frame = floor(hits[0]*30)+1
        # Keep the attack aligned with the first output frame following contact.
        offsets = [max(0., hit-frame/30) for hit in hits]
        span = max(offsets)+.125 if duration is None else duration
        cue(shot,name,frame,impact_train(span,offsets,gain),
            channel,read((frame-1)/30),read(frame/30),event)

    forward_hits = list(times(OPEN_SEAT, OPEN_HIT_PERIOD, OPEN_SEAT+9*OPEN_HIT_PERIOD))
    def opening(t):
        return closing(opening_clock(t)).output
    cue("opening","motor-forward",1,motor(2.17,119,132,.066),
        "driven.angle",opening(0),opening(1/30),"套筒由电机连续驱动","mesh")
    train("opening","first-impacts",forward_hits,opening,"driven.angle","锤撞砧，白线跳格",gain=.52)
    for stem, start, clock, speed in (("opening-replay",5.70,.70,.45),("opening-detail",9.78,1.08,.23)):
        hits = [start+(t-clock)/speed for t in forward_hits
                if t >= clock and start+(t-clock)/speed < (9.75 if start < 6 else (shots["opening"][1]/30-.05))]
        if hits:
            train("opening",stem,hits,opening,"driven.angle","慢放回看白线跳格",gain=.48)
    replay_hits = list(times(.32,OPEN_HIT_PERIOD,.32+16*OPEN_HIT_PERIOD))
    strike_count = shots["strike"][1]-shots["strike"][0]
    strike_time = (HIT_PHASE-.73)/.27 * strike_count/30
    train("strike","one-collision",[strike_time],
          lambda t: slow(.73 + .27*t*30/strike_count).output,
          "ball_cam.output","锤回到工作平面，侧向撞击砧")
    train("replay","hammer-at-speed",replay_hits,
          lambda t: strike(1+max(0,(t-.32)/OPEN_HIT_PERIOD)).output,
          "driven.angle","原速锤砧接触")
    drill_time = min(2.2,(shots["drill"][1]-shots["drill"][0])/30-.2)
    cue("drill","axial-strokes",1,impact_train(drill_time,[i/6 for i in range(ceil(drill_time*6))],.36),
        "drill.stroke",0.,.083*sin(tau*6/30),"钻头沿自身轴线向墙面敲击")
    count = shots["lever"][1]-shots["lever"][0]
    frame = lever_frame(count)
    angle = .57+.17*ease(0,-1/30,.23)
    cue("lever","mallet-on-handle",frame,impact_train(.20,[0],.94),"lever.angle",.57,angle,"锤敲在柄端")
    count = shots["reverse"][1]-shots["reverse"][0]
    offset = reverse_offset(count)
    def backward(t):
        return reverse(max(0,t-offset)).output
    hits = list(times(offset+REVERSE_START,REVERSE_HIT_PERIOD,offset+REVERSE_RELEASE))
    train("reverse","breakaway-impacts",hits,backward,"driven.angle","反向敲击使螺母松脱")
    release = floor((offset+REVERSE_RELEASE)*30)+1
    cue("reverse","motor-after-release",release,motor(1.78,126,162,.105),"driven.angle",
        backward((release-1)/30),backward(release/30),"白线恢复连续反转","release")
    start, end = shots["click"]
    cue("click","set-torque",click_frame(end-start),torque_click(), "click.release",0.,.033,"扭矩扳手的柄部释放一次","latch")
    return sounds


def main():
    speech = json.loads((HERE / "speech-measurements.json").read_text())
    split_path = HERE / "subtitle-timing.json"
    splits = json.loads(split_path.read_text()) if split_path.is_file() else {}
    voice_id = load_profile()["id"]
    narration, directions = [], []
    starts = {}
    cursor = 4
    gaps = {1: 15, 2: 9, 4: 7, 12: 8, 15: 10, 19: 17, 22: 7, 24: 10,
            27: 18, 28: 11, 32: 15, 34: 13, 37: 10, 40: 12}
    for i, spec in enumerate(segments(),1):
        name, line = spec["segment_id"], spec["text"]
        item = speech[name]
        if item["text"] != line:
            raise ValueError(f"The take {name} belongs to a different line.")
        frames = ceil(item["samples"]/1600)
        row = dict(id=name,text=line,start_frame=cursor,deadline_frame=cursor+frames,
                   knowledge_ids=[name],subtitle_audio_sha256=item["sha256"])
        if name in splits:
            if splits[name]["audio_sha256"] != item["sha256"]:
                raise ValueError(f"The subtitle cuts for {name} belong to a different take.")
            row["subtitles"] = splits[name]["parts"]
        starts[i] = cursor
        narration.append(row)
        directions.append(dict(spec,story_purpose=line,voice_id=voice_id,
                               pause_before_ms=0,pause_after_ms=0,target_duration_ms=item["samples"]//48,
                               selected_tts="cosyvoice3",review_required=True))
        cursor += frames+gaps.get(i,3)

    positions = [0,starts[5]-3,starts[6]-4,starts[13]-4,starts[15]+22,starts[18]-5,
                 starts[20]-9,starts[23]-6,starts[25]-5,starts[29]-6,starts[31]-6,
                 starts[35]-6,starts[38]-3,starts[39]-4]
    end_frame = cursor+29
    shots = dict(zip(CUTS,zip(positions,positions[1:]+[end_frame],strict=True),strict=True))
    for direction, row in zip(directions,narration,strict=True):
        direction["scene_id"] = next(name for name,(a,b) in shots.items() if a <= row["start_frame"] < b)
    scene = bound("scene.py")
    cuts, slots, actions, reviews = [], [], [], {}
    for index, (name,(start,end)) in enumerate(shots.items()):
        count = end-start
        cut = dict(id=name,scene="scene.py",scene_shot=index,scene_inputs=INPUTS,frames=count)
        slot = dict(id=name,start_frame=start,end_frame=end,source_start_frame=0)
        if name in LABELS:
            cut["labels"] = [[a,min(b,count/30),label] for a,b,label in LABELS[name] if a < count/30]
        if relations := RELATIONS.get(name):
            cut["mechanics"] = {"evidence":"research.md"}
            slot["action_views"] = {name:0}
            actions.append(dict(id=name,start_frame=start,end_frame=end,source_start_frame=0,
                                source=scene,start_state="本镜机械动作的起始工况",
                                end_state="在台架上展示的定性输出",curve="逐帧求值",
                                constraints="范围见 research.md"))
            review = dict(kind="core",relations={key:dict(channels=channels) for key,channels in relations.items()})
        else:
            review = dict(kind="exterior",basis="同一工位和扳手的整机近景")
        words = "\n".join(row["text"] for row in narration if row["start_frame"] < end
                           and row["start_frame"]*1600+speech[row["id"]]["samples"] > start*1600)
        reviews[shot_signature(HERE,dict(cut,source_start_frame=0),index,words)] = review
        cuts.append(cut)
        slots.append(slot)

    edit = dict(title=TITLE,output="impact-wrench.mp4",composition="ffmpeg",
                shots=cuts,timeline="timeline.json",voice_direction="voice_direction.json",
                preview_step=3,ending_start_frame=shots["click"][0],
                bgm="assets/audio/bgm/君哥拆机器-V7.wav")
    timeline = dict(plan=dict(frame_count=end_frame,shots=slots,narration=narration,actions=actions),
                    creative=dict(phenomenon="套筒白线由连续转动变成跳动",
                                  question="螺母一贴钢板，扳手为什么就开始敲？",
                                  decision="跟住白线和声音，拆开同一次动作，再回到紧固工位。",
                                  research=bound("research.md"),treatment=bound("treatment.md")),
                    speech_clock="measured",sounds=assemble_foley(shots))
    writejson(HERE/"edit.json",edit)
    writejson(HERE/"timeline.json",timeline)
    writejson(HERE/"voice_direction.json",dict(schema_version=1,script_feedback=[],segments=directions))
    claims = {key:dict(source=source,quote=quote,expectation=expectation)
              for key,(source,quote,expectation) in CLAIMS.items()}
    writejson(HERE/"mechanics-plan.json",dict(evidence=bound("research.md"),claims=claims,shots=reviews,
                                             verifier_sha256=filehash(HERE/"mechanics_review.py")))
    print(f"{end_frame/30:.2f} s", [(key, round(a/30,2), round((b-a)/30,2)) for key,(a,b) in shots.items()])


if __name__ == "__main__":
    main()
