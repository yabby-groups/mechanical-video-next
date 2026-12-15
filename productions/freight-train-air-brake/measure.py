"""Measure the episode's individually cached CosyVoice 3 narration takes."""

import argparse
from pathlib import Path

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile
from scripts.common import writejson

HERE = Path(__file__).resolve().parent
WORK = Path("work/freight-train-air-brake/voice")
STYLE = "用自然清楚的普通话讲述，像和朋友一起了解一列货车的刹车，语气平实而有好奇心"


def lines():
    return [line.strip() for line in (HERE / "narration.txt").read_text().splitlines() if line.strip()]


def voice_spec(index, line):
    return {
        "segment_id": f"line-{index:02d}",
        "text": line,
        "emotion": "explanatory",
        "emotion_intensity": 0.2,
        "emphasis_words": [],
        "speaking_rate": 1.0,
        "delivery_style": STYLE,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=int, default=1200)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    measurements = {}
    profile = load_profile()
    profile["engines"]["cosyvoice3"]["timeout_seconds"] = args.timeout
    with Synthesizer(diagnostics=WORK / "diagnostics") as synthesizer:
        for index, line in enumerate(lines(), 1):
            spec = voice_spec(index, line)
            name = spec["segment_id"]
            for attempt in range(5):
                if attempt:
                    spec["take"] = f"cv-{attempt}"
                try:
                    _, receipt = synthesizer.synthesize(spec, profile, "cosyvoice3")
                except EngineError as error:
                    print(name, attempt, error, flush=True)
                    continue
                measurements[name] = {"text": line, "samples": receipt["samples"], "take": spec.get("take")}
                writejson(HERE / "speech-measurements.json", measurements)
                print(name, receipt["samples"], flush=True)
                break
            else:
                raise RuntimeError(f"No usable CosyVoice take for {name}")


if __name__ == "__main__":
    main()
