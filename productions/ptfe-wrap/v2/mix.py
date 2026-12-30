from pathlib import Path
import numpy as np,json
from scipy.io import wavfile
p=Path(__file__).resolve().parent
d=Path('output/batches/astra-5-v2/05-生料带-V2')
w=Path('work/ptfe-wrap/v2')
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
for k,x,y,g in [(0,.05,.68,.024),(0,.35,.7,.039),(1,.02,.98,.018),(2,.38,.99,.022),(4,.12,.96,.017),(5,.16,.73,.017),(5,.53,.95,.037),(8,.15,.59,.015),(9,0,.57,.022)]:
    a,b=at(k,x),at(k,y)
    fx+=noise*g*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2*(.72+.28*np.sin(41*t))
hit(at(8,.56),510,.065)
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音-V2.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
