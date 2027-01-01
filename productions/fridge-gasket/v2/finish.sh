set -euo pipefail
cd "$(dirname "$0")"
w=../../../work/fridge-gasket/v2
d=../../../output/batches/astra-original-20/MV-013-冰箱门夹纸自检-V2
vf=
tag(){
 vf+="drawtext=fontfile=/System/Library/Fonts/STHeiti Medium.ttc:text='$3':enable='between(t,$1,$2)':fontsize=h/21:x=w*$4-tw/2:y=h*.078:fontcolor=${5:-white}:box=1:boxcolor=0x0B1B26@0.89:boxborderw=8,"
}
tag 0.0 1.64 '一拉就滑出' .50 0xFFD05D
tag 1.67 2.83 '先查这扇门' .50
tag 2.87 7.14 '上方　滑出' .25 0xFFD05D
tag 2.87 7.14 '下方　有阻力' .75
tag 7.16 8.48 '橙色是纸　厚度放大' .50
tag 8.5 13.28 '上方　看缝隙' .25 0xFFD05D
tag 8.5 13.28 '下方　压紧' .75
tag 13.32 18.52 '纸放进去一半' .50
tag 18.6 22.16 '松手再抽' .50 0xFFD05D
tag 22.2 23.44 '别按着门测' .22
tag 23.47 25.49 '空心门封剖面' .50
tag 25.53 28.96 '额外按压' .50 0xFFD05D
tag 29.01 30.46 '胶条压住纸面' .50
tag 30.5 33.68 '向右抽纸　红箭头是摩擦力' .50
tag 33.73 37.03 '上方　额外按压' .25 0xFFD05D
tag 33.73 37.03 '下方　保持原样' .75
tag 37.08 43.91 '松手轻拉　多点复测' .22
tag 43.99 47.64 '先排除遮挡' .50
tag 47.7 50.21 '清洁后再测' .50
tag 50.28 52.86 '记下松动的位置' .50
tag 52.93 55.86 '请售后检查门和胶条' .50
tag 55.96 59.03 '只筛查局部阻力' .50
ffmpeg -nostdin -loglevel error -y -i "$w/$1.mp4" -i "$d/正式混音.wav" -vf "${vf}subtitles=正式字幕.srt:fontsdir=$w/../fonts:force_style='FontName=Heiti SC,FontSize=20,Bold=1,Outline=1.55,Shadow=0.5,OutlineColour=&H00201009,MarginV=12',format=yuv420p" -c:v libx264 -threads 5 -preset veryfast -crf 15 -c:a aac -ar 48000 -ac 2 -b:a 224k -movflags +faststart "$2"
