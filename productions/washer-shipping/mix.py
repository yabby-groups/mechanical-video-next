from pathlib import Path
import numpy as np,json
from scipy.io import wavfile
p=Path(__file__).resolve().parent
d=Path('output')/p.name
w=Path('work')/p.name
R,a=wavfile.read(d/'正式旁白.wav')
v=a/32768.
t=np.arange(len(a))/R
M=wavfile.read('assets/audio/bgm/君哥拆机器-V7.wav')[1][:len(a)]/32768.
bed=M*.226*np.minimum(1,(len(v)/R-t)/.55)[:,None]
rng=np.random.default_rng(205)
fx=np.zeros(len(a))
def hit(at,f,g):
    b=int(at*R);s=np.arange(round(.24*R))/R
    fx[b:b+len(s)]+=g*np.exp(-25*s)*(.53*np.sin(6.283*s*f)+.28*np.sin(6.283*s*f*2.71)+.17*rng.normal(size=len(s))*np.exp(-150*s))
from scipy.signal import butter,sosfilt
from re import findall
trip,spin,spring,lock,remove,save=map(float,findall(r'=([0-9.]+)',(p/'timing.h').read_text()))
noise=sosfilt(butter(2,[100,1200],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(v)))
for a,b,g in [(0,1.8,.027),(2.58,3.85,.041),(3.85,trip,.039),(spin,lock,.026),(lock,remove,.055),(remove+.54,remove+2.12,.052),(remove+2.12,save,.039)]:
    fx+=noise*g*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2*(.85+.15*np.sin(41*t))
for a in [2.6,3.88,remove+.54,remove+2.12,save]:hit(a,575,.084)
for a in np.arange(trip,spin-.3,2.3):hit(a,142,.068)
for a in np.arange(lock,remove-.3,.265):hit(a,244,.048)
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
