from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import io,subprocess
w=Path('work/fridge-gasket/v2')
d=Path('output/batches/astra-original-20/MV-013-冰箱门夹纸自检-V2')
src=Image.open(io.BytesIO(subprocess.check_output(['ffmpeg','-v','error','-i',str(w/'cover.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-']))).convert('RGB')
font='/System/Library/Fonts/STHeiti Medium.ttc'
for width,height in [(1080,1440),(1440,1080)]:
    vert=width<height
    factor=height/432
    x=round(440*factor-width*(.545 if vert else .61))
    im=src.resize((round(768*factor),height),Image.Resampling.LANCZOS).crop((x,0,x+width,height))
    shade=Image.new('RGBA',im.size)
    pen=ImageDraw.Draw(shade)
    for y in range(height):
        u=y/height
        pen.line((0,y,width,y),fill=(6,22,33,round(233*max(0,1-(u/.49)**2)+90*max(0,(u-.82)/.18))))
    im=Image.alpha_composite(im.convert('RGBA'),shade).convert('RGB')
    pen=ImageDraw.Draw(im)
    def label(y,line,size,color):
        pen.text((width//2,round(y*height)),line,font=ImageFont.truetype(font,size),fill=color,anchor='mm',stroke_width=2)
    label(.129,'冰箱门夹不住纸',124 if vert else 126,'#ffffff')
    label(.264,'就得换胶条？',139 if vert else 139,'#ffbf38')
    # A single curved pointer terminating just below the visible edge of the paper.
    a=440*factor-x
    q=[(a+factor*(-95+115*t),factor*(309-4*t-33*t*t)) for t in (n/60 for n in range(61))]
    pen.line(q,fill='#fff6db',width=round(3.6*factor),joint='curve')
    pen.line([(a+7*factor,273*factor),q[-1],(a+16*factor,286*factor)],fill='#fff6db',width=round(3.6*factor),joint='curve')
    name='封面-3x4.jpg' if vert else '封面-4x3.jpg'
    im.save(d/name,quality=97,subsampling=0)
    im.thumbnail((380,380));im.save(w/name,quality=94)
