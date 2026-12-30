from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,io
w=Path('work/flat-die-rolling/v2')
d=Path('output/batches/astra-5-v2/04-搓螺纹-V2')
cover_time=1.74
src=Image.open(io.BytesIO(subprocess.check_output(['ffmpeg','-v','error','-ss',str(cover_time),'-i',str(w/'picture.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-']))).convert('RGB')
for W,H in [(1080,1440),(1440,1080)]:
    vertical=W<H
    base='#2c2620'
    im=Image.new('RGB',(W,H),base)
    size=990 if vertical else 830
    shot=src.resize((round(size*16/9),size),Image.Resampling.LANCZOS)
    x=(W-shot.width)//2-(0 if vertical else 0);top=H-size
    mask=Image.new('L',shot.size,255);pen=ImageDraw.Draw(mask)
    for k in range(145):pen.line((0,k,shot.width,k),fill=round(255*k/145))
    im.paste(shot,(x,top),mask)
    pen=ImageDraw.Draw(im)
    for i,line in enumerate(('没削掉钢','螺纹哪来的？') if vertical else ('光杆搓完，怎么变粗了？',)):
        f=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',133 if vertical else 112)
        pen.text((W//2,148+i*166 if vertical else 156),line,font=f,fill='#ffcb61' if i==0 else '#fbfaf6',anchor='mm',stroke_width=2)
    im.save(d/('封面-3x4-V2.jpg' if vertical else '封面-4x3-V2.jpg'),quality=96,subsampling=0)
    im.thumbnail((330,330));im.save(w/('v.jpg' if vertical else 'h.jpg'))
