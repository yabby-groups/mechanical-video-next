from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,io
w=Path('work/pullout-counterweight')
d=Path('output/batches/astra-original-20/MV-011-抽拉龙头差一截')
cover_time=1.82
src=Image.open(io.BytesIO(subprocess.check_output(['ffmpeg','-v','error','-ss',str(cover_time),'-i',str(w/'picture.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-']))).convert('RGB')
for W,H in [(1080,1440),(1440,1080)]:
    vertical=W<H
    base='#142929'
    im=Image.new('RGB',(W,H),base)
    size=1030 if vertical else 865
    shot=src.resize((round(size*16/9),size),Image.Resampling.LANCZOS)
    x=(W-shot.width)//2-(85 if vertical else 0);top=H-size
    mask=Image.new('L',shot.size,255);pen=ImageDraw.Draw(mask)
    for k in range(145):pen.line((0,k,shot.width,k),fill=round(255*k/145))
    im.paste(shot,(x,top),mask)
    pen=ImageDraw.Draw(im)
    for i,line in enumerate(('龙头收不回','怪这瓶洗洁精？') if vertical else ('龙头为什么收不回？',)):
        f=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',118 if vertical else 106)
        pen.text((W//2,148+i*166 if vertical else 156),line,font=f,fill='#ffbc4f' if i==0 else '#fbfaf6',anchor='mm',stroke_width=2)
    im.save(d/('封面-3x4.jpg' if vertical else '封面-4x3.jpg'),quality=96,subsampling=0)
    im.thumbnail((330,330));im.save(w/('v.jpg' if vertical else 'h.jpg'))
