from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,io
w=Path('work/bearing-conrad/v2.1')
d=Path('output/batches/astra-5-v2/02-轴承装球-V2.1')
cover_time=2.86
src=Image.open(io.BytesIO(subprocess.check_output(['ffmpeg','-v','error','-ss',str(cover_time),'-i',str(w/'picture.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-']))).convert('RGB')
for W,H in [(1080,1440),(1440,1080)]:
    vertical=W<H
    base='#102235'
    im=Image.new('RGB',(W,H),base)
    size=958 if vertical else 794
    shot=src.resize((round(size*16/9),size),Image.Resampling.LANCZOS)
    x=(W-shot.width)//2+round(size*.036);top=H-size-34
    # Feather only the empty margins of the full bearing shot.
    import numpy as np
    y,xs=np.ogrid[:size,:shot.width]
    a=np.minimum(1,np.minimum(xs,shot.width-1-xs)/97)
    b=np.minimum(1,np.minimum(y/29,(size-1-y)/29))
    mask=Image.fromarray((255*a*b).astype(np.uint8))
    im.paste(shot,(x,top),mask)
    pen=ImageDraw.Draw(im)
    for i,line in enumerate(('球比缝大','怎么装进去？') if vertical else ('钢球比缝大，怎么装？',)):
        f=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',133 if vertical else 112)
        pen.text((W//2,142+i*169 if vertical else 128),line,font=f,fill='#ffcb61' if i==0 else '#fbfaf6',anchor='mm',stroke_width=2)
    im.save(d/('封面-3x4-V2.1.jpg' if vertical else '封面-4x3-V2.1.jpg'),quality=96,subsampling=0)
    im.thumbnail((330,330));im.save(w/('v.jpg' if vertical else 'h.jpg'))
