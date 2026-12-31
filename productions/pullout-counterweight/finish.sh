set -euo pipefail
cd "$(dirname "$0")"
w=../../work/pullout-counterweight
d=../../output/batches/astra-original-20/MV-011-抽拉龙头差一截
vf=
tag(){
 vf+="drawtext=fontfile=/System/Library/Fonts/STHeiti Medium.ttc:text='$3':enable='between(t,$1,$2)':fontsize=h/23:x=w*.045:y=h*.066:fontcolor=white:box=1:boxcolor=0x11242B@0.89:boxborderw=8,"
}
tag 0 1.73 "总差一截"
tag 1.79 3.88 "看瓶嘴"
tag 8.08 12.42 "水槽下方"
tag 13.6 16.62 "软管从里面穿过"
tag 19.65 27.23 "配重"
tag 33.51 37.42 "瓶嘴挡住配重"
tag 37.56 42.56 "弯曲形状不变"
tag 42.6 48.24 "橙线行程是蓝线的两倍"
tag 48.48 54.74 "左右各缩短一段"
tag 57.51 60.82 "留出整段行程"
ffmpeg -nostdin -loglevel error -y -i "$w/$1.mp4" -i "$d/正式混音.wav" -vf "${vf}subtitles=正式字幕.srt:fontsdir=$w/fonts:force_style='FontName=Heiti SC,FontSize=20,Bold=1,Outline=1.55,Shadow=0.5,OutlineColour=&H00201009,MarginV=12',format=yuv420p" -c:v libx264 -threads 5 -preset veryfast -crf 15 -c:a aac -ar 48000 -ac 2 -b:a 224k -movflags +faststart "$2"
