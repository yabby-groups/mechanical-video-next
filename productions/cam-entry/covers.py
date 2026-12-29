from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,io
id=Path(__file__).resolve().parent.name
w=Path('work')/id;d=Path('output')/id
src=Image.open(io.BytesIO(subprocess.check_output(['ffmpeg','-v','error','-ss','8.55','-i',str(w/'picture.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-']))).convert('RGB')
for W,H in [(1080,1440),(1440,1080)]:
    vertical=W<H
    im=Image.new('RGB',(W,H),(45,32,25))
    size=1130 if vertical else 1030
    shot=src.resize((round(size*16/9),size),Image.Resampling.LANCZOS)
    x=(W-shot.width)//2 if vertical else (W-shot.width)//2+346
    x-=160 if vertical else 90;top=293 if vertical else 10
    mask=Image.new('L',shot.size,255);pen=ImageDraw.Draw(mask)
    for k in range(100):
        for y in (k,size-1-k):pen.line((0,y,shot.width,y),fill=round(255*k/100))
        pen.line((k,0,k,size),fill=round(255*k/100))
    if not vertical:
        for i in range(690):pen.line((i-x,0,i-x,size),fill=max(0,min(255,int((i-335)*.72))))
    im.paste(shot,(x,top),mask)
    pen=ImageDraw.Draw(im)
    for i,line in enumerate(('柜板差一截','看这个箭头') if vertical else ('柜板','合不上','看箭头')):
        f=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',133 if vertical else 120)
        pen.text((W//2 if vertical else 62,(126+i*151) if vertical else (340+i*150)),line,font=f,fill='#ffba39' if i==0 else '#fbfaf6',anchor='mm' if vertical else 'lm',stroke_width=3,stroke_fill="#382419")
    im.save(d/('封面-3x4.jpg' if vertical else '封面-4x3.jpg'),quality=96,subsampling=0)
    im.thumbnail((360,360));im.save(w/('v.jpg' if vertical else 'h.jpg'))
