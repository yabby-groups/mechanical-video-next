"""Measure this episode's directed voice before placing its cuts."""
import json
from pathlib import Path

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / "work" / HERE.name
DIRECTIONS = [
    ("有点不敢相信，粗头和细尾读出落差", ["细尾"]),
    ("把语气收近，好像在指给人看", ["尾尖"]),
    ("从实物动作说起，逐步放慢", ["外面先"]),
    ("清楚分开内外两个方向，最后放松", ["拉紧", "压紧"]),
    ("像带观众做并排观察，两次动作读得分明", ["拉", "压"]),
    ("随裂纹往里走，短促有力地说完最后一段", ["分叉"]),
    ("转到身边熟悉的东西，清楚读出两面的风", ["两面"]),
    ("说给第一次了解的人听，先和再稍微加重", ["先开孔", "再送去钢化"]),
    ("带着恍然大悟的语气收尾", ["以前"]),
]


def main():
    lines = (HERE / "narration.txt").read_text().splitlines()
    results = {}
    with Synthesizer(diagnostics=WORK / "voice") as service:
        profile = load_profile()
        for i, (line, (style, emphasis)) in enumerate(zip(lines, DIRECTIONS, strict=True), 1):
            key = f"line-{i:02d}"
            segment = dict(segment_id=key, text=line, delivery_style=style,
                           emphasis_words=emphasis, emotion="explanatory",
                           emotion_intensity=.24, speaking_rate=1.04)
            for attempt in range(4):
                spec = dict(segment)
                if attempt:
                    spec["take"] = f"drop-{attempt}"
                try:
                    _, observed = service.synthesize(spec, profile, "cosyvoice3")
                except EngineError as exc:
                    print(key, attempt, exc, flush=True)
                    continue
                results[key] = {"samples": observed["samples"], "spec": spec}
                (HERE / "speech-samples.json").write_text(
                    json.dumps(results, ensure_ascii=False, indent=2) + "\n")
                print(key, observed["samples"], flush=True)
                break
            else:
                raise RuntimeError(key)


if __name__ == "__main__":
    main()
