from pathlib import Path
import numpy as np, json, subprocess
from scipy.io import wavfile
from mechanical_video_next import voice_quality as v,channel_narration as c
p=Path(__file__).resolve().parent
w=Path('work/pullout-counterweight')
d=Path('output/batches/astra-original-20/MV-011-抽拉龙头差一截')
r=json.loads((w/'recorded.json').read_text())
paths=[Path(x['audio']['path']) for x in r['speech']]
for line in (w/"take.log").read_text().splitlines():
    i,path=line.split()
    if int(i)==8:continue
    paths[int(i)-1]=Path(path)
    r["speech"][int(i)-1]["text"]=(p/"narration.txt").read_text().splitlines()[int(i)-1]
if not (w/'asr-local.json').exists():
    (w/'asr-local.json').write_text(json.dumps(v.recognize_audio(paths,c.ASR),ensure_ascii=False))
R=48000
voice=np.zeros(1920);rows=[]
for x,y,file in zip(r['speech'],json.loads((w/'asr-local.json').read_text()),paths):
    if len(paths)==9 and len(rows)==7 and file==paths[7]: continue
    rate,a=wavfile.read(file);assert rate==R
    start=len(voice)/R
    voice=np.r_[voice,a/32768.]
    rows.append(dict(text=x['text'],sha256=__import__('hashlib').sha256(file.read_bytes()).hexdigest(),start=start,end=len(voice)/R,ASR=y['text'],marks=[[k,round(start+t,3)] for k,t in zip(y['tokens'],y['seconds'])]))
    print(round(start,2),round(len(voice)/R,2),y['text'],''.join('%s%.2f'%(k,start+t) for k,t in zip(y['tokens'],y['seconds']) if k in '抽右瓶配块一半伸出拉低落管走厘米弯接动回'))
    voice=np.r_[voice,np.zeros(6800)]
n=int(np.ceil((len(voice)+7200)/1600))
voice=np.pad(voice,(0,n*1600-len(voice)))
wavfile.write(d/'正式旁白.wav',R,(voice*32768).astype('int16'))
print(n)
(p/'voice-alignment.json').write_text(json.dumps(dict(voice=r['voice'],engine=r['actual_engine'],basis=r['synthesis_basis'],profile=r['voice_profile_sha256'],frames=n,segments=rows),ensure_ascii=False,indent=2)+'\n')
times=[0]+[x['start'] for x in rows[1:]]+[n/30]
(p/'timing.h').write_text('constexpr float cue[]={'+','.join(str(x) for x in times)+'};\n')
