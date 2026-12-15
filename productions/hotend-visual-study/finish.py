"""Encode rendered frames and make a reference-vs-original review sheet."""
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[2]
frames = root / 'work/hotend-visual-study/final'
out = root / 'output/hotend-visual-study'
out.mkdir(parents=True, exist_ok=True)
subprocess.run(['ffmpeg','-y','-v','error','-framerate','24','-start_number','1',
                '-i',str(frames/'frame_%04d.png'),'-frames:v','312',
                '-c:v','libx264','-crf','18','-pix_fmt','yuv420p',
                '-movflags','+faststart',str(out/'hotend-original-study.mp4')],check=True)
sheet=Image.new('RGB',(1800,1050),(24,28,33)); draw=ImageDraw.Draw(sheet)
for i,(ref_time,frame,label) in enumerate(((37,25,'37s / frame 25'),(42,130,'42s / frame 130'),(48,250,'48s / frame 250'))):
    ref=out/f'reference-{ref_time}.png'
    subprocess.run(['ffmpeg','-y','-v','error','-ss',str(ref_time),'-i',str(root/'ref.mp4'),
                    '-frames:v','1',str(ref)],check=True)
    left=Image.open(ref).convert('RGB'); left.thumbnail((240,310))
    right=Image.open(frames/f'frame_{frame:04d}.png').convert('RGB'); right.thumbnail((1040,310))
    x=90; y=35+i*340
    sheet.paste(left,(x,y)); sheet.paste(right,(x+320,y))
    draw.text((x+1390,y+140),label,fill='white')
sheet.save(out/'reference-original-comparison.jpg',quality=90)
