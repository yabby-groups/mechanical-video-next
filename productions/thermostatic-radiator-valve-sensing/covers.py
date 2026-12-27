"""Render MV-002 original cover art and typeset the established platform formats."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / 'work' / HERE.name / 'cover'
OUT = ROOT / 'output' / HERE.name / '发布包' / '封面'
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'

ART = {
    'room-wide': ('reveal',(1920,1080),(.08,-1,.145),(379,88,-38),1166,58),
    'room-square': ('reveal',(1440,1080),(.07,-1,.13),(285,63,-40),995,60),
    'room-portrait': ('reveal',(1080,1440),(.075,-1,.19),(140,87,-15),641,62),
    'head-square': ('pocket',(1440,1080),(.13,-1,.31),(66,19,31),433,61),
    'head-portrait': ('pocket',(1080,1440),(.14,-1,.29),(78,20,48),335,64),
}

FORMATS = (
    ('抖音-3比4','room-portrait',('屋里还冷','暖气怎么关小了？'),(.08,.08),.100),
    ('抖音-4比3','room-square',('屋里还冷','暖气怎么关小了？'),(.07,.077),.100),
    ('视频号-3比4','room-portrait',('温控阀','在测哪儿的温度？'),(.08,.08),.100),
    ('视频号-4比3','room-square',('温控阀在测','哪儿的温度？'),(.07,.074),.102),
    ('视频号-16比9','room-wide',('温控阀在测','哪儿的温度？'),(.06,.062),.112),
    ('小红书-3比4','head-portrait',('暖气不够热','先看窗帘这边'),(.08,.084),.10),
    ('小红书-4比3','head-square',('暖气不够热','先看窗帘这边'),(.065,.079),.102),
)


def render():
    import bpy
    sys.path.insert(0,str(HERE))
    from scene import build
    from studio import point

    WORK.mkdir(parents=True,exist_ok=True)
    for name,(key,size,axis,aim,width,lens) in ART.items():
        target = WORK / (name+'.png')
        if target.exists():
            continue
        scene, pose = build(key,132,False,labels=False)
        pose(1.52)
        point(scene.camera,axis,aim,width,up=(0,0,1),lens=lens)
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGB'
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)


def typeset():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    OUT.mkdir(parents=True,exist_ok=True)
    for name,art,lines,anchor,scale in FORMATS:
        source = Image.open(WORK/(art+'.png')).convert('RGB')
        width,height = source.size
        x = np.linspace(0,1,width,dtype=np.float32)[None,:]
        y = np.linspace(0,1,height,dtype=np.float32)[:,None]
        opacity = .75*np.maximum(0,1-y/.47)**1.12
        if width > height:
            opacity = opacity*(.96-.55*x)
        background = np.array((9,24,35),np.float32)
        field = np.asarray(source,dtype=np.float32)
        field = field*(1-opacity[...,None])+background*opacity[...,None]
        canvas = Image.fromarray(field.clip(0,255).astype('uint8'))
        draw = ImageDraw.Draw(canvas)
        size = round(min(width,height)*scale)
        font = ImageFont.truetype(FONT,size,index=0)
        left,top = round(anchor[0]*width),round(anchor[1]*height)
        draw.rounded_rectangle((left,top-18,left+round(size*.75),top-10),radius=4,fill='#EAAF78')
        for i,line in enumerate(lines):
            y0 = top+round(i*size*1.20)
            ink = '#FFF6E8' if i==0 else '#FFD5A8'
            draw.text((left+2,y0+5),line,font=font,fill='#09131E',anchor='lt',stroke_width=4)
            draw.text((left,y0),line,font=font,fill=ink,anchor='lt',stroke_width=1,stroke_fill=ink)
        canvas.save(OUT/(name+'.png'),optimize=True)


if __name__=='__main__':
    render() if '--render' in sys.argv else typeset()
