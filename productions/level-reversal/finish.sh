set -euo pipefail
cd "$(dirname "$0")"
w=../../work/level-reversal
d=../../output/batches/astra-original-20/MV-012-水平尺调头自检
vf=
tag(){
 vf+="drawtext=fontfile=/System/Library/Fonts/STHeiti Medium.ttc:text='$3':enable='between(t,$1,$2)':fontsize=h/23:x=w*.045:y=h*.066:fontcolor=white:box=1:boxcolor=0x11242B@0.89:boxborderw=8,"
}
tag 1.55 3.4 '第一次　居中'
tag 3.45 5.7 '交换两端'
tag 5.76 8.03 '第二次　偏右'
tag 10.5 14.15 '桌面有点斜也能测'
tag 17.3 21.4 '记下同一位置'
tag 21.62 25.85 '等气泡停稳'
tag 26.06 33.86 '同一底边贴桌'
tag 34.12 44.39 '正常尺　桌面右高'
tag 44.65 50.81 '假设气泡管装偏　角度放大'
tag 50.85 55.72 '相对橙色尺底线　管子左端偏高'
tag 55.91 62.94 '相对橙色尺底线　管子右端偏高'
tag 63.13 71.98 "正常尺　左图原位，右图调头"
tag 72.02 75.99 "装偏例　左图原位，右图调头"
tag 76.01 76.93 "暂停使用"
ffmpeg -nostdin -loglevel error -y -i "$w/$1.mp4" -i "$d/正式混音.wav" -vf "${vf}subtitles=正式字幕.srt:fontsdir=$w/fonts:force_style='FontName=Heiti SC,FontSize=20,Bold=1,Outline=1.55,Shadow=0.5,OutlineColour=&H00201009,MarginV=12',format=yuv420p" -c:v libx264 -threads 5 -preset veryfast -crf 15 -c:a aac -ar 48000 -ac 2 -b:a 224k -movflags +faststart "$2"
