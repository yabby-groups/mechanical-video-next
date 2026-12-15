"""Synthesize and measure the episode's original CosyVoice narration."""

import argparse
from pathlib import Path

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile
from scripts.common import writejson

HERE = Path(__file__).resolve().parent
WORK = Path("work/cyclone-dust-separator/voice")
STYLE = "用自然的普通话轻松讲述，像和朋友一起看懂木工间的一件工具，语气有好奇心"


def sections():
    return [
        paragraph.splitlines()
        for paragraph in HERE.joinpath("narration.txt").read_text().strip().split("\n\n")
    ]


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
    parser.add_argument("--timeout", type=int, default=1200, help="Maximum seconds for each local request")
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    WORK.mkdir(parents=True, exist_ok=True)
    measurements = {}
    profile = load_profile()
    profile["engines"]["cosyvoice3"]["timeout_seconds"] = args.timeout
    with Synthesizer(diagnostics=WORK / "diagnostics") as synthesizer:
        lines = (line for section in sections() for line in section)
        for index, line in enumerate(lines, 1):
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
