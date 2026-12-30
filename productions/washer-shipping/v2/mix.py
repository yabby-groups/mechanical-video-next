from pathlib import Path
import numpy as np,json
from scipy.io import wavfile
p=Path(__file__).resolve().parent
d=Path('output/batches/astra-5-v2/03-洗衣机运输螺栓-V2')
w=Path('work/washer-shipping/v2')
R,a=wavfile.read(d/'正式旁白-V2.wav')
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
rng=np.random.default_rng(205)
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
noise=sosfilt(butter(2,[100,1200],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(v)))
for k,x,y,g in [(0,0,.36,.043),(1,0,.43,.027),(3,.04,.46,.025),(4,.04,.44,.037),(4,.58,.96,.03),(5,.36,1,.027),(7,.28,.94,.014),(8,.13,.98,.042),(10,.07,.29,.044),(10,.29,.48,.031)]:
    a,b=at(k,x),at(k,y)
    fx+=noise*g*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2*(.85+.15*np.sin(41*t))
for k,u in [(3,.46),(10,.07),(10,.29),(10,.48),(10,.87)]:hit(at(k,u),575,.084)
for u in [.22,.76]:hit(at(4,u),142,.077)
for k,x,y in [(0,0,.24),(8,.26,.85)]:
    for a in np.arange(at(k,x),at(k,y),.275):hit(a,244,.047)
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音-V2.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
