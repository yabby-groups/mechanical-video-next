"""Archive exact encoded frames used in the mechanical presentation review."""
import argparse
import json
from pathlib import Path

from mechanical_video_next.qa_images import decoded_frames, prepare_contact_sheet

from music import digest, save

WINDOWS = [
    dict(first=9, last=60, indices=[9, 30, 60], subject='Wheel and cassette share the opening rotation'),
    dict(first=236, last=386, indices=[236, 269, 291, 338, 385],
         subject='Cassette clears before the carrier is pulled back along the axle'),
    dict(first=450, last=558, indices=[450, 470, 499, 527, 558],
         subject='Separate end faces and conical springs remain on the shaft axis'),
    dict(first=838, last=1046, indices=[838, 846, 895, 945, 975, 1036, 1046],
         subject='Springs go back before the ratchets, followed by the freehub carrier'),
    dict(first=1103, last=1122, indices=[1103, 1104, 1109, 1115, 1122],
         subject='Overrun across the section-to-macro cut preserves the component axes'),
    dict(first=1254, last=1268, indices=[1254, 1259, 1261, 1263, 1268],
         subject='The warm ring moves axially toward the blue ring on renewed drive'),
    dict(first=1401, last=1412, indices=[1401, 1404, 1407, 1409, 1412],
         subject='The second catch completes before the outer assembly shot'),
    dict(first=1573, last=1848, indices=[1573, 1593, 1621, 1622, 1738, 1825, 1848],
         subject='Cassette seats before operation resumes, with a visible last frame'),
]


def archive(directory, media, indices, name, *, fps=30):
    with decoded_frames(media, 0, indices) as images:
        sheet = prepare_contact_sheet(images, labels=[f'{n/fps:.3f} s / {n}' for n in indices])
    destination = directory/f'{name}.webp'
    destination.write_bytes(Path(sheet['qa_path']).read_bytes())
    return dict(path=str(destination), sha256=digest(destination), indices=indices,
                source=str(media), media_sha256=digest(media))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('version', choices=('workprint','final'))
    args = parser.parse_args()
    directory = args.directory
    evidence = directory/'review-frames'
    evidence.mkdir(exist_ok=True)
    if args.version == 'workprint':
        indices = [945, 1036, 1104, 1120, 1219, 1276, 1355, 1407]
        old = archive(evidence, directory/'workprint-v1.mp4', indices, 'pocket-before')
        new = archive(evidence, directory/'full-workprint.mp4', indices, 'pocket-after')
        save(directory/'workprint-repair.json', dict(before=old, after=new,
             finding='The original straight bore intersects the spring and obscures the spring seat.',
             resolution='A stepped bore clears the spring and ratchet at the existing axial stations.'))
        print(new['path'])
        return

    media = directory/'final-1080p.mp4'
    technical = json.loads((directory/'sync-review.json').read_text())
    evaluated = json.loads((directory/'mechanical-evaluated.json').read_text())
    if technical['sha256'] != digest(media):
        raise ValueError('The sync review references a different MP4')
    windows = [dict(window, **archive(evidence, media, window['indices'], f'final-{number:02}'))
               for number, window in enumerate(WINDOWS, 1)]
    result = dict(sha256=technical['sha256'], file=str(media), evaluated_checks=evaluated,
                  picture_binding=dict(compared_frames=technical['compared_frames'],
                                       all_frame_source_ssim=technical['all_frame_source_ssim'],
                                       lowest_frame_source_ssim=technical['lowest_frame_source_ssim']),
                  frame_windows=windows,
                  model_sources=['productions/dt350-freehub/scene.py', 'productions/dt350-freehub/research.md',
                                 'productions/dt350-freehub/mechanics_review.py',
                                 'experiments/music-driven-mechanical/scene.py'],
                  render_clock='One global pose per absolute frame, shared across cuts',
                  evaluated_status=evaluated['status'],
                  continuous_perception_status='UNKNOWN',
                  observations_status='PENDING_REVIEW_OF_DECODED_FRAMES')
    save(directory/'mechanical-review.json', result)
    for window in windows:
        print(window['path'])


if __name__ == '__main__':
    main()
