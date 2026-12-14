"""Measure the original narration using the project's CosyVoice profile."""
import json
from pathlib import Path

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile

HERE = Path(__file__).resolve().parent


def main():
    rows = [line.strip() for line in (HERE / 'narration.txt').read_text().splitlines() if line.strip()]
    lengths, takes = {}, {}
    with Synthesizer(diagnostics=Path('work/tensioner-film/voice/diagnostics')) as synth:
        profile = load_profile()
        for i, text in enumerate(rows, 1):
            key = f'line-{i:02d}'
            segment = dict(segment_id=key, text=text, emotion='explanatory',
                           emotion_intensity=.2, emphasis_words=[], speaking_rate=1.0,
                           delivery_style='自然清楚地讲述，给变化留出观察时间')
            for attempt in range(6):
                spec = dict(segment)
                if attempt:
                    spec['take'] = f'tensioner-{attempt}'
                try:
                    _, observed = synth.synthesize(spec, profile, 'cosyvoice3')
                except EngineError as exc:
                    print(key, attempt, exc, flush=True)
                    continue
                lengths[key] = observed['samples']
                takes[key] = spec.get('take')
                print(key, lengths[key], flush=True)
                break
            else:
                raise RuntimeError(f'No usable take for {key}')
    for name, value in [('speech-samples.json', lengths), ('voice-takes.json', takes)]:
        (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
