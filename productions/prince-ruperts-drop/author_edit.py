"""Place the edited glass demonstrations against the measured CosyVoice takes."""
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STRENGTH = "https://doi.org/10.1063/1.4971339"
FRACTURE = "https://doi.org/10.1080/01418639408240284"
MANUFACTURER = "https://www.onedayglass.com/custom-orders/custom-glass-processing/hole-drilling/"
CLAIMS = {
    "impact": (STRENGTH, "玻璃滴的头部能抵抗小锤敲击。"),
    "trail": (FRACTURE, "尾端断面使裂纹进入受拉区，裂纹传播并分叉。"),
    "contrast": (STRENGTH, "粗头表层的残余压应力抑制冲击裂纹。"),
    "branching": (FRACTURE, "尾端断面使裂纹进入受拉区，裂纹传播并分叉。"),
    "drilling": (MANUFACTURER, "钻孔及其他外形加工在钢化前完成。"),
}
CORE = {
    "hammer": ("impact", ["gap","intact"], [{"gap":[.40,.57]}, {"gap":[-.009,.020],"intact":[1,1]}]),
    "snap": ("trail", ["remain","tail","jaw"], [{"remain":[1,1]}, {"tail":[-.2,2.4]}, {"remain":[0,0]}]),
    "slow": ("trail", ["remain","tail","jaw"], [{"remain":[1,1]}, {"tail":[-.2,2.4]}, {"remain":[0,0]}]),
    "compare": ("contrast", ["opening","closing"], [{"opening":[.035,.045],"closing":[.035,.045]},
                                                     {"opening":[.25,.28],"closing":[0,.008]}]),
    "fork": ("branching", ["main","branches"], [{"main":[0,0]}, {"main":[5,10]},
                                                {"main":[14,14],"branches":[5,5]}]),
    "drill": ("drilling", ["gap","solid","bored"], [{"solid":[1,1],"bored":[0,0]},
                                                  {"solid":[0,0],"bored":[1,1]}]),
    "wrong": ("drilling", ["gap","solid","bored"], [{"solid":[1,1]},{"solid":[0,0],"bored":[0,0]}]),
}
AUX = {
    "fall": "原创玻璃滴入水示意，给出受快速冷却的环境。",
    "cool": "内外冷却不同步的定性剖面。",
    "stress": "冷却完成后的应力分布定性示意。",
    "quench": "玻璃板放在两排吹风喷嘴之间，箭头示意双面冷却。",
    "layers": "平板玻璃残余应力定性截面。",
    "door": "原创浴室门和穿孔把手，连接开孔工序与玻璃成品。",
}
RETAKES = {"hammer":"retakes.py","slow":"slow_motion.py","fall":"retakes.py","cool":"retakes.py"}
SOUNDS = {
    "hammer": (47, 12, "impact", "锤面落在粗头", "impact.gap", [.002,.004], [-.001,.001], "hammer"),
    "snap": (76, 18, "release", "尾尖断开，碎裂冲进粗头", "trail.remain", [1,1], [.94,.96], "snap"),
    "wrong": (55, 23, "release", "裂开的钢化玻璃板进入碎落", "drilling.solid",
              [1,1], [0,0], "pane"),
}


