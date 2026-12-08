"""Opt-in browser render regression for the actual encoded audience picture."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.common import ROOT, run, writejson
from mechanical_video_next.remotion_build import render


@unittest.skipUnless(os.getenv('MVN_TEST_AUDIENCE_RENDER') == '1', 'needs the local Remotion browser')
class AudienceRenderTests(unittest.TestCase):
    def test_legacy_overlays_and_authored_text_in_decoded_picture(self):
        public = ROOT / 'remotion/public'
        with tempfile.TemporaryDirectory(dir=public) as directory:
            folder = Path(directory)
            media, audio = folder / 'fixture.mp4', folder / 'silence.wav'
            run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=0x405061:s=960x540:r=30:d=1',
                 '-c:v', 'libx264', media])
            run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000', '-t', '1', audio])
            shot = dict(id='fixture', label='展开谱', note='', accent='#ffffff', kind='video', seconds=1,
                        media=str(media.relative_to(public)), audio=str(audio.relative_to(public)))
            props = dict(title='', subtitle='', cues=[], duration=1, fps=30, width=1920, height=1080,
                         shots=[shot])
            metadata = dict(title='雨伞为什么一推就开？', fullframe_caption='仅比较角度')
            badge = dict(shot, scienceLabel='模型示意')
            authored = dict(fullframe_credit='结构依据', annotations=[
                dict(layer='chapter', text='按原尺寸比较', start=0, end=1),
                dict(layer='part', text='原理示意 · 仅比较角度', start=0, end=1)])
            variants = {
                'control': {},
                'default': dict(metadata, shots=[badge]),
                'natural': dict(metadata, shots=[badge], presentation_style='natural_science'),
                'legacy_caption': dict(metadata, presentation_style='legacy', presentation='mechanism-fullframe'),
                'legacy_badge': dict(metadata, shots=[badge], presentation_style='legacy',
                                     presentation='mechanism-fullframe'),
                'authored': authored,
            }
            for entry, options in (('index', {}), ('visual', {'visual': True}),
                                   ('progression', {'progression': True})):
                with self.subTest(entry=entry):
                    images = {}
                    if entry == 'index':
                        cases = variants | {'legacy_sidebar': dict(metadata, presentation_style='legacy')}
                    else:
                        cases = variants
                    for name, edits in cases.items():
                        path = folder / f'{entry}-{name}'
                        config, movie = path.with_suffix('.json'), path.with_suffix('.mp4')
                        writejson(config, props | edits)
                        log = path.with_suffix('.log')
                        try:
                            render(config, movie, log, preview=True, frame_range=[0, 1], **options)
                        except subprocess.CalledProcessError as error:
                            raise AssertionError(log.read_text()) from error
                        images[name] = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', movie,
                                                                '-frames:v', '1', '-f', 'rawvideo',
                                                                '-pix_fmt', 'rgb24', '-'])
                    self.assertEqual(images['control'], images['default'])
                    self.assertEqual(images['control'], images['natural'])
                    self.assertNotEqual(images['control'], images['legacy_caption'])
                    self.assertNotEqual(images['legacy_caption'], images['legacy_badge'])
                    self.assertNotEqual(images['control'], images['authored'])
                    for top, bottom in ((19, 71), (81, 141), (144, 180)):
                        region = slice(top * 960 * 3, bottom * 960 * 3)
                        self.assertNotEqual(images['control'][region], images['authored'][region])
                    if entry == 'index':
                        self.assertNotEqual(images['legacy_caption'], images['legacy_sidebar'])
