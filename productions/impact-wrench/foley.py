"""Original synthesized mechanical sounds, placed on an explicit time clock."""

from pathlib import Path
import wave

import numpy as np

RATE = 48000
HERE = Path(__file__).resolve().parent


def save(path, samples):
    samples = np.asarray(samples, dtype=np.float64)
    pcm = np.asarray(np.clip(samples, -0.98, 0.98) * 32767, dtype="<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(pcm.tobytes())


def impact(seed=17, duration=0.115):
    """Short inharmonic metal hit with a noisy transient and decaying ring."""
    time = np.arange(round(RATE * duration)) / RATE
    noise = np.random.default_rng(seed).normal(0, 1, len(time))
    attack = noise * np.exp(-time * 950) * 0.27
    ring = sum(amplitude * np.sin(2 * np.pi * frequency * time) * np.exp(-time * decay)
               for frequency, amplitude, decay in [(1250, .23, 65), (2380, .16, 83),
                                                     (3970, .09, 115), (6100, .04, 135)])
    return attack + ring


def torque_click():
    """A single dry click followed by a small resonant tail."""
    time = np.arange(round(RATE * .095)) / RATE
    noise = np.random.default_rng(36).normal(0, 1, len(time))
    return (noise * np.exp(-time * 1250) * .36
            + .18 * np.sin(2 * np.pi * 2200 * time) * np.exp(-time * 105))


def motor(duration, start_hz=115, end_hz=135, gain=.12):
    """Motor bed with a smooth pitch transition, including short fades."""
    time = np.arange(round(RATE * duration)) / RATE
    if not len(time):
        return time
    progress = np.clip(time / max(duration, 1 / RATE), 0, 1)
    phase = 2 * np.pi * (start_hz * time + .5 * (end_hz - start_hz) * time * progress)
    signal = (np.sin(phase) + .38 * np.sin(2 * phase) + .18 * np.sin(3 * phase))
    envelope = np.minimum(1, np.minimum(time / .04, (duration - time) / .06))
    return gain * signal * np.clip(envelope, 0, 1)


def impact_train(duration, offsets, gain=.75):
    """Place each collision at its supplied zero-based time in seconds."""
    output = np.zeros(round(duration * RATE), dtype=np.float64)
    for index, offset in enumerate(offsets):
        start = round(offset * RATE)
        if start < 0 or start >= len(output):
            raise ValueError(f"Impact offset outside track: {offset}")
        hit = impact(seed=17 + index % 7) * gain
        count = min(len(hit), len(output) - start)
        output[start:start + count] += hit[:count]
    return output


if __name__ == "__main__":
    save(HERE / "impact-metal.wav", impact())
    save(HERE / "torque-click.wav", torque_click())
