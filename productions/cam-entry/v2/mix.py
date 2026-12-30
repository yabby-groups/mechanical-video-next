from pathlib import Path
import numpy as np,json
from scipy.io import wavfile
p=Path(__file__).resolve().parent
d=Path('output/batches/astra-5-v2/01-偏心扣-V2')
w=Path('work/cam-entry/v2')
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
for k,a,b in [(0,0,.145),(0,.2,.31),(0,.31,.57),(0,.68,.93),(1,.12,.91),(2,.59,.94),(3,.06,.26),(3,.58,.78),(3,.79,.98),(4,.24,.45),(4,.48,.92),(6,.42,.97),(7,.72,.97),(8,.25,.68),(8,.69,.96),(9,.08,.39)]:
    l,h=at(k,a),at(k,b)
    fx+=noise*.024*np.sin(np.pi*np.clip((t-l)/(h-l),0,1))**2
for k,u in [(0,.145),(0,.93),(1,.91),(2,.94),(3,.26),(4,.45),(5,.22),(7,.97),(8,.96),(9,.39)]:
    hit(at(k,u),355,.14);hit(at(k,u)+.034,172,.09)
for k,u in [(0,.57),(4,.92),(6,.97),(9,.39)]:hit(at(k,u),1300,.085)
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音-V2.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
