"""Finish the V2 training candidate and produce visual comparison sheets."""
import math, random, struct, subprocess, wave
from pathlib import Path
from PIL import Image, ImageDraw
R=Path(__file__).resolve().parents[3]
O=R/'output/hotend-visual-study/v2'; O.mkdir(parents=True,exist_ok=True)
W=R/'work/hotend-visual-study'; F=W/'v2-final-r3'; A=W/'v2-audio'
def run(*cmd): subprocess.run([str(c) for c in cmd],check=True)
# Original procedural sound design: quiet motor pulses and later fan wash.
random.seed(18); rate=48000
with wave.open(str(A/'effects.wav'),'wb') as w:
    w.setparams((1,2,rate,rate*20,'NONE','not compressed'))
    data=bytearray()
    for i in range(rate*20):
        t=i/rate; motor=.035*math.sin(2*math.pi*92*t)*(0.6+0.4*math.sin(2*math.pi*7*t))
        fan=(.018*random.uniform(-1,1)+.012*math.sin(2*math.pi*170*t))*max(0,min(1,(t-13.2)*1.5))
        data.extend(struct.pack('<h',int(max(-1,min(1,motor+fan))*32767)))
    w.writeframes(data)
run('ffmpeg','-y','-v','error','-framerate','24','-i',F/'frame_%04d.png','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',O/'v2-picture.mp4')
# Offset measured individual sentences; 20 seconds output. Music catalogued V7.
inputs=[]
for i in range(4): inputs+=['-i',Path(__file__).with_name('voice')/f'voice-{i}.wav']
inputs+=['-i',A/'effects.wav','-i',R/'assets/audio/bgm/君哥拆机器-V7.wav']
filters=';'.join([f'[{i+1}:a]adelay={delay}|{delay},volume=1[v{i}]' for i,delay in enumerate((250,3950,8300,13300))])
filters+=';[5:a]volume=0.6[fx];[6:a]volume=0.08,afade=t=out:st=19:d=1[m];[v0][v1][v2][v3][fx][m]amix=inputs=6:duration=longest:normalize=0,atrim=duration=20,alimiter=limit=0.92[a]'
run('ffmpeg','-y','-v','error','-i',O/'v2-picture.mp4',*inputs,'-filter_complex',filters,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',O/'hotend-v2-candidate.mp4')
# Labelled stills are selected by corresponding observation, not synchronized edits.
def grab(video,t,dest): run('ffmpeg','-y','-v','error','-ss',str(t),'-i',video,'-frames:v','1',dest)
def sheet(name,rows):
    canvas=Image.new('RGB',(1600,len(rows)*380),(23,27,33)); d=ImageDraw.Draw(canvas)
    for i,(a,b,label) in enumerate(rows):
        for j,p in enumerate((a,b)):
            im=Image.open(p).convert('RGB'); im.thumbnail((760,330)); canvas.paste(im,(20+j*790,i*380+35))
        d.text((20,i*380+8),label,fill='white')
    canvas.save(O/name,quality=92)
for tag,video,times in [('ref',R/'ref.mp4',[37,42,48]),('v1',R/'output/hotend-visual-study/hotend-original-study.mp4',[1,5,10]),('v2',O/'hotend-v2-candidate.mp4',[1,6,17])]:
    for i,t in enumerate(times): grab(video,t,O/f'{tag}-{i}.png')
sheet('v1-v2-comparison.jpg',[(O/f'v1-{i}.png',O/f'v2-{i}.png',f'V1 {t1}s / V2 {t2}s') for i,(t1,t2) in enumerate(zip([1,5,10],[1,6,17]))])
sheet('reference-v2-comparison.jpg',[(O/f'ref-{i}.png',O/f'v2-{i}.png',f'REFERENCE {t1}s / V2 {t2}s') for i,(t1,t2) in enumerate(zip([37,42,48],[1,6,17]))])
