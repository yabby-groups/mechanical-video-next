from pathlib import Path
import numpy as np, json, subprocess
from scipy.io import wavfile
from mechanical_video_next import voice_quality as v,channel_narration as c
p=Path(__file__).resolve().parent
w=Path('work')/p.name
d=Path('output')/p.name
r=json.loads((w/'recorded.json').read_text())
paths=[Path(x['audio']['path']) for x in r['speech']]
paths[0]=Path((w/'open.log').read_text().split()[-1])
r['speech'][0]['text']=(p/'narration.txt').read_text().splitlines()[0]
if not (w/'take4.json').exists():
    (w/'take4.json').write_text(json.dumps(v.recognize_audio(paths,c.ASR),ensure_ascii=False))
R=48000
voice=np.zeros(1920);rows=[]
for x,y,file in zip(r['speech'],json.loads((w/'take4.json').read_text()),paths):
    rate,a=wavfile.read(file);assert rate==R
    if len(rows)==2:
        x["text"]=(p/'narration.txt').read_text().splitlines()[2]
        a=a.copy();a[:57000]=0
        y['tokens']=y['tokens'][4:];y['seconds']=y['seconds'][4:]
    start=len(voice)/R
    voice=np.r_[voice,a/32768.]
    rows.append(dict(text=x['text'],sha256=__import__('hashlib').sha256(file.read_bytes()).hexdigest(),start=start,end=len(voice)/R,ASR=y['text'],marks=[[k,round(start+t,3)] for k,t in zip(y['tokens'],y['seconds'])]))
    print(round(start,2),round(len(voice)/R,2),y['text'],''.join('%s%.2f'%(k,start+t) for k,t in zip(y['tokens'],y['seconds']) if k in '差圆箭孔转插底开杆紧拧卡拔'))
    voice=np.r_[voice,np.zeros(6800)]
n=int(np.ceil((len(voice)+7200)/1600))
voice=np.pad(voice,(0,n*1600-len(voice)))
wavfile.write(d/'正式旁白.wav',R,(voice*32768).astype('int16'))
print(n)
(p/'voice-alignment.json').write_text(json.dumps(dict(voice=r['voice'],engine=r['actual_engine'],basis=r['synthesis_basis'],profile=r['voice_profile_sha256'],frames=n,segments=rows),ensure_ascii=False,indent=2)+'\n')
