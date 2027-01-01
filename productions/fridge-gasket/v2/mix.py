from pathlib import Path
import numpy as np,json
from scipy.io import wavfile
p=Path(__file__).resolve().parent
d=Path('output/batches/astra-original-20/MV-013-冰箱门夹纸自检-V2')
w=Path('work/fridge-gasket/v2')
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
t=np.arange(60*R)/R
fx=np.zeros(len(t))
def hit(at,f,g):
    b=int(at*R);s=np.arange(round(.24*R))/R
    fx[b:b+len(s)]+=g*np.exp(-25*s)*(.53*np.sin(6.283*s*f)+.28*np.sin(6.283*s*f*2.71)+.17*rng.normal(size=len(s))*np.exp(-150*s))
from scipy.signal import butter,sosfilt
noise=sosfilt(butter(2,[340,3900],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(t)))
rows=json.loads((w/'uncut.json').read_text())
times=[0]+[x['start'] for x in rows['segments'][1:]]+[60.0]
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
# Slips, stop, change of pressure, then the original multi-point test.
for l,h,g in [(.055,1.40,.059),(3.67,5.37,.049),(5.83,6.72,.036),
              (6.95,7.55,.022),(10.01,11.23,.013),(27,28.26,.019),
              (31.58,34.43,.025),(35.77,36.82,.021)]:
    rub(l,h,g)
for k,l,h,g in [(2,.28,.43,.024),(2,.80,.99,.032),(6,.05,.24,.038),
                 (6,.59,.79,.04),(6,.80,.86,.022),(6,.93,1,.03),(7,.02,.21,.04)]:
    rub(at(k,l),at(k,h),g)
for k,u in [(2,.55),(6,.92)]:
    close(at(k,u))
hit(27.69,110,.045)
for j in range(3):
    rub(at(5,(j+.02)/3),at(5,(j+.21)/3),.03)
    close(at(5,(j+.43)/3))
    rub(at(5,(j+.56)/3),at(5,(j+.94)/3),.028)
# Return to the actual light-pull instruction following the applied-pressure example.
old=json.loads((p.parent/'cues.json').read_text())
cues=[[0,'冰箱门夹不住纸'],[1.40,'就得换胶条？'],
      [3.47,'你看，上面一拉就出来'],[5.9,'下面却有点拽手'],
      [7.75,'先别急着换'],[9.41,'要是门没对正'],[10.8,'下边已经压紧了'],
      [12.42,'上边还留着一道缝']]
cues+=[[round(t-49.887625+times[2],3),s] for t,s in old if 49.86<t<58.76]
cues+=[[23.09,'为什么得松手？'],[24.36,'看这段空心胶条'],[26.32,'你拿手一压'],
       [27.5,'它就扁了'],[28.66,'原来松的地方'],[29.86,'也可能把纸夹住'],
       [31.39,'这时候再抽纸'],[32.86,'两面都有摩擦'],[34.62,'你手上多使的那点劲儿'],
       [36.68,'也算进去了']]
cues+=[[round(t-58.789291666666664+times[5],3),s] for t,s in old if t>58.76]
# Cut low-level room tone only; do not interrupt the music bed.
def retime(x):
    return x-max(0,min(.6,x-2.70))-max(0,min(.3,x-9.00))
cues=[[round(retime(t),3),s] for t,s in cues]
fx=np.r_[fx[:129600],fx[158400:432000],fx[446400:]][:len(v)]
mix=v[:,None]*.71+bed+fx[:,None]
assert np.isfinite(mix).all()
print('peak',abs(mix).max())
wavfile.write(d/'正式混音.wav',R,(32767*np.clip(mix,-.986,.986)).astype('int16'))
(p/"cues.json").write_text(json.dumps(cues,ensure_ascii=False,indent=1)+"\n")
def stamp(t):
    ms=round(t*1000);return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
out='\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i,((a,x),(b,_)) in enumerate(zip(cues,cues[1:]+[(len(v)/R-.06,'')])))
(p/'正式字幕.srt').write_text(out)
