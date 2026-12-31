set -euo pipefail
cd "$(dirname "$0")"
w=../../../work/bearing-conrad/v2.1
src=../../open-end-wrench-15/visual/spanner.cpp
sed '/^constexpr int duration/,$d' "$src" > "$w/studio.h"
sed -n '/^int main/,$p' "$src" > "$w/writer.h"
if [ ! -x "$w/scene" ] || [ scene.cpp -nt "$w/scene" ] || [ timing.h -nt "$w/scene" ] || [ "$src" -nt "$w/scene" ]; then
g++-15 -std=c++17 -O3 -ffast-math -fopenmp -I"$w" scene.cpp -o "$w/scene"
fi
export OMP_NUM_THREADS=5
"$w/scene" "$1" "$2" "$3" | ffmpeg -nostdin -loglevel error -y -f rawvideo -s "$1x$(($1*9/16))" -pix_fmt rgb24 -r 30 -i - -vf format=yuv420p -c:v libx264 -threads 3 -crf 13 -preset veryfast "$w/$4.mp4"
