"""Measure the sentences that change in the quartz clock recut."""
import json
from pathlib import Path

from mechanical_video_next.voice_engines import EngineError, Synthesizer, load_profile
from scripts.common import writejson

HERE = Path(__file__).resolve().parent
WORK = Path("work/quartz-wall-clock/revision")
LINES = {
    'dial-1': '看石英钟这根红色秒针。',
    'dial-2': '里面的电机转半圈，秒针却只走六度。它怎么知道什么时候该转？',
    'reveal-1': '齿轮把半圈缩成一格。电池供能，发号施令的是这块电路。',
    'divider-2': '输入走完两个周期，输出只走完一个。',
    'divider-3': '连续减半十五次，就是每秒一个周期。',
    'sweep-1': '跳秒和扫秒，放在一起走三秒。',
    'sweep-2': '左边跳三大步，右边走小步，最后都走了三格。',
}


def main():
    original = json.loads((HERE/'voice_direction.json').read_text())
    profile = load_profile()
    progress = WORK/'speech.json'
    sizes = json.loads(progress.read_text()) if progress.exists() else {}
    with Synthesizer(diagnostics=WORK/'voice-diagnostics') as service:
        for row in original['segments']:
            key = row['segment_id']
            if key not in LINES or key in sizes:
                continue
            spec = dict(row, text=LINES[key])
            spec.pop('take', None)
            for attempt in range(6):
                if attempt:
                    spec['take'] = f'recut-{attempt}'
                try:
                    _, receipt = service.synthesize(spec, profile, 'cosyvoice3')
                    break
                except EngineError as exc:
                    print(key, attempt, exc, flush=True)
            else:
                raise RuntimeError(f'Unable to measure {key}')
            sizes[key] = dict(samples=receipt['samples'], take=spec.get('take'))
            writejson(progress, sizes)
            print(key, sizes[key], flush=True)


if __name__ == '__main__':
    main()
