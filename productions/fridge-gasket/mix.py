from pathlib import Path
import numpy as np,json
from scipy.io import wavfile
p=Path(__file__).resolve().parent
d=Path('output/batches/astra-original-20/MV-013-冰箱门夹纸自检')
w=Path('work/fridge-gasket')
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
bed=(M[np.minimum(i,len(M)-1)]*(1-blend)+M[np.maximum(0,i-offset)]*blend)*.197*np.minimum(1,(len(v)/R-t)/.55)[:,None]
rng=np.random.default_rng(312)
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
# Paper sliding at the jamb, a weighty cabinet stop and a brief seal contact.
def rub(l,h,g,wobble=7):
    b,e=round(l*R),round(h*R)
    u=(t[b:e]-l)/(h-l)
    fx[b:e]+=g*noise[b:e]*np.maximum(0,np.sin(np.pi*u))**1.4*(.76+.24*np.cos(2*np.pi*wobble*u))
def close(h):
    hit(h,94,.141);hit(h+.012,183,.075);hit(h+.045,52,.092)
    rub(h-.067,h+.14,.026,2)
for k,l,h,g in [(0,.03,.51,.051),(0,.63,.87,.035),(0,.89,.98,.027),
                 (4,.43,.97,.023),(5,.10,.34,.042),(6,.67,.95,.032),
                 (7,.28,.43,.024),(7,.80,.99,.032),(9,.05,.24,.038),
                 (9,.59,.79,.04),(9,.80,.86,.022),(9,.93,1,.03),(10,.02,.21,.04)]:
    rub(at(k,l),at(k,h),g)
for k,u in [(1,.95),(3,.71),(7,.55),(9,.92)]:
    close(at(k,u))
for j in range(3):
    rub(at(8,(j+.02)/3),at(8,(j+.21)/3),.03)
    close(at(8,(j+.43)/3))
    rub(at(8,(j+.56)/3),at(8,(j+.94)/3),.028)
mix=v[:,None]*.71+bed+fx[:,None]
assert np.isfinite(mix).all()
print('peak',abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
cues=json.loads((p/'cues.json').read_text())
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
