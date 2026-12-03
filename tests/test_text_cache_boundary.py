"""Typography changes must invalidate composition only, including legacy audio."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import produce


class TextCacheBoundary(unittest.TestCase):
    def test_blueprint_shot_passes_local_production_service(self):
        shot = dict(id='cached', narration=['原理示意'], seconds=4)
        voice = {'id': 'fixed-channel'}
        service = object()
        with patch('scripts.narration.synthesize_shot', return_value=('audio', [], 'cosy-key', True)) as generate:
            class Metrics:
                def record(self, *args, **kwargs):
                    pass
            self.assertEqual(produce.tts(shot, voice, Metrics(), service=service)[2], 'cosy-key')
        generate.assert_called_once_with(shot, voice, service=service)

    def test_shot_and_asset_keys_ignore_text_profile(self):
        # Real local assembly; text profile isn't a geometry dependency.
        cfg = json.loads((ROOT/'tests/fixtures/production/planetary-01.json').read_text())
        shot = next(iter(cfg['shots'].values()))
        baseline = produce.shot_key(shot, 'preview', cfg['render'], 'tests/fixtures/production/assembly.json')
        original = produce.codehash
        def changed(*paths, **kwargs):
            return 'changed' if 'config/text-style.json' in paths else original(*paths, **kwargs)
        with patch.object(produce, 'codehash', side_effect=changed):
            self.assertEqual(baseline, produce.shot_key(shot, 'preview', cfg['render'], 'tests/fixtures/production/assembly.json'))
            self.assertNotEqual(produce.composition_key({}, 'preview'),
                                self._old_composition(original))

    @staticmethod
    def _old_composition(original):
        with patch.object(produce, 'codehash', side_effect=original):
            return produce.composition_key({}, 'preview')
