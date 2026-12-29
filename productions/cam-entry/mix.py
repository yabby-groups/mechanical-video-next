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
orient,enter,under,together,turn,check=map(float,findall(r'=([0-9.]+)',(p/'timing.h').read_text()))
noise=sosfilt(butter(2,[340,3900],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(v)))
for a,b in [(0,1.28),(orient-.85,orient),(orient,enter-.35),(enter,under-.34),(under+3.45,together+.43),(turn,turn+1.59)]:
    fx+=noise*.031*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2
for a in [1.25,under-.34,together+.43,check+.42]:hit(a,355,.14);hit(a+.034,172,.09)
hit(enter-.35,1546,.08);hit(turn+1.59,1300,.086)
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
