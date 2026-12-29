set -eu
cd "$(dirname "$0")"
w=../../work/washer-shipping
d=../../output/washer-shipping
ffmpeg -nostdin -loglevel error -y -i "$w/$1.mp4" -i "$d/正式混音.wav" -vf "subtitles=正式字幕.srt:fontsdir=../../work/washer-shipping/fonts:force_style='FontName=Heiti SC,FontSize=23,Bold=1,Outline=1.55,Shadow=0.5,OutlineColour=&H00201009,MarginV=14',format=yuv420p" -c:v libx264 -threads 5 -preset veryfast -crf 15 -c:a aac -ar 48000 -ac 2 -b:a 224k -movflags +faststart "$2"
