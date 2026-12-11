"""Bind glass-cutting scenes, measured narration and fracture witnesses."""
import json
from math import ceil, exp, sin, tau
from pathlib import Path
from random import Random
import re
import struct
import wave

from .opening import RETURN_FRAME

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TITLE="玻璃刀只划一道线，玻璃为什么会沿线断开？"
MAKER="https://www.bullseyeglass.com/12-ways-to-improve-your-glass-cutting/"
BASIC="https://www.bullseyeglass.com/glass-cutting-basics/"
PAPER="https://doi.org/10.1111/ijag.12272"
SHOTS=("opening","wheel","score","loads","bend","fracture","replay","ending")
SECTION_VIEWS = {"score", "bend", "fracture"}
# Clause onsets checked against the recorded PCM with SenseVoiceSmall.
SUBTITLE_ONSETS_MS = {
    "可是刀轮走过以后，": 5467,
    "整块玻璃明明还连在一起。": 7387,
    "刀轮绕着轴转动，": 5940,
    "窄窄的轮缘把压力集中在一小块地方。": 7800,
    "划痕下面留下了一条很浅的裂纹。": 3220,
    "这里把它放大了，": 5920,
    "底下还有大半块玻璃是连着的。": 7300,
    "裂口就会张开，": 6260,
    "裂纹尖端附近的玻璃也更容易继续断裂。": 8060,
    "这个时候，": 7300,
    "等它穿过玻璃的厚度，": 3493,
    "剩下相连的部分断开，": 5413,
    "可以想想它底下那条看不见的裂纹。": 8313,
}
CLAIMS={
    "score": (PAPER,"对 LCD 玻璃基材的原位研究直接拍到轮下中位裂纹起裂，以及刀轮通过后裂纹继续扩展。"),
    "fracture": (BASIC,"裂纹贯穿原先相连的剩余厚度后，两片可以分离。"),
    "loading": (PAPER,"向内压与向外拉的并排图用同样初始截面表示裂口闭合和张开。"),
}
ROLL=[{"contact":[-.0001,.005],"roll_error":[-.0001,.0001]},
      {"contact":[-.0001,.005],"extent":[1.1,3.5],"visible":[1,1]}]
CUT=[{"deep_gap":[0,.00001],"released":[0,0]},
     {"opening":[.015,.30],"deep_gap":[0,.00001],"released":[0,0]},
     {"deep_gap":[.02,1.0],"released":[1,1]}]
CORE={
    "opening":{
        "score":ROLL + [{"extent":[4.46,4.49],"visible":[1,1]}],
        "fracture":CUT + [{"deep_gap":[0,.00001],"released":[0,0],"opening":[0,.0001]}],
    },
    "score":{"score":ROLL + [{"extent":[4.46,4.49],"visible":[1,1]}]},
    "loads":{"loading":[{"compression":[.035,.037],"tension":[.035,.037]},
                        {"compression":[.007,.009],"tension":[.29,.30]}]},
    "bend":{"fracture":[{"opening":[0,.0001],"deep_gap":[0,.00001]},
                        {"opening":[.06,.10],"outer_bend":[.64,.67],"deep_gap":[0,.00001]}]},
    "fracture":{"fracture":[{"open_nodes":[4,5],"deep_gap":[0,.00001]},
                            {"open_nodes":[21,23],"deep_gap":[0,.00001]},
                            {"open_nodes":[23,23],"deep_gap":[.03,1]}]},
    "replay":{"score":ROLL,"fracture":CUT},
}
AUX={
    "wheel":"原厂刀头图示支持轮缘和轴的相对位置，镜头单独观察刀轮自由转动。",
    "ending":"回看普通可划切玻璃的分离端面和弯曲前的完整划线。",
}


def write(filename,payload):
    (HERE/filename).write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")


def bind(path):
    return dict(path=path,sha256=filehash((HERE/path).resolve()))


def make_snap():
    path=HERE/"foley-snap.wav"
    rng=Random(43)
    values=[]
    prior=0.
    for sample in range(7200):
        t=sample/48000
        noise=rng.uniform(-1,1)
        transient=.35*(noise-prior)*exp(-t*71)
        tone=.10*sin(tau*1730*t)*exp(-t*113)
        values.append(round(32767*(transient+tone)*min(1,sample/10)))
        prior=noise
    with wave.open(str(path),"wb") as output:
        output.setparams((1,2,48000,len(values),"NONE","not compressed"))
        output.writeframes(struct.pack(f"<{len(values)}h",*values))
    return dict(path=str(path.relative_to(ROOT)),sha256=filehash(path))


def release_frame(count):
    for frame in range(count):
        t=max(0,min(1,(frame/(count-1)-.465)/.22))
        if .82*t*t*(3-2*t)>.001:
            return frame
    raise ValueError("Breakaway is outside the opening shot")


