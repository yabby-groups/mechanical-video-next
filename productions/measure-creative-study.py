"""Measure these episodes with their actual directed CosyVoice takes."""
import json
from pathlib import Path
import sys

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile


DELIVERY = {
    "opening": ("curious", "先呈现场景，在发现异常的两个短语之间轻轻停一下"),
    "compare": ("explanatory", "把比较的两处各说完整，让名词和方向清晰"),
    "ending": ("explanatory", "速度略松，最后一句说完整后自然落下"),
}


def main():
    with Synthesizer(diagnostics=Path("work/creative-study/voice")) as service:
        profile = load_profile()
        for name in sys.argv[1:]:
            episode = Path("productions") / name
            lines = (episode / "narration.txt").read_text().splitlines()
            result = {}
            for number, line in enumerate(lines, 1):
                key = f"line-{number:02d}"
                role = "opening" if number == 1 else "ending" if number == len(lines) else "compare"
                emotion, delivery = DELIVERY[role]
                segment = dict(segment_id=key, text=line, speaking_rate=1.0,
                               emotion=emotion, delivery_style=delivery, emotion_intensity=.2, emphasis_words=[])
                for attempt in range(5):
                    directed = dict(segment)
                    if attempt:
                        directed["take"] = f"creative-{attempt}"
                    try:
                        _, timing = service.synthesize(directed, profile, "cosyvoice3")
                    except EngineError as exc:
                        print(name, key, attempt, exc, flush=True)
                        continue
                    result[key] = {"direction": directed, "samples": timing["samples"]}
                    print(name, key, timing["samples"], flush=True)
                    break
                else:
                    raise RuntimeError(f"No usable take for {name} {key}")
            (episode / "speech-timing.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
