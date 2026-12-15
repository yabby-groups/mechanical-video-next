"""Direct and measure the new recordings using the existing CosyVoice cache."""

from pathlib import Path

from mechanical_video_next.voice_engines import Synthesizer, load_profile
from scripts.common import writejson

HERE = Path(__file__).resolve().parent
DIRECTION = [
    ("curious", .36, ["半路", "这只桶"], 1.00, "跟着木屑走到一半突然发现不对，提问留一点空气。"),
    ("neutral", .24, ["旁边", "中间"], 1.06, "像指给身边的人看，前后两根管分清楚。"),
    ("confident", .24, ["贴着筒壁", "转了个弯"], 1.06, "轻声引导视线，转弯处自然加一点力。"),
    ("excited", .37, ["往下绕", "折回中心"], 1.03, "先下后上，在折回之前轻微停顿，让变方向听得出来。"),
    ("explanatory", .32, ["急转弯", "外壁"], 1.05, "给撞壁一个轻重心，最后一句顺着木屑落下。"),
    ("curious", .35, ["另一条路", "细粉"], 1.03, "桶里先落定，中间转出新的发现，细粉往哪走说清楚。"),
    ("confident", .23, ["纤维之间", "还有事做"], 1.04, "像在近处仔细观察，结尾稍带生活化的笑意。"),
    ("explanatory", .24, ["阻力会增加", "提前落桶"], 1.06, "平实地说出使用中的取舍，两半句各有重点。"),
    ("reflective", .26, ["两处", "细灰"], 1.13, "回到手边的木工活，列出两处结果，最后轻轻落下来。"),
]
SELECTED_TAKES = {2: "pace-1", 3: "pace-1", 4: "pace-3", 7: "pace-2", 9: "pace-3"}


def segments():
    text = HERE.joinpath("narration.txt").read_text().strip().split("\n\n")
    for index, (line, (emotion, intensity, emphasis, rate, style)) in enumerate(
        zip(text, DIRECTION, strict=True), 1
    ):
        spec = dict(segment_id=f"v2-{index:02}", text=line, emotion=emotion,
                    emotion_intensity=intensity, emphasis_words=emphasis, speaking_rate=rate,
                    delivery_style="自然口语的普通话，克制，像在木工间向朋友介绍。 " + style)
        if index in SELECTED_TAKES:
            spec["take"] = SELECTED_TAKES[index]
        yield spec


def main():
    measurements = {}
    with Synthesizer(diagnostics=Path("work/cyclone-v2/voice")) as synthesizer:
        for spec in segments():
            _, receipt = synthesizer.synthesize(spec, load_profile(), "cosyvoice3")
            measurements[spec["segment_id"]] = receipt["samples"]
            print(spec["segment_id"], receipt["samples"], flush=True)
    writejson(HERE / "speech-measurements.json", measurements)


if __name__ == "__main__":
    main()
