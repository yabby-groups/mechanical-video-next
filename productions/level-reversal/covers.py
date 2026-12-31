from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,io
w=Path('work/level-reversal')
d=Path('output/batches/astra-original-20/MV-012-水平尺调头自检')
cover_time=7.24
src=Image.open(io.BytesIO(subprocess.check_output(['ffmpeg','-v','error','-ss',str(cover_time),'-i',str(w/'picture.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-']))).convert('RGB')
for W,H in [(1080,1440),(1440,1080)]:
    vertical=W<H
    base='#171e29'
    im=Image.new('RGB',(W,H),base)
    size=940 if vertical else 818
    shot=src.resize((round(size*16/9),size),Image.Resampling.LANCZOS)
    x=(W-shot.width)//2-(0 if vertical else 0);top=H-size
    mask=Image.new('L',shot.size,255);pen=ImageDraw.Draw(mask)
    for k in range(145):pen.line((0,k,shot.width,k),fill=round(255*k/145))
    im.paste(shot,(x,top),mask)
    pen=ImageDraw.Draw(im)
    for i,line in enumerate(('水平尺摔过','还准吗？') if vertical else ('水平尺摔过还准吗？',)):
        f=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',136 if vertical else 106)
        pen.text((W//2,148+i*166 if vertical else 156),line,font=f,fill='#d9ed56' if i==0 else '#fbfaf6',anchor='mm',stroke_width=2)
    im.save(d/('封面-3x4.jpg' if vertical else '封面-4x3.jpg'),quality=96,subsampling=0)
    im.thumbnail((330,330));im.save(w/('v.jpg' if vertical else 'h.jpg'))
