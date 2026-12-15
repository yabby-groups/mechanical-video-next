"""Synthesize original wood contacts from noise and a quiet container resonance."""

import math
from pathlib import Path
import random
import struct
import wave


def write_contact(path, seed, times, resonance):
    rate = 48000
    rng = random.Random(seed)
    filtered = 0.0
    frames = bytearray()
    for i in range(int(rate * (times[-1] + .25))):
        t = i / rate
        noise = rng.uniform(-1, 1)
        filtered = .66 * filtered + .34 * noise
        value = 0.0
        for n, start in enumerate(times):
            age = t - start
            if age >= 0:
                attack = min(1, age / .006)
                thud = math.sin(math.tau * resonance * age) * math.exp(-58 * age)
                scrape = (noise - .55*filtered) * math.exp(-35 * age)
                value += .20 * attack * (.57*scrape + .38*thud) / (1 + n*.52)
        frames.extend(struct.pack("<h", round(value * 32767)))
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(frames)


def main():
    here = Path(__file__).resolve().parent
    write_contact(here / "wood-on-cone.wav", 8, (0, .042, .087), 730)
    write_contact(here / "wood-in-drum.wav", 17, (0, .052, .119, .208, .331), 298)


if __name__ == "__main__":
    main()
