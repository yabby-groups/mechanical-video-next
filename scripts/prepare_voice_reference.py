"""Provision the byte-pinned, original synthetic channel reference with eSpeak NG 1.51."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from mechanical_video_next.voice_engines import ENGINE, load_profile, reference_audio
from scripts.common import ROOT, filehash, run


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--espeak', default='espeak-ng')
    args = parser.parse_args()
    settings = load_profile()['engines'][ENGINE]
    reference = settings['reference']
    destination = ROOT / reference['path']
    if destination.exists():
        reference_audio(settings)
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=destination.parent) as temporary:
            wav = Path(temporary) / 'reference.wav'
            run([args.espeak, '-v', 'cmn+m2', '-p', '39', '-s', '151',
                 '-w', wav, reference['text']])
            if filehash(wav) != reference['sha256']:
                raise ValueError('The reference bytes differ. Use the pinned eSpeak NG 1.51 recipe.')
            wav.replace(destination)
    print(destination)


if __name__ == '__main__':
    main()
