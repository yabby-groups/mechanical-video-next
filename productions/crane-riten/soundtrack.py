"""Synthesise the episode's own bell sounds over the licensed CC0 score."""
import array
import json
import math
from pathlib import Path
import subprocess
import sys
import wave

SAMPLE_RATE = 48000
# Lower-weight onsets follow the open model's reverse contacts. Shot 5
# isolates the two press-side impacts for the vibration diagram.
HITS = {
    0: [(0.48,1),(.72,.89),(1.29,.30),(1.45,.24),
        (4.43,.8),(4.84,.71),(5.50,.27),(5.66,.22)],
    1: [(5.29,.40),(5.62,.36),(8.27,.66),(8.60,.58)],
    3: [(6.24,.69),(8.26,.66),(9.88,.23),(10.04,.19),
        (10.79,.68),(11.20,.63),(12.41,.24),(12.57,.20)],
    4: [(4.03,.27),(4.66,.24),(6.33,.22),(6.77,.18)],
    5: [(2.70,.72),(3.10,.68),(9.10,.84),(9.50,.80)],
    6: [(3.77,.9),(7.69,.70),(7.99,.65),(8.61,.23),(8.77,.19),
        (12.11,.9),(12.43,.70),(12.73,.65),(13.33,.23),(13.49,.19)],
    7: [(.86,.46),(3.10,1),(3.50,.87),(8.52,.64),(8.90,.58)],
}


def bell(weight):
    duration = 1.18
    modes = [(1133,.53,4.15),(1631,.22,6.0),(2299,.12,10.2),(3398,.10,21),(4439,.03,38)]
    for i in range(round(duration*SAMPLE_RATE)):
        t = i / SAMPLE_RATE
        body = sum(amp*math.exp(-decay*t)*math.sin(math.tau*f*t)
                   for f,amp,decay in modes)
        onset = min(1,t/.0018)
        yield round(19000*weight*onset*body)


def main():
    timing, output = map(Path, sys.argv[1:])
    rows = json.loads(timing.read_text())
    frames = [row['frames'] for row in rows]
    track = array.array('h', [0]) * (sum(frames)*1600)
    cursor = 0
    for index,count in enumerate(frames):
        for second, weight in HITS.get(index,()):
            start = cursor*1600 + round(second*SAMPLE_RATE)
            for offset,sample in enumerate(bell(weight),start):
                if offset < len(track):
                    track[offset] += sample
        cursor += count
    temp = output.with_suffix('.wav')
    with wave.open(str(temp), 'wb') as stream:
        stream.setparams((1,2,SAMPLE_RATE,0,'NONE','not compressed'))
        stream.writeframes(track.tobytes())
    music = 'assets/audio/bgm/starter/quiet-link-mechanical-asmr.flac'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(temp),'-stream_loop','-1','-i',music,
                    '-filter_complex','[1:a]volume=0.27,aresample=48000[music];'
                    '[0:a][music]amix=inputs=2:duration=first:normalize=0',
                    '-c:a','flac',str(output)],check=True)
    temp.unlink()


if __name__ == '__main__':
    main()
