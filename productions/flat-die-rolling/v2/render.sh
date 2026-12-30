set -euo pipefail
cd "$(dirname "$0")"
w=../../../work/flat-die-rolling/v2
src=../../open-end-wrench-15/visual/spanner.cpp
sed '/^constexpr int duration/,$d' "$src" | sed "s/{28,48,70}/{33,37,44}/g" > "$w/studio.h"
sed -n '/^int main/,$p' "$src" > "$w/writer.h"
g++-15 -std=c++17 -O3 -ffast-math -fopenmp -I"$w" scene.cpp -o "$w/scene"
export OMP_NUM_THREADS=5
"$w/scene" "$1" "$2" "$3" | ffmpeg -nostdin -loglevel error -y -f rawvideo -s "$1x$(($1*9/16))" -pix_fmt rgb24 -r 30 -i - -vf format=yuv420p -c:v libx264 -threads 3 -crf 13 -preset veryfast "$w/$4.mp4"
