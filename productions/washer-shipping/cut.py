from pathlib import Path
import numpy as np, json, subprocess
from scipy.io import wavfile
from mechanical_video_next import voice_quality as v,channel_narration as c
p=Path(__file__).resolve().parent
w=Path('work')/p.name
d=Path('output')/p.name
r=json.loads((w/'recorded.json').read_text())
paths=[Path(x['audio']['path']) for x in r['speech']]
if not (w/'take3.json').exists():
    (w/'take3.json').write_text(json.dumps(v.recognize_audio(paths,c.ASR),ensure_ascii=False))
R=48000
voice=np.zeros(1920);rows=[]
for x,y,file in zip(r['speech'],json.loads((w/'take3.json').read_text()),paths):
    rate,a=wavfile.read(file);assert rate==R
    if len(rows)==3:
        a=a[36000:]; y["tokens"]=y["tokens"][1:]; y["seconds"]=[t-.75 for t in y["seconds"][1:]]; x["text"]=x["text"].removeprefix("看，")
    start=len(voice)/R
    voice=np.r_[voice,a/32768.]
    rows.append(dict(text=x['text'],sha256=__import__('hashlib').sha256(file.read_bytes()).hexdigest(),start=start,end=len(voice)/R,ASR=y['text'],marks=[[k,round(start+t,3)] for k,t in zip(y['tokens'],y['seconds'])]))
    print(round(start,2),round(len(voice)/R,2),y['text'],''.join('%s%.2f'%(k,start+t) for k,t in zip(y['tokens'],y['seconds']) if k in '背颗拆运颠锈晃弹震螺留搬'))
    voice=np.r_[voice,np.zeros(6800)]
n=int(np.ceil((len(voice)+7200)/1600))
voice=np.pad(voice,(0,n*1600-len(voice)))
for l,h in [(.92,1.22),(2.76,3.01),(9.05,9.5)]:
    a,b=int(l*R),int(h*R);voice[a:b]*=1-.68*np.clip(np.minimum(np.arange(b-a),np.arange(b-a)[::-1])/470,0,1)
wavfile.write(d/'正式旁白.wav',R,(voice*32768).astype('int16'))
print(n)
(p/'voice-alignment.json').write_text(json.dumps(dict(voice=r['voice'],engine=r['actual_engine'],basis=r['synthesis_basis'],profile=r['voice_profile_sha256'],frames=n,segments=rows),ensure_ascii=False,indent=2)+'\n')
