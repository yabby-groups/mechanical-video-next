import unittest

from mechanical_video_next.episode import QUALITY_SCRIPT, quality_command, verify_render_tier
from mechanical_video_next.video_review import episode_cut_points, finding


class EpisodeVisualTests(unittest.TestCase):
    def test_render_tier_keeps_legacy_arguments_and_requires_authored_render_receipt(self):
        args = ['--shot', '4']
        self.assertEqual(quality_command(None, args), ([], args))
        self.assertEqual(quality_command('premium', args), (
            ['--python', QUALITY_SCRIPT], ['premium', *args],
        ))
        event = {'phase': 'episode_quality', 'quality': 'standard', 'samples': 32}
        self.assertEqual(verify_render_tier({'events': [event]}, 'standard'), event)
        with self.assertRaisesRegex(ValueError, 'premium'):
            verify_render_tier({'events': [event]}, 'premium')
        with self.assertRaisesRegex(ValueError, 'standard'):
            verify_render_tier({'events': []}, 'standard')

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
