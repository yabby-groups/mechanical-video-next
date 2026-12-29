from scipy.io import wavfile
import numpy as np
from pathlib import Path
r=48000
def load(path):
    hz,w=wavfile.read(path)
    assert hz==r and w.shape[1]==2
    return w.astype(float)/32768
v=Path('speech.wav').exists()
music=load('bed.wav')[:36*r]
t=np.arange(len(music))/r
m=music*np.clip((36-t)/.67,0,1)[:,None]*(.225 if v else .77)
fx=load('hits.wav')
for at,alt,gain in [(.53,0,.38),(2.34,1,.43),(2.93,0,.31),(6.28,0,.36),(9.51,1,.40),(31.98,0,.35),(34.70,1,.44),(35.83,0,.32)]:
    start=int(r*(2.06 if alt else .26))
    f=fx[start:start+int(r*.44)]
    a=int((at-.045)*r)
    m[a:a+len(f)]+=f[:len(m)-a]*gain
if v:
    voice=load('speech.wav')[:len(m)]
    m[:len(voice)]+=voice
wavfile.write('mix.wav',r,(np.clip(m,-.98,.98)*32767).astype('int16'))
