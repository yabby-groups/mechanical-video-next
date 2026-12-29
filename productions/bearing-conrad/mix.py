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
hit(.59,1260,.112);hit(5.12,900,.077)
for j in range(1,8):hit(6.95+(j+.5)*.43125,1490+j*71,.064)
hit(11.76,650,.043);hit(23.86,2050,.11);hit(23.90,890,.06)
from scipy.signal import butter,sosfilt
noise=sosfilt(butter(2,[560,3590],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(v)))
for a,b,g in [(1.3,2.46,.019),(3.16,4.1,.017),(10.5,11.7,.016),(12.24,14.02,.022),(24,29.09,.012)]:
    fx+=noise*g*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2*(.8+.2*np.sin(79*t))
mix=v[:,None]*.71+bed+fx[:,None]
print(abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=[(0,'钢球比缝大'),(1.22,'怎么装进轴承的？'),(3,'把内圈往旁边一推'),(4.86,'另一边，就空出来了'),(6.96,'钢球从宽的这边放进去'),(9.02,'先挤在一块儿'),(10.46,'等内圈回到正中'),(12.19,'再把球沿着滚道拨开'),(14.55,'那它们怎么不掉出来？'),(16.66,'看切面'),(18,'两边各有一道沟'),(19.91,'钢球的肚子，就藏在沟里'),(22.4,'最后装上保持架'),(24.49,'轴承转起来'),(25.68,'钢球各走各的'),(27.15,'彼此还隔着一段距离')]
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
