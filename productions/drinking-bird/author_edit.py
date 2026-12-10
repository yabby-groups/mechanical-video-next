"""Place the already measured lines against independently authored camera cuts."""
import json
from math import ceil
from pathlib import Path
import re

from mechanical_video_next.episode_evidence import shot_signature
from mechanical_video_next.voice_direction import plan_direction
from mechanical_video_next.voice_engines import load_profile
from scripts.common import filehash

HERE = Path(__file__).resolve().parent
SOURCE = "https://en.wikipedia.org/wiki/Drinking_bird"
CLAIM = "鸟向前倾后，管下口露出腹部液面，气体通路打开，液体随后回流。"
# Three clocks: the camera cuts, separately recorded dialogue and the poses in scene.py.
CUTS = [
    (0, "dusk"), (3.4, "belly"), (7.9, "cup"), (12.2, "section"),
    (17, "evaporation"), (24.7, "pressure"), (34.6, "climb"), (42.4, "swing"),
    (50.2, "mouth"), (55.6, "return"), (66.05, "air"), (75.7, "tower"),
    (85.6, "epilogue"),
]
END = 104.35
CORE = {
    "dusk": [{"mouth_clearance": [-.35,-.1]}, {"contact": [1,1]}],
    "belly": [{"mouth_clearance": [-.35,-.20]}],
    "cup": [{"contact": [1,1]}],
    "section": [{"mouth_clearance": [-.35,-.20]}],
    "pressure": [{"tube_span": [.003,.01]}, {"tube_span": [.5,1.0]}],
    "climb": [{"tube_span": [.65,1.0]}, {"tube_span": [1.6,2.0]}],
    "swing": [{"mouth_clearance": [-.30,-.10]}],
    "mouth": [{"mouth_clearance": [-.04,-.001]}, {"mouth_clearance": [.05,.17]}],
    "return": [{"mouth_clearance": [.04,.18], "contact": [1,1]},
               {"mouth_clearance": [-.31,-.18], "tube_span": [.002,.02]}],
    "epilogue": [{"contact": [1,1]}, {"tube_span": [.002,.02], "mouth_clearance": [-.34,-.18]}],
}


def write(name, value):
    (HERE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n")


def main():
    measured = json.loads((HERE/"speech-samples.json").read_text())
    shots, cuts, speech, directions = [], [], [], []
    cursor = 6
    for index, (key, row) in enumerate(measured.items(), 1):
        spec = row["spec"]
        text = spec["text"]
        samples = row["samples"]
        deadline = cursor+ceil(samples/1600)+2
        clauses = re.findall(r"[^，。？！]+[，。？！]?", text)
        weights = [len(clause)+(1.2 if clause.endswith("，") else 2.2) for clause in clauses]
        subtitles = [dict(text=clause, offset_samples=round(samples*sum(weights[:i])/sum(weights)))
                     for i, clause in enumerate(clauses)]
        speech.append(dict(id=key,text=text,start_frame=cursor,deadline_frame=deadline,
                           knowledge_ids=[key], subtitles=subtitles))
        directions.append(dict(story_purpose=spec["delivery_style"],
                               segments=[dict(spec,pause_before_ms=0,pause_after_ms=0)]))
        cursor = deadline+(9 if index in {3,6,9} else 6)

    coverage = {}
    edges = [round(t*30) for t,_ in CUTS] + [round(END*30)]
    for index, (_, name) in enumerate(CUTS):
        start, end = edges[index:index+2]
        shots.append(dict(id=name,start_frame=start,end_frame=end,source_start_frame=0))
        cut = dict(id=name,frames=end-start,scene="scene.py",scene_shot=index,
                   scene_inputs=["../../blender/cinematic.py","../music-box-cylinder/stage.py"])
        if name == "epilogue":
            cut["scene"] = "epilogue.py"
            cut["scene_inputs"].append("scene.py")
        if name in CORE:
            cut["mechanics"] = {"evidence":"research.md"}
        cuts.append(cut)
        words = "\n".join(row["text"] for row in speech if row["start_frame"] < end and
                          row["start_frame"]*1600+measured[row["id"]]["samples"] > start*1600)
        signature = shot_signature(HERE,dict(cut,source_start_frame=0),index,words)
        if name in CORE:
            coverage[signature] = dict(kind="core",relations={"bird_cycle":dict(
                channels=["mouth_clearance","tube_span","belly_depth","contact"],
                events=[dict(ranges=event,hold_frames=2) for event in CORE[name]])})
        else:
            coverage[signature] = dict(kind="auxiliary",basis={"evaporation":"毛毡与水蒸发微距图示",
                "air":"干湿空气的定性对照", "tower":"蒸发冷却联系与泛型冷却塔外景"}[name])
    plan = dict(frame_count=edges[-1], shots=shots, narration=speech, actions=[])
    write("timeline.json", dict(plan=plan))
    write("voice_direction.json", plan_direction(plan, directions, load_profile(),"cosyvoice3",
                                                  source_root=HERE))
    write("edit.json", dict(title="给这只鸟一杯水，它为什么总在鞠躬？", output="drinking-bird-visual-upgrade.mp4",
                            composition="ffmpeg",visual_pipeline=1,timeline="timeline.json",
                            voice_direction="voice_direction.json",
                            bgm="assets/audio/bgm/君哥拆机器-V7.wav",shots=cuts))
    write("mechanics-plan.json",dict(evidence=dict(path="research.md",sha256=filehash(HERE/"research.md")),
        verifier_sha256=filehash(HERE/"mechanics_review.py"),shots=coverage,
        claims={"bird_cycle":dict(source=SOURCE,quote=CLAIM,expectation=CLAIM)}))


if __name__ == "__main__":
    main()
