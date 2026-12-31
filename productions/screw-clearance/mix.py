from pathlib import Path
import numpy as np,json
from scipy.io import wavfile
p=Path(__file__).resolve().parent
d=Path('output/batches/astra-original-20/MV-010-螺钉越拧板缝还在')
w=Path('work/screw-clearance')
R,a=wavfile.read(d/'正式旁白.wav')
v=a/32768.
t=np.arange(len(a))/R
master=Path('assets/audio/bgm/君哥拆机器-V7.wav')
assert __import__('hashlib').sha256(master.read_bytes()).hexdigest()=='5c2eb17207674638be801fb2e5b4afb7e0220592cf54419f038d69ff7228bfa1'
rm,M=wavfile.read(master)
assert R==rm==48000
M=M/32768.
# Overlap the correlated 6.00 and 49.6355 second bars.
offset=2094504
blend=np.clip((t-49.6355)/1.6,0,1)[:,None]
i=np.arange(len(t))
bed=(M[np.minimum(i,len(M)-1)]*(1-blend)+M[np.maximum(0,i-offset)]*blend)*.226*np.minimum(1,(len(v)/R-t)/.55)[:,None]
rng=np.random.default_rng(310)
fx=np.zeros(len(a))
def hit(at,f,g):
    b=int(at*R);s=np.arange(round(.24*R))/R
    fx[b:b+len(s)]+=g*np.exp(-25*s)*(.53*np.sin(6.283*s*f)+.28*np.sin(6.283*s*f*2.71)+.17*rng.normal(size=len(s))*np.exp(-150*s))
from scipy.signal import butter,sosfilt
noise=sosfilt(butter(2,[340,3900],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(v)))
rows=json.loads((p/'voice-alignment.json').read_text())
times=[0]+[x['start'] for x in rows['segments'][1:]]+[len(v)/R]
def at(k,u):
    return times[k]+u*(times[k+1]-times[k])
for k,x,y,turns in [(0,0,.225,2),(0,.51,.94,2),(1,.46,.89,1),(2,.20,.56,1),(3,.05,.54,1),(4,.605,.877,18),(6,.76,.96,0),(7,.4,.72,4),(8,.02,.48,2),(8,.68,.92,1),(9,.51,.96,3)]:
    l,h=at(k,x),at(k,y)
    b,e=round(l*R),round(h*R)
    u=(t[b:e]-l)/(h-l)
    phase=turns*u*u*(3-2*u)
    drag=np.sin(np.pi*u)**2
    fx[b:e]+=drag*(noise[b:e]*(.019+.008*np.cos(12.566*phase))+.014*np.sin(6.283*(155*t[b:e]+phase*68)))
for k,u in [(0,.225),(0,.94),(3,.54),(4,.97),(6,.52),(8,.48),(8,.92)]:
    hit(at(k,u),308,.115);hit(at(k,u)+.014,152,.075)
mix=v[:,None]*.71+bed+fx[:,None]
print('peak',abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
