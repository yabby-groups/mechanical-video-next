"""Synthesize the original impact and glass transients for this film."""
from array import array
from math import exp, pi, sin
from pathlib import Path
from random import Random
import wave

RATE = 48000
FOLDER = Path(__file__).with_suffix("")


def write(name, duration, strikes):
    rng = Random(48)
    noise = 0
    samples = array("h")
    for i in range(round(RATE*duration)):
        t = i/RATE
        new_noise = rng.uniform(-1,1)
        detail = new_noise-.83*noise
        noise = new_noise
        value = 0
        for onset, gain, decay, tones, rasp in strikes:
            age = t-onset
            if age < 0:
                continue
            ringing = sum(weight*sin(2*pi*pitch*age) for pitch,weight in tones)
            value += gain*exp(-decay*age)*min(1,age*2400)*(ringing+rasp*detail)
        samples.append(round(32767*max(-1,min(1,value))))
    with wave.open(str(FOLDER/(name+".wav")),"wb") as output:
        output.setparams((1,2,RATE,0,"NONE","not compressed"))
        output.writeframes(samples.tobytes())


def main():
    FOLDER.mkdir(exist_ok=True)
    write("hammer",.36,[(0,.25,39,[(220,.55),(620,.32),(1403,.13)],.23)])
    glass = [(1237,.34),(2811,.32),(4767,.17)]
    write("snap",.55,[(0,.26,72,glass,.48),(.021,.15,57,glass,.55),
                     (.087,.10,42,glass,.38),(.162,.053,28,glass,.42)])
    write("pane",.74,[(0,.27,54,glass,.56),(.027,.19,56,glass,.57),
                      (.081,.145,35,glass,.53),(.163,.10,42,glass,.45),
                      (.24,.096,34,glass,.45),(.345,.063,26,glass,.45),
                      (.433,.035,21,glass,.49)])


if __name__ == "__main__":
    main()
