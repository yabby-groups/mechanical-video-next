"""Replace one clock passage with an aligned frequency-divider visualization."""
import argparse
from math import cos, pi, sin
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

START = 78.70
FRAMES = 656
WIDTH, HEIGHT = 720, 404
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def font(size):
    return ImageFont.truetype(FONT, size)


def traces(draw, seconds):
    draw.text((29, 23), "每过一级，周期加倍", fill="#fff6df", font=font(24))
    draw.text((690, 31), "共同时间轴 · 放慢示意", fill="#b0c5cc", font=font(13), anchor="ra")
    extent = min(1, max(0, (seconds-6.6)/6.2))
    left, right = 175, 670
    x_now = left+(right-left)*extent
    for i in range(9):
        x = left+(right-left)*i/8
        draw.line((x, 72, x, 315), fill="#223f48", width=1)
    for row, (groups, label, color) in enumerate((
        (8, "输入", "#e9ab58"), (4, "第一级 ÷2", "#77dbc7"),
        (2, "第二级 ÷2", "#96dfef"), (1, "第三级 ÷2", "#ede5a2"),
    )):
        y=103+56*row
        draw.text((29,y-5),label, fill=color,font=font(19))
        draw.line((left, y+13,right,y+13), fill="#2c4650",width=2)
        period=(right-left)/groups
        for n in range(groups*2):
            a = left+n*period/2
            if a >= x_now:
                break
            end=min(x_now,a+period/2)
            yy=y+(11 if n%2 else -11)
            draw.line((a,yy,end,yy),fill=color,width=4)
            if n:
                draw.line((a,y-11,a,y+11),fill=color,width=4)
    if extent:
        draw.line((x_now, 74, x_now, 307), fill="#e8e0cf", width=1)


def overview(draw, seconds):
    draw.text((29, 23), "一秒里的振动", fill="#fff6df", font=font(24))
    draw.text((690, 31), "密度示意", fill="#b0c5cc", font=font(14), anchor="ra")
    draw.text((32,88), "32,768 Hz", fill="#e9ab58", font=font(58))
    draw.text((34,171), "常见石英叉的标称振动频率", fill="#a8cad0", font=font(18))
    progress = min(1,max(0,(seconds-.42)/4.25))
    for i in range(int(progress*84)):
        x=34+7.7*i
        draw.line((x,230,x,290), fill="#d09b56",width=2)
    draw.text((34,302), "←  同一个 1 秒窗口  →", fill="#a8cad0", font=font(15))


def result(draw, seconds):
    draw.text((29, 23), "最后一级 · 在一秒内完成一个周期", fill="#fff6df", font=font(24))
    draw.text((31,103), "32,768 ÷ 2¹⁵", fill="#e9ab58", font=font(46))
    draw.text((33,180), "= 1 Hz", fill="#77dbc7", font=font(58))
    if seconds >= 19.26:
        draw.text((532, 299), "随后 · 机芯带动秒针", fill="#a8cad0", font=font(16), anchor="ma")
        cx, cy, radius = 532, 178, 78
        draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), outline="#83a8ab", width=2)
        for index in range(60):
            angle = index*pi/30
            inner = radius-(9 if index % 5 == 0 else 4)
            draw.line((cx+inner*sin(angle), cy-inner*cos(angle),
                       cx+radius*sin(angle), cy-radius*cos(angle)), fill="#83a8ab", width=1)
        elapsed = min(1, max(0, (seconds-19.54)/.14))
        angle = (-5+elapsed)*pi/30
        draw.line((cx, cy, cx+68*sin(angle), cy-68*cos(angle)), fill="#ed8157", width=3)
        draw.ellipse((cx-3, cy-3, cx+3, cy+3), fill="#ed8157")
        return
    left, right = 395, 675
    low, high=292,133
    cursor = left+(right-left)*min(1,max(0,(seconds-15.04)/4.05))
    half = (left+right)/2
    draw.line((left,low,right,low),fill="#36515a",width=2)
    draw.line((left,80,left,low),fill="#36515a",width=2)
    draw.line((left,high,min(cursor,half),high),fill="#77dbc7",width=5)
    if cursor > half:
        draw.line((half,high,half,low),fill="#77dbc7",width=5)
        draw.line((half,low,cursor,low),fill="#77dbc7",width=5)
    if cursor == right:
        draw.line((right,low,right,high),fill="#77dbc7",width=5)
        draw.ellipse((right-7,high-7,right+7,high+7),fill="#f6cc7c")
    draw.text((535,310), "0 ──────── 1 秒",fill="#a8cad0",font=font(16),anchor="ma")


def panel(seconds):
    frame = Image.new("RGB", (WIDTH, HEIGHT), "#081a23")
    draw = ImageDraw.Draw(frame)
    draw.line((29, 64, 691, 64), fill="#36515a", width=1)
    if seconds < 6.55:
        overview(draw, seconds)
    elif seconds < 15.04:
        traces(draw, seconds)
    else:
        result(draw, seconds)
    return frame


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    args=parser.parse_args()
    folder=args.output.parent
    folder.mkdir(parents=True,exist_ok=True)
    screen=folder/"waveform-only.mp4"
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
            "-video_size",f"{WIDTH}x{HEIGHT}","-r","30","-i","-",
            "-c:v","libx264","-preset","fast","-pix_fmt","yuv420p",str(screen)],
            stdin=subprocess.PIPE) as encoder:
        for frame in range(FRAMES):
            encoder.stdin.write(panel(frame/30).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Unable to encode waveform")
    # Crop the same burned-in subtitles from the old image for the new panel.
    graph=("[0:v]scale=720:404,setsar=1,split=2[left][sub];"
           "[sub]crop=720:62:0:342[caption];[1:v][caption]overlay=0:342[right];"
           "[left][right]hstack=inputs=2[out]")
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(START),"-i",str(args.original),
        "-i",str(screen),"-filter_complex",graph,"-map","[out]","-map","0:a",
        "-t",str(FRAMES/30),"-c:v","libx264","-preset","fast","-crf","17","-c:a","aac",
        "-movflags","+faststart",str(args.output)],check=True)


if __name__ == "__main__":
    main()
