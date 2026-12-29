from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,io
id=Path(__file__).resolve().parent.name
w=Path('work')/id;d=Path('output')/id
src=Image.open(io.BytesIO(subprocess.check_output(['ffmpeg','-v','error','-ss','6.32','-i',str(w/'picture.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-']))).convert('RGB')
for W,H in [(1080,1440),(1440,1080)]:
    vertical=W<H
    im=Image.new('RGB',(W,H),src.getpixel((840,0)))
    size=1410 if vertical else 1230
    shot=src.resize((round(size*16/9),size),Image.Resampling.LANCZOS)
    x=(W-shot.width)//2 if vertical else (W-shot.width)//2+346
    x+=94 if vertical else 0;top=150 if vertical else -83
    mask=Image.new('L',shot.size,255);pen=ImageDraw.Draw(mask)
    for k in range(100):
        for y in (k,size-1-k):pen.line((0,y,shot.width,y),fill=round(255*k/100))
        pen.line((k,0,k,size),fill=round(255*k/100))
    im.paste(shot,(x,top),mask)
    pen=ImageDraw.Draw(im)
    for i,line in enumerate(('缠生料带','从哪边看？') if vertical else ('生料带','往哪边','缠？')):
        f=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',133 if vertical else 120)
        pen.text((W//2 if vertical else 62,(126+i*151) if vertical else (340+i*150)),line,font=f,fill='#ffba39' if i==0 else '#fbfaf6',anchor='mm' if vertical else 'lm',stroke_width=3)
    im.save(d/('封面-3x4.jpg' if vertical else '封面-4x3.jpg'),quality=96,subsampling=0)
    im.thumbnail((360,360));im.save(w/('v.jpg' if vertical else 'h.jpg'))
