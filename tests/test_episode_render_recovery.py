import fcntl
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from mechanical_video_next import blender_runtime, episode
from scripts.common import filehash, probe, writejson


class EpisodeRenderRecoveryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.work = self.root / 'work'
        self.work.mkdir()
        self.scene = self.root / 'scene.py'
        self.scene.write_text('# the fixture runner supplies the frames\n')
        executable = patch.object(episode, 'blender_executable', return_value=self.scene)
        self.addCleanup(executable.stop)
        executable.start()
        roots = (patch.object(episode, 'ROOT', self.root), patch.object(blender_runtime, 'ROOT', self.root))
        for root in roots:
            self.addCleanup(root.stop)
            root.start()

    def write_frame(self, path):
        Image.new('RGB', (160, 90), (80, 115, 30)).save(path)

    def attempt(self, directory, *, status='PASS', classification=None, events=()):
        with (self.work / 'production.lock').open('a') as handle:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        report = directory / 'result.json'
        result = {'status': status, 'classification': classification, 'report': str(report),
                  'command': ['Blender'], 'environment': {'system': 'Darwin'},
                  'signal': 'SIGTERM' if status != 'PASS' else None, 'events': list(events),
                  'process_crash': status != 'PASS', 'process_reaped': True,
                  'returncode': -15 if status != 'PASS' else 0}
        writejson(report, result)
        if status != 'PASS':
            raise blender_runtime.BlenderFailure(result)
        return result

    def test_interruption_recovers_decodable_frames_and_retries_once(self):
        quality = {'phase': 'episode_quality', 'quality': 'draft', 'engine': 'BLENDER_EEVEE',
                   'view_transform': 'AgX'}
        stats = {0: {}}
        original = None

        def render(args, *, directory, **options):
            nonlocal original
            frames = directory.parent / 'shot-0'
            frames.mkdir(exist_ok=True)
            first, second = frames / '00000.jpg', frames / '00001.jpg'
            if original is None:
                self.write_frame(first)
                original = (filehash(first), first.stat().st_mtime_ns)
                second.write_bytes(b'\xff\xd8 incomplete')
                return self.attempt(directory, status='FAIL', classification='UNKNOWN_CRASH', events=[quality])
            self.assertEqual((filehash(first), first.stat().st_mtime_ns), original)
            self.assertFalse(second.exists())
            self.write_frame(second)
            return self.attempt(directory, events=[quality])

        with patch.object(episode, 'run_blender', side_effect=render) as runner:
            path, = episode.picture_sources(self.root, None, self.work, counts=[2], shots=[{}],
                                            preview_step=1, stats=stats, visual_quality={'quality': 'test'})
            self.assertEqual(runner.call_count, 2)
            self.assertEqual(stats[0]['frames_reused'], 1)
            self.assertEqual(int(probe(path)['streams'][0]['nb_frames']), 2)
            self.assertTrue(episode.quality_cache_current(path, 'draft'))

    def test_failed_shot_leaves_later_shot_cached_and_blocks_picture_collection(self):
        def render(args, *, directory, **options):
            shot = int(args[args.index('--shot') + 1])
            if shot == 0:
                return self.attempt(directory, status='FAIL', classification='GRAPHICS_INIT_ERROR')
            frames = directory.parent / f'shot-{shot}'
            frames.mkdir(exist_ok=True)
            self.write_frame(frames / '00000.jpg')
            return self.attempt(directory)

        shots = [{'id': 'broken'}, {'id': 'later'}]
        with patch.object(episode, 'run_blender', side_effect=render) as runner:
            with self.assertRaisesRegex(ValueError, 'broken.*GRAPHICS_INIT_ERROR'):
                episode.picture_sources(self.root, None, self.work, counts=[1, 1], shots=shots, preview_step=1)
            self.assertEqual(runner.call_count, 2)
        report = json.loads((self.work / 'picture-render-failure.json').read_text())
        self.assertEqual(report['status'], 'INCOMPLETE')
        self.assertEqual([row['shot_id'] for row in report['shots']], ['broken'])
        with patch.object(episode, 'run_blender', side_effect=AssertionError('later shot should be cached')):
            skipped, later = episode.picture_sources(self.root, None, self.work, counts=[1, 1], shots=shots,
                                                     preview_step=1, indices={1})
        self.assertIsNone(skipped)
        self.assertEqual(int(probe(later)['streams'][0]['nb_frames']), 1)