def main():
    measured=json.loads((HERE/"speech-samples.json").read_text())
    takes=json.loads((HERE/"voice-takes.json").read_text())
    narration=(HERE/"narration.txt").read_text().splitlines()
    speech,direction,starts=[],[],[]
    cursor=7
    for i,(name,text) in enumerate(zip(SHOTS,narration,strict=True)):
        key=f"line-{i+1:02d}"
        samples=measured[key]
        deadline=cursor+ceil(samples/1600)+2
        clauses=re.findall(r"[^，。？！]+[，。？！]?",text)
        weights=[len(clause)+(1 if clause.endswith("，") else 1.75) for clause in clauses]
        subtitles=[]
        for j, clause in enumerate(clauses):
            onset_ms = SUBTITLE_ONSETS_MS.get(clause)
            offset = round(samples * sum(weights[:j]) / sum(weights)) if onset_ms is None else onset_ms * 48
            subtitles.append(dict(text=clause, offset_samples=offset))
        speech.append(dict(id=key,text=text,start_frame=cursor,deadline_frame=deadline,
                           knowledge_ids=[name],subtitles=subtitles))
        spec=dict(segment_id=key,text=text,emotion="explanatory",emotion_intensity=.2,
                  emphasis_words=[],speaking_rate=1.0,
                  delivery_style="清楚平稳地讲因果，短语之间自然衔接",
                  pause_before_ms=0,pause_after_ms=0)
        if takes[key]:
            spec["take"]=takes[key]
        direction.append(dict(story_purpose="按玻璃刀三维演示讲解",segments=[spec]))
        starts.append(cursor)
        cursor=deadline+(10 if i in (0,3,5) else 7)
    end=cursor+21
    edges=[0,*[start-5 for start in starts[1:]],end]
    shots,picture,coverage=[],[],{}
    actions,sounds=[],[]
    for i,name in enumerate(SHOTS):
        first,last=edges[i:i+2]
        count=last-first
        slot=dict(id=name,start_frame=first,end_frame=last,source_start_frame=0)
        cut=dict(id=name,frames=count,scene="scene.py",scene_shot=i,
                 scene_inputs=["../../blender/cinematic.py"])
        if name in SECTION_VIEWS:
            cut["scene"] = "section_views.py"
            cut["scene_inputs"].append("scene.py")
        if name in {"opening", "replay"}:
            cut["scene"] = "opening.py"
            cut["scene_inputs"].append("scene.py")
        if name == "ending":
            cut["scene"] = "ending.py"
            cut["scene_inputs"].extend(("opening.py", "scene.py"))
        if name in CORE:
            cut["mechanics"]={"evidence":"research.md"}
        if i==0:
            event=release_frame(count)
            action="opening-break"
            slot["action_views"]={action:0}
            actions.append(dict(id=action,start_frame=first,end_frame=first+RETURN_FRAME,source_start_frame=0,
                                source=bind(cut["scene"]),start_state="玻璃刀开始滚划",
                                end_state="两片玻璃分离",curve="向下弯曲后左右分离",
                                constraints="刀轮先滚过板面，裂纹贯穿后分片。"))
            sounds.append(dict(id="opening-snap",action_id=action,start_frame=event,
                               end_frame=event+5,kind="release",event="玻璃断开",
                               sample=make_snap(),
                               witness=dict(channel="review.fracture.released",
                                            previous_range=[0,0],range=[1,1])))
        spoken="\n".join(row["text"] for row in speech if row["start_frame"]<last and
                         row["start_frame"]*1600+measured[row["id"]]>first*1600)
        signature=shot_signature(HERE,dict(cut,source_start_frame=0),i,spoken)
        if name in CORE:
            relations={r:dict(channels=list(dict.fromkeys(k for event in events for k in event)),
                              events=[dict(ranges=event) for event in events])
                       for r,events in CORE[name].items()}
            coverage[signature]=dict(kind="core",relations=relations)
        else:
            coverage[signature]=dict(kind="auxiliary",basis=AUX[name])
        shots.append(slot)
        picture.append(cut)

    plan=dict(frame_count=end,shots=shots,narration=speech,actions=actions)
    write("timeline.json",dict(plan=plan,sounds=sounds,creative=dict(
        question=TITLE,phenomenon="玻璃板经浅划后仍相连，弯曲时沿划线断开。",
        decision="把工具的滚划和裂纹的贯穿放在两个正交方向上观察。",
        research=bind("research.md"),treatment=bind("treatment.md"),
        topic_selection=dict(account_evidence=bind("account-evidence.json"),
                             decision=json.loads((HERE/"account-evidence.json").read_text())["decision"]))))
    write("voice_direction.json",plan_direction(plan,direction,load_profile(),"cosyvoice3",source_root=HERE))
    write("edit.json",dict(title=TITLE,output="玻璃刀划切.mp4",
                           composition="ffmpeg",visual_pipeline=1,timeline="timeline.json",
                           voice_direction="voice_direction.json",ending_start_frame=starts[7],
                           bgm="assets/audio/bgm/君哥拆机器-V7.wav",shots=picture))
    write("mechanics-plan.json",dict(evidence=bind("research.md"),
          verifier_sha256=filehash(HERE/"mechanics_review.py"),shots=coverage,
          claims={key:dict(source=url,quote=claim,expectation=claim) for key,(url,claim) in CLAIMS.items()}))


if __name__=="__main__":
    main()
