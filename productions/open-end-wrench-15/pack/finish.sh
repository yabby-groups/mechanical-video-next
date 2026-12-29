#!/usr/bin/env bash
set -euo pipefail
# Run in the work directory. Provide V7.mp3 and effects.wav. Optional aligned stereo speech.wav at 48 kHz.
ffmpeg -v error -y -i V7.mp3 -t 36 -ar 48000 -ac 2 bed.wav
ffmpeg -v error -y -i effects.wav -ar 48000 -ac 2 hits.wav
python pack/mix.py
python pack/captions.py
ffmpeg -nostdin -v error -y -i visual/silent.mp4 -i mix.wav -map 0:v -map 1:a -vf "ass=sub.ass,format=yuv420p" -af "loudnorm=I=-16:LRA=9:TP=-1.8,aresample=48000" -c:v libx264 -preset veryfast -threads 6 -crf 15 -c:a aac -b:a 224k -movflags +faststart -t 36 "${1:-wrench.mp4}"
