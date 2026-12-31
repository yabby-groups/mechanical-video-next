from pathlib import Path
import numpy as np, json, hashlib
from scipy.io import wavfile
from mechanical_video_next import voice_quality as v,channel_narration as c
p=Path(__file__).resolve().parent
d=Path('output/batches/astra-5-v2/02-轴承装球-V2.1')
w=Path('work/bearing-conrad/v2.1')
r=json.loads((w/'recorded.json').read_text())
old=json.loads((p.parent/'v2/voice-alignment.json').read_text())
assert r['voice_profile_sha256']==old['profile']
R,orig=wavfile.read(d.parent/'02-轴承装球-V2/正式旁白-V2.wav')
assert R==48000
lines=(p/'narration.txt').read_text().strip().splitlines()
new={i:Path(z['audio']['path']) for i,z in zip((0,4,6),r['speech'],strict=True)}
if (w/'take.log').exists():
    for line in (w/'take.log').read_text().splitlines():
        i,path=line.split();new[int(i)-1]=Path(path)
voice=np.zeros(1920,dtype=np.int16);rows=[]
for i,src in enumerate([None,3,6,7,None,10,None,12]):
    start=len(voice)/R
    if src:
        x=old['segments'][src-1]; assert lines[i]==x['text']
        a=orig[round(R*x['start']):round(R*x['end'])]
        marks=[[k,round(t-x['start']+start,3)] for k,t in x['marks']]
        asr=x['ASR']
    else:
        path=new[i]
        rate,a=wavfile.read(path);assert rate==R and a.dtype==np.int16
        cache=w/(hashlib.sha256(path.read_bytes()).hexdigest()+'.json')
        if not cache.exists():cache.write_text(json.dumps(v.recognize_audio([path],c.ASR)[0],ensure_ascii=False))
        y=json.loads(cache.read_text());asr=y['text']
        marks=[[k,round(start+t,3)] for k,t in zip(y['tokens'],y['seconds'])]
    voice=np.concatenate([voice,a])
    rows.append(dict(text=lines[i],source_v2_segment=src,pcm_sha256=hashlib.sha256(a.tobytes()).hexdigest(),start=start,end=len(voice)/R,ASR=asr,marks=marks))
    print(i,round(start,3),round(len(voice)/R,3),asr)
    voice=np.concatenate([voice,np.zeros(6800,dtype=np.int16)])
n=int(np.ceil((len(voice)+7200)/1600))
voice=np.pad(voice,(0,n*1600-len(voice)))
wavfile.write(d/'正式旁白-V2.1.wav',R,voice)
(p/'voice-alignment.json').write_text(json.dumps(dict(voice=r['voice'],engine=r['actual_engine'],basis=r['synthesis_basis'],profile=r['voice_profile_sha256'],frames=n,segments=rows),ensure_ascii=False,indent=2)+'\n')
print(n)
