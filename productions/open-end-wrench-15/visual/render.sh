#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++17 -march=native -O3 -ffast-math -fopenmp spanner.cpp -o spanner
width=${WIDTH:-1920}
./spanner "$width" "${START:-0}" "${END:-1080}" "${STEP:-1}" | ffmpeg -hide_banner -loglevel error -y -f rawvideo -video_size "${width}x$((width*9/16))" -pix_fmt rgb24 -framerate 30 -i pipe:0 -an -vf "scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv420p" -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:v libx264 -threads 3 -preset veryfast -crf 13 -movflags +faststart "${OUT:-silent.mp4}"
