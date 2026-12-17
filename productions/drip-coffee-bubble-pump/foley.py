"""Generate this episode's original water and droplet sound cues."""

from array import array
from math import exp, sin, tau
from pathlib import Path
from random import Random
import wave

ROOT = Path(__file__).resolve().parents[2]
RATE = 48000


def water(t, duration, noise, strength):
    edge = min(1., t * 45, (duration-t) * 8)
    splatter = .48 + .25*sin(tau*39*t) + .17*sin(tau*89*t)
    bubble = sin(tau*(232*t - 90*t*t)) + .43*sin(tau*534*t)
    return strength * edge * (splatter*noise + .11*bubble)


def droplet(t, noise):
    return .10 * (1-exp(-t*600)) * exp(-t*47) * (
        .52*sin(tau*(970*t - 2320*t*t)) + .24*sin(tau*1824*t) + .24*noise)


def main():
    directory = ROOT / "work/drip-coffee-bubble-pump/foley"
    directory.mkdir(parents=True, exist_ok=True)
    for name, duration, style in (
        ("pour", 2.65, lambda t, n: water(t, 2.65, n, .13)),
        ("spray", .67, lambda t, n: water(t, .67, n, .11)),
        ("drip", .23, droplet),
    ):
        random = Random(1461)
        brown = 0.
        pcm = array("h")
        for i in range(round(duration * RATE)):
            white = random.uniform(-1., 1.)
            brown = .79*brown + .21*white
            pcm.append(round(32767*style(i/RATE, .61*white + .39*brown)))
        with wave.open(str(directory / f"{name}.wav"), "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(pcm.tobytes())


if __name__ == "__main__":
    main()
