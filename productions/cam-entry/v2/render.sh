set -euo pipefail
cd "$(dirname "$0")"
w=../../../work/cam-entry/v2
src=../../open-end-wrench-15/visual/spanner.cpp
sed '/^constexpr int duration/,$d' "$src" | sed "s/{28,48,70}/{49,48,47}/g" | sed "s/256,169,49/228,164,99/;s/.22f+.86f[*]lum/.48f+.33f*lum+.026f*sinf(pos.y*12+sin(pos.x*.32f))/;s/24,51,108/3,4,7/" > "$w/studio.h"
sed -n '/^int main/,$p' "$src" > "$w/writer.h"
g++-15 -std=c++17 -O3 -ffast-math -fopenmp -I"$w" scene.cpp -o "$w/scene"
export OMP_NUM_THREADS=5
"$w/scene" "$1" "$2" "$3" | ffmpeg -nostdin -loglevel error -y -f rawvideo -s "$1x$(($1*9/16))" -pix_fmt rgb24 -r 30 -i - -vf format=yuv420p -c:v libx264 -threads 3 -crf 13 -preset veryfast "$w/$4.mp4"
