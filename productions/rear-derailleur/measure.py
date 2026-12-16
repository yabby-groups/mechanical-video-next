"""Synthesize the approved narration in natural sentence units."""

import re
from pathlib import Path

from mechanical_video_next.voice_engines import Synthesizer, load_profile
from scripts.common import ROOT, filehash, writejson

HERE = Path(__file__).resolve().parent
WORK = ROOT / "work" / HERE.name
OUTPUT = WORK / "speech-measurements.json"


def segments():
    text = HERE.joinpath("narration.txt").read_text(encoding="utf-8")
    sentences = re.findall(r"[^。！？\n]+[。！？]", text)
    if "".join(sentences) != text.replace("\n", ""):
        raise ValueError("Sentence segmentation must preserve the approved narration.")
    for index, sentence in enumerate(sentences, 1):
        yield {
            "segment_id": f"rear-{index:02}",
            "text": sentence,
            "emotion": "explanatory",
            "emotion_intensity": 0.28,
            "emphasis_words": [],
            "speaking_rate": 1.0,
            "delivery_style": "自然口语，像在工作台旁指给朋友看。",
        }


def main():
    results = {}
    profile = load_profile()
    with Synthesizer(diagnostics=WORK / "voice") as synthesizer:
        for spec in segments():
            wav, receipt = synthesizer.synthesize(spec, profile, "cosyvoice3")
            samples = receipt["samples"]
            results[spec["segment_id"]] = {
                "text": spec["text"],
                "samples": samples,
                "wav": str(wav),
                "sha256": filehash(wav),
            }
            print(spec["segment_id"], samples, spec["text"], flush=True)
    writejson(OUTPUT, results)


if __name__ == "__main__":
    main()
