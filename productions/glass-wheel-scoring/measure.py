"""Measure the episode's CosyVoice takes on the channel PCM clock."""
import json
from pathlib import Path

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile


HERE = Path(__file__).resolve().parent
WORK = Path("work/glass-wheel-scoring/voice")


def main():
    sentences = (HERE / "narration.txt").read_text().splitlines()
    segment_rows = [dict(segment_id=f"line-{i+1:02d}", text=line,
                         emotion="explanatory", emotion_intensity=.2,
                         emphasis_words=[], speaking_rate=1.0,
                         delivery_style="清楚平稳地讲因果，短语之间自然衔接")
                    for i, line in enumerate(sentences)]
    lengths = {}
    takes = {}
    with Synthesizer(diagnostics=WORK / "diagnostics") as service:
        profile = load_profile()
        for segment in segment_rows:
            key = segment["segment_id"]
            for attempt in range(6):
                specification = dict(segment)
                if attempt:
                    specification["take"] = f"scoring-{attempt}"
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
        (HERE / filename).write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
