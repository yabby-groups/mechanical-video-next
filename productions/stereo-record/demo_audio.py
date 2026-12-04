"""Original audio at the opening and its separated replay at the end."""
from array import array
from math import exp, pi, sin
from pathlib import Path
import sys
import wave

RATE = 48000
INTRO = ((.0, 0), (.7, 1), (1.4, 0), (1.4, 1))
REPLAY = ((.0, 0), (1.1, 1), (2.2, 0), (2.2, 1))


def level(t, channel):
    if not 0 <= t < .68:
        return 0.
    return min(1., 120 * t, 15 * (.68 - t)) * exp((-4 if channel else -2.6) * t)


def tone(t, channel):
    if channel:
        return .48 * level(t, channel) * (
            sin(2*pi*880*t) + .22*sin(2*pi*1504*t) + .14*sin(2*pi*2432*t))
    return .48 * level(t, channel) * (sin(2*pi*123*t) + .21*sin(2*pi*246*t))


def synthesize(path, duration, events):
    samples = array('h')
    for i in range(round(duration * RATE)):
        time = i / RATE
        for channel in range(2):
            value = sum(tone(time - onset, channel)
                        for onset, side in events if side == channel)
            samples.append(round(value * 32767))
    if sys.byteorder != 'little':
        samples.byteswap()
    with wave.open(str(path), 'wb') as output:
        output.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        output.writeframes(samples.tobytes())


if __name__ == '__main__':
    directory = Path(__file__).resolve().parent
    synthesize(directory / 'intro.wav', 2.2, INTRO)
    synthesize(directory / 'replay.wav', 3.6, REPLAY)
