set -euo pipefail
cd "$(dirname "$0")"
w=../../work/fridge-gasket
d=../../output/batches/astra-original-20/MV-013-冰箱门夹纸自检
vf=
tag(){
 vf+="drawtext=fontfile=/System/Library/Fonts/STHeiti Medium.ttc:text='$3':enable='between(t,$1,$2)':fontsize=h/23:x=w*${4:-.045}:y=h*.066:fontcolor=white:box=1:boxcolor=0x11242B@0.89:boxborderw=8,"
}
tag 0 3.54 '上方　轻易滑出'
tag 3.64 5.94 '下方　稍有阻力'
tag 8.1 10.78 '橙色是纸　厚度放大'
tag 10.86 13.07 '箱框　接触面'
tag 13.21 15.87 '门封　柔性边缘'
tag 15.96 19.41 '空心截面示例　20-AS'
tag 19.54 23.23 '受压后向两侧鼓起'
tag 23.39 27.95 '回弹　压住纸面'
tag 28.31 30.23 '向右抽纸'
tag 30.3 35.19 '红箭头　两面摩擦阻力'
tag 35.35 38.15 '假设门没对正'
tag 38.32 42.65 '下方' .18
tag 38.32 42.65 '上方' .68
tag 42.78 47.21 '下方压紧' .18
tag 42.78 47.21 '上方留缝' .68
tag 47.26 49.81 '同样轻拉　看纸上的标记'
tag 50.02 54.92 '纸放进去一半'
tag 55.23 58.72 '松手再抽'
tag 58.82 65.59 '同一张纸　多点复测'
tag 65.7 69.29 '先排除遮挡'
tag 69.39 71.91 '清洁后再测'
tag 72.02 74.58 '记下松动的位置'
tag 74.7 77.53 '请售后检查门和胶条'
tag 77.7 80.75 '只能筛查局部阻力'
ffmpeg -nostdin -loglevel error -y -i "$w/$1.mp4" -i "$d/正式混音.wav" -vf "${vf}subtitles=正式字幕.srt:fontsdir=$w/fonts:force_style='FontName=Heiti SC,FontSize=20,Bold=1,Outline=1.55,Shadow=0.5,OutlineColour=&H00201009,MarginV=12',format=yuv420p" -c:v libx264 -threads 5 -preset veryfast -crf 15 -c:a aac -ar 48000 -ac 2 -b:a 224k -movflags +faststart "$2"
