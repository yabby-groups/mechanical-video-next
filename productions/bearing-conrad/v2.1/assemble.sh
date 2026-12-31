set -euo pipefail
cd "$(dirname "$0")"
w=../../../work/bearing-conrad/v2.1
size=$1
name=$2
# Select frame ranges from the clean V2 picture before subtitles or sound.
if [ ! -f "$w/$name-front.mp4" ]; then
  bash render.sh "$size" 0 1002 "$name-front"
fi
if [ ! -f "$w/$name-replay.mp4" ]; then
  bash render.sh "$size" 1299 1619 "$name-replay"
fi
ffmpeg -nostdin -v error -y -i "$w/$name-front.mp4" -i "$w/../v2/picture.mp4" -i "$w/$name-replay.mp4" -filter_complex "[1:v]split=2[a][b];[a]trim=start_frame=2017:end_frame=2314,setpts=PTS-STARTPTS,scale=$size:-2,setsar=1[c];[b]trim=start_frame=2548:end_frame=2805,setpts=PTS-STARTPTS,scale=$size:-2,setsar=1[d];[0:v][c][2:v][d]concat=n=4:v=1:a=0[v]" -map "[v]" -r 30 -c:v libx264 -threads 5 -crf 13 -preset veryfast -pix_fmt yuv420p "$w/$name.mp4"
