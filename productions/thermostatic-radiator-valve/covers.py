"""Render the episode's native assembly and set three platform covers on continuous backgrounds.

Run uv run python -m productions.thermostatic-radiator-valve.covers --render once,
then omit --render for typography-only revisions.
"""
from pathlib import Path
from math import sin, cos, radians
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ART = BASE / 'work' / HERE.name / 'cover'
DELIVERY = BASE / 'output' / HERE.name / '封面与文案'
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'


def source_art():
    import bpy
    sys.path.insert(0, str(HERE))
    from product import palette, assembly, articulate
    from studio import init, setup, quality, point, fluid
    ART.mkdir(parents=True, exist_ok=True)
    for name, cut, setting, direction, roll, focus, width in [
        ('five', False, 5, (.47, -.63, 1.), 13, (37, 13, 1), 174),
        ('body', True, 3, (.13, -.29, 1.), 10, (33, 14, 1), 192),
        ('scale', False, 3, (-.195, -.52, 1.), 19, (34, 13, 1), 189)]:
        scene, cam = init()
        m = palette()
        setup(scene)
        quality(scene, width=2600, samples=62)
        scene.render.resolution_y=2080
        scene.render.film_transparent=True
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGBA'
        a=assembly(m,cut=cut,dial=True)
        articulate(a,2.36 if cut else 3.8,setting)
        if cut:
            fluid(a.root,m)(.167,2.36)
        for ob in scene.objects:
            if ob.name=='Backdrop' or ob.name=='Supply tube' or (not cut and ob.name in ('Feed fitting','Feed hex')):
                ob.hide_render=True
        if cut:
            # The teaching plane ends at the cover's inlet fitting, without a floating jet.
            water=scene.objects['Water inside port']
            for state in water.data.shape_keys.key_blocks:
                for v in state.data:
                    v.co.x=max(-42,v.co.x)
            for ob in scene.objects:
                if ob.name.startswith('Flow glint'):
                    for v in ob.data.splines[0].points:
                        v.co.x=max(-41.5,v.co.x)
                        v.co.y=min(57.4,v.co.y)
        angle = radians(roll)
        point(cam,direction,focus,width,up=(sin(angle),cos(angle),0),lens=70)
        scene.render.filepath=str(ART/f'{name}.png')
        bpy.ops.render.render(write_still=True)


def typeset():
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    DELIVERY.mkdir(parents=True,exist_ok=True)
    def draw_one(file, size, subject, lines, tag, accent, ink, colors, *, lift=0):
        w,h=size
        tall=h>w
        # On the exterior views keep the inlet below the question and the dial clear.
        if tall:
            width,cx,cy=.93,.50,.666
            top,tag_size,gap,title_size,limit=.093,.032,.056,.126,.895
        elif subject in ('five','scale'):
            width,cx,cy=.65,.635,.655 if subject=='five' else .67
            top,tag_size,gap,title_size,limit=.078,.024,.067,.09,.434
        else:
            width,cx,cy=.565,.693,.542
            top,tag_size,gap,title_size,limit=.295,.020,.088,.067,.342
        xx,yy=np.meshgrid(np.linspace(0,1,w,dtype=np.float32),np.linspace(0,1,h,dtype=np.float32))
        d=((xx-(.70 if tall else .78))**2*.75+(yy-(.66 if tall else .55))**2)**.5
        blur=np.exp(-d**2*4.9)
        low,high=[np.array(value,dtype=np.float32) for value in colors]
        field=low+(high-low)*blur[...,None]
        field+=np.random.default_rng(32).normal(0,.66,(h,w,1)).astype(np.float32)
        canvas=Image.fromarray(field.clip(0,255).astype('uint8'))
        img=Image.open(ART/f'{subject}.png').convert('RGBA')
        art=img.crop(img.getbbox())
        piece_w=round(w*width)
        piece_h=round(h*(.516 if tall else .77))
        art.thumbnail((piece_w,piece_h),Image.Resampling.LANCZOS)
        px=round(w*cx-art.width*.5)
        py=round(h*cy-art.height*.5+lift)
        alpha=Image.new('L',size,0)
        alpha.paste(art.getchannel('A'),(px+int(w*.009),py+int(w*.025)))
        alpha=alpha.filter(ImageFilter.GaussianBlur(round(w*.032))).point(lambda a:a*.28)
        canvas.paste((8,24,36),(0,0,w,h),alpha)
        canvas.paste(art,(px,py),art)
        pen=ImageDraw.Draw(canvas)
        def font(n,bold=True):return ImageFont.truetype(FONT,round(n),index=2 if bold else 0)
        def line(string,x,y,f,fill):
            pen.text((x,y),string,font=f,fill=fill,anchor='lt')
        x=round(w*(.072 if tall else .052))
        y=round(h*top)
        small=font(w*tag_size,False)
        line(tag,x,y,small,ink)
        fs=w*title_size
        while max(pen.textlength(line_,font=font(fs)) for line_ in lines)>w*limit:fs-=1
        a=font(fs)
        y+=round(gap*h)
        for i,string in enumerate(lines):
            line(string,x-3,y+round(i*fs*1.255),a,accent if i==0 else ink)
        path=DELIVERY/file
        canvas.save(path,compress_level=7)
        print(path.name,size,art.size,px,py,'bounds',img.getbbox())
    warm=((15,32,45),(44,81,96))
    light=((180,199,209),(232,235,230))
    for ratio,size in [('3比4',(1080,1440)),('4比3',(1440,1080))]:
        draw_one(f'抖音-暖气拧到5-{ratio}.png',size,'five',
                 ('暖气拧到5','热得更快吗？'),'拆开暖气片温控阀','#ffbd56','#f7f5ed',warm)
        draw_one(f'小红书-暖气刻度-{ratio}.png',size,'scale',
                 ('暖气上的数字','到底怎么调？'),'温控头使用指南','#ab4619','#132d3b',light)
    draw_one('视频号-屋里还冷-4比3.png',(1440,1080),'body',
             ('屋里还冷','阀门却关小了'),'拆开暖气片温控阀','#a44313','#132f3b',light)
    draw_one('视频号-屋里还冷-16比9.png',(1920,1080),'body',
             ('屋里还冷','阀门却关小了'),'拆开暖气片温控阀','#a44313','#132f3b',light)
    draw_one('视频号-屋里还冷-3比4.png',(1080,1440),'body',
             ('屋里还冷','阀门却关小了'),'拆开暖气片温控阀','#a44313','#132f3b',light,lift=-27)


def main():
    if 'bpy' in sys.modules:
        source_art()
        return
    if '--render' in sys.argv:
        from scripts.common import ROOT
        from mechanical_video_next.workflow import lock
        from mechanical_video_next.blender_runtime import run_blender
        with lock(ROOT/'work/production.lock',wait=True):
            run_blender(['--factory-startup','--python-exit-code','1','--python',str(Path(__file__).resolve())],
                        name='valve-cover-camera',timeout=900)
    typeset()


if __name__=='__main__':
    main()
