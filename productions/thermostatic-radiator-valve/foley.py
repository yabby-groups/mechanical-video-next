"""Render the episode's nonmusical Foley as mono 48 kHz WAV."""

from argparse import ArgumentParser
from hashlib import sha256
from math import exp, log10, sqrt, tanh, tau
from pathlib import Path
from random import Random
from struct import pack, unpack
import json
import subprocess
import wave

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "work/thermostatic-radiator-valve/foley"
RATE = 48_000
FPS = 30
RAIL = ("freesound-547838-hq.mp3", "e65e613b461a61dc9cb1594284f61203b0bdc120f27d30da783196318cee853f")
PIPE = ("freesound-648946-hq.mp3", "b6efa1982924ead5ee444047b86d352508d4eef326bc3212e300efd5ca30acf9")

# Each entry is a gentle rise, a soft fall and a relative level. Overlapping
# swells suggest uneven friction. There is no ratchet or impact in the turn.
RIDGES = ((.04, .085, .39, .70), (.23, .13, .35, 1.00), (.49, .10, .48, .77))
FOLDS = ((.02, .11, .24, .45), (.12, .09, .27, .64), (.32, .13, .31, 1.00),
         (.51, .08, .39, .80), (.70, .08, .18, .54), (.86, .03, .13, .24))


def ease(position):
    position = max(0., min(1., position))
    return position * position * (3. - 2. * position)


def ripple(position, shape):
    return sum(level * ease((position - start) / rise)
               * (1. - ease((position - start - rise) / fall))
               for start, rise, fall, level in shape)


def noise_bands(rng, cutoffs, count):
    """Run parallel one-pole filters on the same aperiodic excitation."""
    values = [0.] * len(cutoffs)
    rates = [1. - exp(-tau * cutoff / RATE) for cutoff in cutoffs]
    for _ in range(count):
        noise = rng.uniform(-1., 1.)
        for index, rate in enumerate(rates):
            values[index] += rate * (noise - values[index])
        yield values


def knob(count):
    for index, (body, rub, grain, variation) in enumerate(
            noise_bands(Random(5243), (320, 1_150, 4_000, 33), count)):
        position = index / count
        motion = ripple(position, RIDGES)
        end = 1. - ease((position - .79) / .20)
        yield motion * end * (1. + .18 * variation) * (
            .81 * (rub - body) + .22 * (grain - rub) + .18 * (body - variation))


def flow_envelope(position, opening):
    gap_change = ease((position - .14) / .60)
    flow = gap_change if opening else 1. - gap_change
    edges = ease(position / .12) * (1. - ease((position - .76) / .23))
    return edges * (.21 + .79 * flow), flow


def water(count, opening):
    for index, (floor, wall, stream, texture, variation) in enumerate(
            noise_bands(Random(8919), (72, 350, 1_550, 2_950, 21), count)):
        position = index / count
        envelope, flow = flow_envelope(position, opening)
        yield envelope * (1. + .39 * variation) * (
            .73 * (wall - floor) + .38 * (stream - wall) + .11 * flow * (texture - stream))


def curtain(count):
    for index, (floor, body, folds, thread, variation) in enumerate(
            noise_bands(Random(7119), (120, 530, 1_650, 5_200, 35), count)):
        position = index / count
        motion = ripple(position, FOLDS)
        edges = ease(position / .04) * (1. - ease((position - .87) / .12))
        yield motion * edges * (1. + .42 * variation) * (
            .83 * (body - floor) + .62 * (folds - body) + .29 * (thread - folds))


def recording(asset, start, length, filters):
    name, expected = asset
    path = OUTPUT / "source" / name
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Missing or changed CC0 source: {path}")
    payload = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-ss", f"{start:.5f}", "-i", path,
        "-t", f"{length:.5f}", "-af", filters, "-ar", str(RATE), "-ac", "1",
        "-c:a", "pcm_f32le", "-f", "f32le", "-",
    ])
    return unpack(f"<{len(payload) // 4}f", payload)


def loudness(samples):
    return sqrt(sum(value * value for value in samples) / len(samples))


def add_recording(synthesized, recorded, relative):
    scale = relative * loudness(synthesized) / loudness(recorded)
    return [a + scale * b for a, b in zip(synthesized, recorded, strict=True)]


def wet_water(count, opening):
    # The recording conveys water inside a pipe. Timing and the level change
    # are authored to the animation, so both directions use the same texture.
    raw = recording(PIPE, 1.2, count / RATE, "highpass=f=120,lowpass=f=1450")
    if len(raw) != count:
        raise ValueError("Unexpected duration in the pipe recording")
    placed = [value * flow_envelope(index / count, opening)[0]
              for index, value in enumerate(raw)]
    return add_recording(list(water(count, opening)), placed, 1.15)


def wet_curtain(count):
    seconds = count / RATE
    # Use the first pull, starting just before cloth and sliders move. Slow
    # it slightly and round off the peaks so the fabric leads the rail.
    raw = recording(RAIL, .235, seconds, "highpass=f=210,lowpass=f=2900,atempo=0.68")
    placed = []
    for index, value in enumerate(raw):
        t = index / RATE
        edges = ease(t / .038) * (1. - ease((t - min(.50, seconds * .72)) / min(.16, seconds * .22)))
        placed.append(tanh(value / .035) * edges)
    placed.extend([0.] * (count - len(placed)))
    return add_recording(list(curtain(count)), placed, .67)


def write_wav(path, samples, target_peak):
    peak = max(abs(value) for value in samples)
    pcm = [round(32_767 * target_peak * value / peak) for value in samples]
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        output.writeframes(pack(f"<{len(pcm)}h", *pcm))
    rms = sqrt(sum(value ** 2 for value in pcm) / len(pcm)) / 32_768
    return {
        "path": str(path.relative_to(ROOT)),
        "sha256": sha256(path.read_bytes()).hexdigest(),
        "frames": len(pcm) // (RATE // FPS),
        "peak_dbfs": round(20 * log10(max(abs(value) for value in pcm) / 32_768), 2),
        "rms_dbfs": round(20 * log10(rms), 2),
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--knob-frames", type=int, default=21)
    parser.add_argument("--flow-frames", type=int, default=38)
    parser.add_argument("--curtain-frames", type=int, default=33)
    parser.add_argument("--recorded", action="store_true",
                        help="Also mix in the two available CC0 recordings")
    args = parser.parse_args()
    if not all(6 <= value <= 120 for value in (
            args.knob_frames, args.flow_frames, args.curtain_frames)):
        parser.error("Each cue needs 6–120 frames at 30 fps")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cues = [
        ("knob-turn", args.knob_frames, .085, knob),
        ("flow-down", args.flow_frames, .065, lambda count: water(count, False)),
        ("flow-up", args.flow_frames, .065, lambda count: water(count, True)),
        ("curtain-draw", args.curtain_frames, .105, curtain),
    ]
    if args.recorded:
        cues += [
            ("flow-down-cc0", args.flow_frames, .065, lambda count: wet_water(count, False)),
            ("flow-up-cc0", args.flow_frames, .065, lambda count: wet_water(count, True)),
            ("curtain-draw-cc0", args.curtain_frames, .105, wet_curtain),
        ]
    for name, frames, peak, synthesize in cues:
        samples = list(synthesize(frames * RATE // FPS))
        result = write_wav(OUTPUT / f"{name}.wav", samples, peak)
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