def write(name, value):
    (HERE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n")


def main():
    measured = json.loads((HERE/"speech-samples.json").read_text())
    speech, directions, starts = [], [], []
    cursor = 6
    for i,(key,row) in enumerate(measured.items()):
        spec, samples = row["spec"],row["samples"]
        words = spec["text"]
        deadline = cursor+ceil(samples/1600)+2
        clauses = re.findall(r"[^，。？！]+[，。？！]?",words)
        weights = [len(clause)+(1.0 if clause.endswith("，") else 1.85) for clause in clauses]
        subtitles = [dict(text=clause,offset_samples=round(samples*sum(weights[:j])/sum(weights)))
                     for j,clause in enumerate(clauses)]
        starts.append(cursor)
        speech.append(dict(id=key,text=words,start_frame=cursor,deadline_frame=deadline,
                           knowledge_ids=[key],subtitles=subtitles))
        directions.append(dict(story_purpose=spec["delivery_style"],
                               segments=[dict(spec,pause_before_ms=0,pause_after_ms=0)]))
        cursor = deadline+(10 if i in (1,5,7) else 6)

    cuts = [
        (0,"hammer"), (116,"snap"), (starts[1]-5,"slow"), (starts[1]+194,"fall"),
        (starts[2]+57,"cool"), (starts[3]-4,"stress"), (starts[4]-3,"compare"),
        (starts[5]-5,"fork"), (starts[6]-6,"quench"), (starts[6]+190,"layers"),
        (starts[7]-5,"drill"), (starts[7]+196,"wrong"), (starts[8]-5,"door"),
    ]
    end = cursor+23
    edges = [frame for frame,_ in cuts]+[end]
    shots, picture, coverage, actions, sounds = [], [], {}, [], []
    for i,(_,name) in enumerate(cuts):
        first,last = edges[i:i+2]
        shots.append(dict(id=name,start_frame=first,end_frame=last,source_start_frame=0))
        if name in SOUNDS:
            offset, length, kind, description, channel, before, after, sample = SOUNDS[name]
            action = name+"-event"
            audio = HERE/"foley"/(sample+".wav")
            shots[-1]["action_views"] = {action:0}
            actions.append(dict(id=action,start_frame=first,end_frame=last,source_start_frame=0,
                                source=dict(path="scene.py",sha256=filehash(HERE/"scene.py")),
                                start_state="玻璃完整",end_state=description,
                                curve="连续画面",constraints="音效对应已测量的动作帧"))
            sounds.append(dict(id=action+"-sound",action_id=action,start_frame=first+offset,
                               end_frame=first+offset+length,kind=kind,event=description,
                               sample=dict(path=str(audio.relative_to(ROOT)),sha256=filehash(audio)),
                               witness=dict(channel="review."+channel,previous_range=before,range=after)))
        cut = dict(id=name,frames=last-first,scene="scene.py",scene_shot=i,
                   scene_inputs=["../../blender/cinematic.py","../music-box-cylinder/stage.py"])
        if name in RETAKES:
            cut["scene"] = RETAKES[name]
            cut["scene_inputs"].append("scene.py")
        if name in CORE:
            cut["mechanics"] = {"evidence":"research.md"}
        picture.append(cut)
        words = "\n".join(row["text"] for row in speech if row["start_frame"] < last and
                          row["start_frame"]*1600+measured[row["id"]]["samples"] > first*1600)
        signature = shot_signature(HERE,dict(cut,source_start_frame=0),i,words)
        if name in CORE:
            relation, channels, events = CORE[name]
            coverage[signature] = dict(kind="core",relations={relation:dict(
                channels=channels,events=[dict(ranges=event) for event in events])})
        else:
            coverage[signature] = dict(kind="auxiliary",basis=AUX[name])

    plan = dict(frame_count=end,shots=shots,narration=speech,actions=actions)
    write("timeline.json",dict(plan=plan,sounds=sounds))
    write("voice_direction.json",plan_direction(plan,directions,load_profile(),"cosyvoice3",source_root=HERE))
    write("edit.json",dict(title="为什么锤不碎的玻璃，一掰尾巴就炸？",output="prince-ruperts-drop-quality.mp4",
                           composition="ffmpeg",visual_pipeline=1,timeline="timeline.json",
                           voice_direction="voice_direction.json",ending_start_frame=starts[8],
                           bgm="assets/audio/bgm/君哥拆机器-V7.wav",shots=picture))
    write("mechanics-plan.json",dict(evidence=dict(path="research.md",sha256=filehash(HERE/"research.md")),
          verifier_sha256=filehash(HERE/"mechanics_review.py"),shots=coverage,
          claims={key:dict(source=url,quote=claim,expectation=claim) for key,(url,claim) in CLAIMS.items()}))


if __name__ == "__main__":
    main()
