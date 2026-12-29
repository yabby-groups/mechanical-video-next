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
hit(10.46,885,.066);hit(14.01,765,.054);hit(15.67,1923,.052)
from scipy.signal import butter,sosfilt
noise=sosfilt(butter(2,[1900,7500],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(v)))
for a,b,g in [(0,1.58,.024),(1.9,3.3,.018),(3.7,8.7,.028),(10,13.4,.018),(13.55,15.56,.024),(14.81,15.56,.046)]:
    fx+=noise*g*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2*(.72+.28*np.sin(41*t))
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=[(0,'生料带'),(.76,'顺时针缠，还是逆时针缠？'),(2.86,'先看你站哪边'),(4.03,'把管口对着自己'),(5.4,'常见的右旋金属管螺纹'),(7.69,'顺时针缠'),(8.78,'看这截带尾'),(9.92,'拧上接头'),(10.98,'里面的螺纹顺着带尾擦过去'),(13.42,'要是反着缠'),(14.36,'就容易把它掀起来'),(15.74,'缠完，迎着管口看一眼'),(18.06,'螺纹上要包住'),(19.44,'管口可别让带子挡住了')]
cues=[(0 if i==0 else (1.03 if i==1 else t+.48),s) for i,(t,s) in enumerate(cues)]
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
