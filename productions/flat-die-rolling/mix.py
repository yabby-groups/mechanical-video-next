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
travel,traverse,macro,press,flow,finish=map(float,findall(r'=([0-9.]+)',(p/'timing.h').read_text()))
noise=sosfilt(butter(2,[350,3500],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(v)))
for a,b,g in [(0,travel-.24,.043),(traverse-.55,macro,.035),(macro,flow,.029),(flow+.64,finish-2.1,.023)]:
    fx+=noise*g*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2*(.86+.14*np.sin(174*t))
for a in [.11,traverse-.25,press+.04,finish-2.84]:
    hit(a,290,.13);hit(a+.018,1480,.048)
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
