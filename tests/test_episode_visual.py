from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mechanical_video_next.episode import (
    QUALITY_SCRIPT, VISUAL_DEFAULTS_SCRIPT, quality_cache_current, quality_command,
    select_visual_pipeline, verify_render_tier,
)
from mechanical_video_next.video_review import episode_cut_points, finding
from scripts.common import filehash, writejson


class EpisodeVisualTests(unittest.TestCase):
    def test_render_tier_keeps_legacy_arguments_and_requires_authored_render_receipt(self):
        args = ['--shot', '4']
        self.assertEqual(quality_command(None, args), ([], args))
        self.assertEqual(quality_command('premium', args), (
            ['--python', QUALITY_SCRIPT], ['premium', *args],
        ))
        event = {'phase': 'episode_quality', 'quality': 'standard', 'samples': 32,
                 'engine': 'BLENDER_EEVEE', 'view_transform': 'AgX'}
        self.assertEqual(verify_render_tier({'events': [event]}, 'standard'), event)
        with self.assertRaisesRegex(ValueError, 'standard'):
            verify_render_tier({'events': [dict(event, engine='BLENDER_WORKBENCH')]}, 'standard')
        with self.assertRaisesRegex(ValueError, 'standard'):
            verify_render_tier({'events': [dict(event, view_transform='Standard')]}, 'standard')
        with self.assertRaisesRegex(ValueError, 'changed engines'):
            verify_render_tier({'events': [event, {'phase': 'episode_quality_error',
                                                   'error': 'changed engines'}]}, 'standard')
        with self.assertRaisesRegex(ValueError, 'premium'):
            verify_render_tier({'events': [event]}, 'premium')
        with self.assertRaisesRegex(ValueError, 'standard'):
            verify_render_tier({'events': []}, 'standard')

    def test_new_edits_use_automatic_quality_and_historical_edits_keep_their_version(self):
        old = Path('productions/cyclone-dust-separator')
        new = old / 'v2'
        self.assertEqual(select_visual_pipeline(new, {}), 3)
        self.assertEqual(select_visual_pipeline(new, {'visual_pipeline': 1}), 3)
        self.assertEqual(select_visual_pipeline(old, {}), 1)
        self.assertEqual(select_visual_pipeline(old, {}, edit_file='new-edit.json'), 3)
        for explicit in (1, 2, 3):
            self.assertEqual(select_visual_pipeline(old, {'visual_pipeline': explicit}), explicit)
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            select_visual_pipeline(new, {'visual_pipeline': True})
        self.assertEqual(quality_command('draft', ['--shot', '0'], launcher=VISUAL_DEFAULTS_SCRIPT), (
            ['--python', VISUAL_DEFAULTS_SCRIPT], ['draft', '--shot', '0'],
        ))

    def test_quality_cache_is_bound_to_the_encoded_picture(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'shot-0.mp4'
            path.write_bytes(b'original')
            self.assertFalse(quality_cache_current(path, 'standard'))
            writejson(path.parent / 'render-quality.json', dict(
                quality='standard', engine='CYCLES', view_transform='AgX', picture_sha256=filehash(path),
            ))
            self.assertTrue(quality_cache_current(path, 'standard'))
            path.write_bytes(b'replacement')
            self.assertFalse(quality_cache_current(path, 'standard'))

    def test_cut_witness_uses_both_encoded_frames_and_common_action(self):
        intervals = [{'logical_id': name, 'start_frame': frame}
                     for name, frame in [('wide', 0), ('macro', 16), ('result', 38)]]
        timeline = [{'id': name, 'action_views': {'spring': start}} for name, start in
                    [('wide', 0), ('macro', 16)]]
        errors = [finding('picture_source_mismatch', 15, 16, 'Wrong outgoing source frame')]
        first, second = episode_cut_points(intervals, timeline, errors)
        self.assertEqual(first['frames'], [15, 16])
        self.assertEqual(first['shared_actions'], ['spring'])
        self.assertEqual(first['decoded_source_status'], 'FAIL')
        self.assertEqual(second['frames'], [37, 38])
        self.assertEqual(second['shared_actions'], [])
        self.assertEqual(second['decoded_source_status'], 'PASS')
        self.assertEqual(second['visual_continuity'], 'UNKNOWN')
