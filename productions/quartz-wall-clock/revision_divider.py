"""Draw a shared time axis for the frequency divider sequence."""
import argparse
from math import floor
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1920, 1080
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'
BACKGROUND = '#122936'
WHITE = '#eef7f6'
MUTED = '#9ebfc3'
GOLD = '#efb777'
TEAL = '#7de0d8'


def label(draw, x, y, text, size, color=WHITE, anchor='lt'):
    draw.text((x, y), text, font=ImageFont.truetype(FONT, size), fill=color, anchor=anchor)


def progress(frame, begin, end):
    return max(0, min(1, (frame-begin)/(end-begin)))


def square_wave(draw, x0, x1, middle, periods, fraction, color):
    cutoff = x0+(x1-x0)*fraction
    high, low = middle-38, middle+38
    step = (x1-x0)/(2*periods)
    for index in range(periods*2):
        left = x0+index*step
        if left>cutoff:
            return
        level = high if index%2==0 else low
        draw.line((left,level,min(cutoff,left+step),level), fill=color,width=9)
        if index:
            draw.line((left,high,left,low),fill=color,width=9)


def panel(frame, trace_start, result_start, *, publication=False):
    image = Image.new('RGB', (WIDTH,HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((78,62,1842,932), radius=38, fill='#162f3c')
    draw.line((135,181,1785,181),fill='#355667',width=3)
    if frame < trace_start:
        label(draw,135,104,'石英叉的振动频率',55)
        label(draw,136,265,'32,768 Hz',172,GOLD)
        label(draw,147,492,'在一秒内振动 32,768 次',63)
        for i in range(round(118*progress(frame,15,135))):
            x = 148+i*13.57
            draw.line((x,653,x,758),fill=GOLD,width=4)
        label(draw,148,800,'一秒窗口 · 振动密度' if publication else '一秒窗口 · 密度示意',41,MUTED)
    elif frame < result_start:
        label(draw,135,104,'用同一段时间数周期',55)
        left, right = 480, 1710
        fraction = progress(frame,trace_start+2,min(result_start-12,trace_start+94))
        for i in range(5):
            x = left+i*(right-left)/4
            draw.line((x,262,x,758),fill='#355667',width=3)
        label(draw,147,322,'输入',56,GOLD)
        label(draw,147,562,'输出',56,TEAL)
        square_wave(draw,left,right,375,2,fraction,GOLD)
        square_wave(draw,left,right,623,1,fraction,TEAL)
        x = left+(right-left)*fraction
        draw.line((x,268,x,736),fill=WHITE,width=4)
        if fraction >= .97:
            label(draw,790,786,'2 个周期',51,GOLD,anchor='mt')
            label(draw,1018,786,'→',55,WHITE,anchor='mt')
            label(draw,1285,786,'1 个周期',51,TEAL,anchor='mt')
        label(draw,1735,104,'波形慢放' if publication else '放慢示意',34,MUTED,anchor='rt')
    else:
        label(draw,135,104,'连续减半 15 次',55)
        label(draw,145,286,'32,768 ÷ 2¹⁵',112,GOLD)
        label(draw,145,464,'= 1 Hz',138,TEAL)
        label(draw,148,767,'用一秒走完一个周期',54)
        fraction = progress(frame,result_start+12,result_start+75)
        square_wave(draw,1055,1700,542,1,fraction,TEAL)
        draw.line((1055,688,1700,688),fill=MUTED,width=3)
        label(draw,1055,718,'0',42,MUTED)
        label(draw,1700,718,'1 秒',42,MUTED,anchor='rt')
    return image


def render(path, frames, trace_start, result_start, *, publication=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    pending = path.with_suffix('.pending.mp4')
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
               '-video_size',f'{WIDTH}x{HEIGHT}','-r','30','-i','-','-c:v','libx264',
               '-preset','fast','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(pending)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for frame in range(frames):
            encoder.stdin.write(panel(frame,trace_start,result_start,publication=publication).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Could not encode revised divider')
    pending.replace(path)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    for name in ('frames','trace_start','result_start'):
        parser.add_argument(name, type=int)
    options=parser.parse_args()
    render(options.path,options.frames,options.trace_start,options.result_start)
