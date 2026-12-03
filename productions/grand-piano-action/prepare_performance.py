"""Prepare the four recorded attacks, attributed in performance-research.md."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import quote
import wave

import numpy as np

from scripts.common import ROOT, filehash, run

from .performance import FPS, NOTES, PEDAL_UP

DIRECTORY = ROOT / 'assets/audio/grand-piano-performance'
SAMPLES = {
    'C4v6': '34483e5fc6aff00789419747af639bca5ac0e2d0740dd320ca009e0fb7795c31',
    'C4v8': '622623c7e1e7fac1a0674d64749732c5659ee1c9a386c93d9938f0603dad50a3',
    'D#4v7': '3c93090afc54f6756b435b886f9f0db348eac8d731f4bc46c7c18d8f5766c00f',
    'F#4v7': '1aa3a7fb9b4e0ff1ac894d2132f395760d12789ccd43cf83eb876444e7f91f00',
}
SOURCE = ('https://cdn.jsdelivr.net/gh/sfzinstruments/SalamanderGrandPiano'
          '@3382bf9496bba2486f5ab0de55a264d1dfc38404/Samples/')
RATE = 48000
PER_FRAME = RATE // FPS


def limits(index):
    # The preceding C is masked by the retrigger. The pedal release damps
    # the remaining voices together, with a short residual decay.
    return (NOTES[1][1], NOTES[1][1]+5) if index == 0 else (PEDAL_UP[1], PEDAL_UP[1]+9)


def destination(index):
    return DIRECTORY / f'phrase-note-{index+1}.wav'


def main():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='piano-samples-', dir=DIRECTORY) as folder:
        stage = Path(folder)
        for index, (_, strike, name, shift, level) in enumerate(NOTES):
            original = DIRECTORY / f'{name}.flac'
            if not original.is_file() or filehash(original) != SAMPLES[name]:
                pending = stage / original.name
                run(['curl', '-fLSs', '--retry', '2', '--max-time', '60',
                     SOURCE + quote(original.name), '-o', pending])
                if filehash(pending) != SAMPLES[name]:
                    raise ValueError(f'Unexpected piano sample: {name}')
                pending.replace(original)
            pitch = round(RATE*2**(shift/12))
            raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(original),
                '-af', f'asetrate={pitch},aresample={RATE}', '-t', '5', '-ac', '2',
                '-f', 'f32le', '-'])
            source = np.frombuffer(raw, dtype='<f4').reshape(-1, 2)
            onset = int(np.flatnonzero(np.max(np.abs(source), axis=1) > .004)[0])
            release, end = limits(index)
            first = max(0, onset-64)
            audio = source[first:first+(end-strike)*PER_FRAME].copy()
            audio *= level / np.max(np.abs(audio))
            tail = audio[(release-strike)*PER_FRAME:]
            fade = np.linspace(0., 1., len(tail))
            tail *= (np.exp(-4.5*fade)*(1-fade))[:, None]
            pcm = (audio*32767).round().astype('<i2')
            note = stage / destination(index).name
            with wave.open(str(note), 'wb') as output:
                output.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
                output.writeframes(pcm.tobytes())
            note.replace(destination(index))


if __name__ == '__main__':
    main()
