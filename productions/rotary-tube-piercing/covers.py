"""Render the same two stock cross-sections for each platform crop."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT/'work'/HERE.name/'cover'
OUT = ROOT/'output'/HERE.name/'发布包'/'封面'
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
FORMATS = {
    '抖音-3比4': ('portrait',('实心钢坯','出来怎么有孔？')),
    '抖音-4比3': ('landscape',('实心钢坯怎么变空心管？',)),
    '视频号-3比4': ('portrait',('实心钢坯','怎么轧出中间的孔？')),
    '视频号-4比3': ('landscape',('实心钢坯怎么变空心管？',)),
    '视频号-16比9': ('wide',('实心钢坯怎么变空心管？',)),
    '小红书-3比4': ('portrait',('实心钢坯','怎么轧成空心管？')),
    '小红书-4比3': ('landscape',('实心钢坯怎么轧成空心管？',)),
}


def render():
    import fcntl
    import bpy
    from mathutils import Vector
    sys.path.insert(0,str(HERE))
    from film_scene import build, frame_camera
    from cinematic import render_settings

    WORK.mkdir(parents=True,exist_ok=True)
    with (ROOT/'work'/'production.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for name,size in (('portrait',(1080,1440)),('landscape',(1440,1080)),('wide',(1920,1080))):
            target = WORK/(name+'.png')
            scene,_ = build('samples',100,False,labels=False)
            render_settings(scene,'BLENDER_EEVEE',*size,20)
            frame_camera(scene.camera,(6.5,-9.3,5.2),(0,0,0),8.2 if name=='portrait' else 10.9)
            viewing = scene.camera.rotation_euler.to_matrix()
            right,up = viewing @ Vector((1,0,0)), viewing @ Vector((0,1,0))
            stock,shell = scene.objects['Solid stock'],scene.objects['Hollow bloom']
            if name == 'portrait':
                projected_up = Vector((up.x,up.y,0))
                plane_up = projected_up / projected_up.length_squared
                stock.location = -1.00*right + .33*plane_up
                shell.location = .90*right - 1.55*plane_up
            else:
                stock.location = -2.45*right - .75*up
                shell.location = 2.50*right - .75*up
            base=scene.objects['Mill bed']
            base.scale.y *= 2
            base.scale.x *= 1.25
            scene.render.image_settings.file_format='PNG'
            scene.render.image_settings.color_mode='RGB'
            scene.render.filepath=str(target)
            bpy.ops.render.render(write_still=True)


def typeset():
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont

    OUT.mkdir(parents=True,exist_ok=True)
    for name,(aspect,lines) in FORMATS.items():
        canvas = Image.open(WORK/(aspect+'.png')).convert('RGB')
        width,height = canvas.size
        y = np.linspace(0,1,height,dtype=np.float32)[:,None,None]
        alpha = .83*np.maximum(0,1-y/.43)**1.24
        field = np.asarray(canvas,dtype=np.float32)*(1-alpha)+np.array((9,25,36))*alpha
        canvas = Image.fromarray(field.clip(0,255).astype('uint8'))
        draw = ImageDraw.Draw(canvas)
        left = int(width*.065)
        top = int(height*.068)
        size = int(min(width,height)*(.104 if aspect=='portrait' else .095))
        font = ImageFont.truetype(FONT,size)
        for i,line in enumerate(lines):
            draw.text((left,top+int(i*size*1.16)),line,font=font,anchor='lt',
                      fill='#FFF7E7' if i==0 else '#FFD09C',stroke_width=2,stroke_fill='#111D25')
        label_font = ImageFont.truetype(FONT,int(min(width,height)*.042))
        labels = (('实心',.195,.627),('空心',.71,.829)) if aspect=='portrait' else (
            ('实心',.266,.805),('空心',.721,.805))
        for label,x,y in labels:
            cx,cy=int(x*width),int(y*height)
            box=draw.textbbox((cx,cy),label,font=label_font,anchor='mm')
            draw.rounded_rectangle((box[0]-17,box[1]-10,box[2]+17,box[3]+10),
                                   radius=8,fill='#15242D')
            draw.text((cx,cy),label,font=label_font,anchor='mm',fill='#FFF7E7')
        canvas.save(OUT/(name+'.png'),optimize=True)


if __name__=='__main__':
    render() if '--render' in sys.argv else typeset()
