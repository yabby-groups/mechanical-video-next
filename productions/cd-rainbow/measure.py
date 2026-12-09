"""Measure the directed CosyVoice takes before placing them on the edit."""
import json
from pathlib import Path

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile


EPISODE = Path(__file__).resolve().parent
WORK = Path("work/cd-rainbow/voice")


def main():
    sentences = (EPISODE / "narration.txt").read_text().splitlines()
    beats = json.loads((EPISODE / "voice-beats.json").read_text())["beats"]
    lengths = {}
    takes = {}
    with Synthesizer(diagnostics=WORK / "diagnostics") as service:
        profile = load_profile()
        for index, (line, beat) in enumerate(zip(sentences, beats, strict=True), 1):
            key = f"line-{index:02d}"
            segment = dict(beat, segment_id=key, text=line, speaking_rate=1.0)
            for attempt in range(5):
                specification = dict(segment)
                if attempt:
                    specification["take"] = f"cd-{attempt}"
                try:
                    _, observed = service.synthesize(specification, profile, "cosyvoice3")
                except EngineError as exc:
                    print(key, attempt, exc, flush=True)
                    continue
                lengths[key] = observed["samples"]
                takes[key] = specification.get("take")
                print(key, lengths[key], flush=True)
                break
            else:
                raise RuntimeError(f"No usable take for {key}")
    for filename, data in (("speech-samples.json", lengths), ("voice-takes.json", takes)):
        (EPISODE / filename).write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
