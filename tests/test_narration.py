"""No billed requests in tests: cache safety, timing, processing and approval boundaries."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import narration as n
from common import probe,writejson

class NarrationTests(unittest.TestCase):
    def setUp(self):
        (ROOT/'work').mkdir(exist_ok=True)
        from mechanical_video_next.voice_engines import load_profile
        self.profile = load_profile()['processing']

    def test_historical_approval_and_provider_configuration_are_readable(self):
        profile = n.archived_profile()
        self.assertEqual(profile['voice'], 'Neil')
        self.assertEqual(n.request_payload('历史旁白', profile)['input'], '历史旁白')
        self.assertFalse(hasattr(n, 'raw_sentence'))

    def test_production_uses_only_the_local_channel_voice(self):
        from mechanical_video_next.voice_engines import ENGINE, load_profile

        profile = load_profile()
        self.assertEqual(set(profile['engines']), {ENGINE})
        self.assertEqual(profile['processing']['sample_rate'], 48000)
        self.assertNotIn('fallback_engine', profile)

    def test_short_shot_fails_instead_of_speed_fitting(self):
        from unittest.mock import Mock
        from mechanical_video_next.voice_engines import load_profile

        with tempfile.TemporaryDirectory() as directory:
            wav = Path(directory) / 'speech.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                            'sine=frequency=400:sample_rate=48000:duration=2', wav], check=True)
            service = Mock()
            service.synthesize.return_value = (wav, {'key': 'test'})
            with self.assertRaisesRegex(ValueError, 'CosyVoice needs'):
                n.synthesize_shot({'narration': ['观察转轴。'], 'seconds': .5},
                                  load_profile(), service=service)

    def test_normalization_and_timing_operate_on_actual_pcm(self):
        with tempfile.TemporaryDirectory() as d:
            original=Path(d)/'original.wav';trim=Path(d)/'trim.wav';normal=Path(d)/'normal.wav'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','sine=frequency=220:duration=3.4',
                '-af','volume=0.5,adelay=300:all=1,apad=pad_dur=0.4','-ar','48000','-c:a','pcm_s16le',str(original)],check=True)
            info=n.silence_trim(original,trim,self.profile)
            self.assertEqual(info['post_speed_factor'],1.0)
            self.assertGreater(info['trim_start'],0.15)
            self.assertLess(float(probe(trim)['format']['duration']),float(probe(original)['format']['duration']))
            levels=n.normalize(trim,normal,self.profile)
            self.assertAlmostEqual(float(levels['after']['input_i']),-16,delta=1)
            self.assertLessEqual(float(levels['after']['input_tp']),-1.3)

if __name__=='__main__': unittest.main()
