set -euo pipefail
cd "$(dirname "$0")"
w=../../work/screw-clearance
d=../../output/batches/astra-original-20/MV-010-螺钉越拧板缝还在
vf=
tag(){
 vf+="drawtext=fontfile=/System/Library/Fonts/STHeiti Medium.ttc:text='$3':enable='between(t,$1,$2)':fontsize=h/23:x=w*.045:y=h*.066:fontcolor=white:box=1:boxcolor=0x11242B@0.89:boxborderw=8,"
}
tag 0 3.65 '上下都咬住'
tag 3.71 7.22 '上板留过孔'
tag 9.25 12.20 '两处啮合'
tag 12.28 17.29 '这颗螺丝　每圈 2.4 毫米'
tag 17.33 20.86 '相对上板也走 2.4 毫米'
tag 21.1 26.72 '板缝不变'
tag 31.48 34.83 '先退螺丝，再夹紧'
tag 35.21 42.18 '上大　下小'
tag 42.27 50.84 '上板　过孔'
tag 50.91 61.1 '下板　引孔'
tag 65.27 69.59 '螺丝头压住上板'
tag 69.63 74.14 '大孔止于上板'
tag 74.24 78.98 '下孔过大　咬不住'
ffmpeg -nostdin -loglevel error -y -i "$w/$1.mp4" -i "$d/正式混音.wav" -vf "${vf}subtitles=正式字幕.srt:fontsdir=$w/fonts:force_style='FontName=Heiti SC,FontSize=20,Bold=1,Outline=1.55,Shadow=0.5,OutlineColour=&H00201009,MarginV=12',format=yuv420p" -c:v libx264 -threads 5 -preset veryfast -crf 15 -c:a aac -ar 48000 -ac 2 -b:a 224k -movflags +faststart "$2"
