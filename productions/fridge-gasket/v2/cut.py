"""Conform four new channel recordings and four intact V1 takes."""
import json, hashlib
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from mechanical_video_next import voice_quality as v,channel_narration as c

p=Path(__file__).resolve().parent
w=Path('work/fridge-gasket/v2')
old=Path('output/batches/astra-original-20/MV-013-冰箱门夹纸自检')
d=old.with_name(old.name+'-V2')
read=lambda f: json.loads(f.read_text())
sha=lambda b:hashlib.sha256(b).hexdigest()
r=read(w/'recorded.json')
before=read(p.parent/'voice-alignment.json')
assert r['voice_profile_sha256']==before['profile']
lines=(p/'narration.txt').read_text().strip().splitlines()
new=[0,1,3,4]
files={i:Path(x['audio']['path']) for i,x in zip(new,r['speech'])}
for line in ((w/'take.log').read_text().splitlines() if (w/'take.log').exists() else []):
    n,path=line.split();files[int(n)-1]=Path(path)
src=old/'正式旁白.wav'
assert sha(src.read_bytes())==next(x['sha256'] for x in read(p.parent/'delivery.json')['files'] if x['file']==src.name)
R,A=wavfile.read(src)
assert R==48000
a={i:wavfile.read(f) for i,f in files.items()}
assert all(rate==R and data.dtype==np.int16 for rate,data in a.values())
asrfile=w/('asr-'+sha(b''.join(x[1].tobytes() for x in a.values()))[:12]+'.json')
if not asrfile.exists():
    asrfile.write_text(json.dumps(v.recognize_audio(list(files.values()),c.ASR),ensure_ascii=False))
alignment=dict(zip(new,read(asrfile)))
voice=np.zeros(1920,dtype=np.int16)
rows=[]
for i,line in enumerate(lines):
    start=len(voice)/R
    if i in new:
        x=alignment[i]
        data=a[i][1]
        marks=list(zip(x['tokens'],x['seconds']))
        info=dict(ASR=x['text'],sha256=sha(files[i].read_bytes()),source='V2')
    else:
        k={2:7,5:8,6:9,7:10}[i]
        x=before['segments'][k]
        assert line==x['text']
        data=A[round(x['start']*R):round(x['end']*R)]
        marks=[(s,t-x['start']) for s,t in x['marks']]
        info=dict(ASR=x['ASR'],sha256=x['sha256'],source='V1-'+str(k+1))
    end=start+len(data)/R
    rows.append(dict(text=line,start=start,end=end,marks=[[s,round(start+t,3)] for s,t in marks],**info))
    voice=np.concatenate((voice,data,np.zeros(6800,dtype=np.int16)))
    print(i,round(start,3),round(end,3),info['ASR'])
n=(len(voice)+7200+1599)//1600
(w/'uncut.json').write_text(json.dumps({**before,'frames':n,'segments':rows},ensure_ascii=False))
assert n==1800
voice=np.pad(voice,(0,n*1600-len(voice)))
for left,right in [(432000,446400),(129600,158400)]:
    assert np.max(np.abs(voice[left:right]))<550
    ramp=np.linspace(1,0,288)
    voice[left-288:left]=(voice[left-288:left]*ramp).round()
    voice[right:right+288]=(voice[right:right+288]*ramp[::-1]).round()
    voice=np.r_[voice[:left],voice[right:]]
    for row in rows:
        def correct(t):
            return t-max(0,min(right-left,t*R-left))/R
        row['start'],row['end']=correct(row['start']),correct(row['end'])
        row['marks']=[[s,round(correct(t),3)] for s,t in row['marks']]
n=len(voice)//1600
wavfile.write(d/'正式旁白.wav',R,voice)
(p/'voice-alignment.json').write_text(json.dumps({**before,'frames':n,'segments':rows},ensure_ascii=False,indent=2)+'\n')
print('frames',n)
