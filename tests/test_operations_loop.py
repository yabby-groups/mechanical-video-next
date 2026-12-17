import json
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mechanical_video_next import content_experience, operations_archive, topic_selection


class OperationsLoopTests(unittest.TestCase):
    def test_versioned_archive_has_both_platforms_and_experiments(self):
        records, experiments, provenance = operations_archive.load(date(2026, 12, 17))
        self.assertEqual(provenance['errors'], [])
        self.assertEqual(set(provenance['latest_work_archive_dates'].values()), {'2026-12-17'})
        counts = [provenance['account_windows'][platform]['windows'][-1]['views']
                  for platform in ('douyin', 'xiaohongshu')]
        self.assertEqual(counts, [28961, 3074])
        self.assertTrue(any(row['id'] == 'coffee-two-water-rhythms' for row in experiments))
        self.assertTrue(any(row.get('observed_at') is None for row in records))
        rear = next(row for row in records if row['platform'] == 'xiaohongshu'
                    and row['archive_date'] == '2026-12-17' and '后拨' in row['title'])
        self.assertEqual(rear['views'], 127)
        self.assertIsNone(rear.get('attributed_followers'))

    def test_reports_invalid_archive_and_preserves_valid_data(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'operations-20261317').mkdir()
            batch = root / 'operations-20261217-broken'
            batch.mkdir()
            (batch / 'import.json').write_text('[]')
            (batch / 'douyin-works.xlsx').write_text('broken')
            _, _, summary = operations_archive.load(archive_root=root)
            self.assertEqual(summary['latest_discovered_date'], '2026-12-17')
            self.assertIsNone(summary['latest_archive_date'])
            self.assertEqual(len(summary['errors']), 3)

    def test_replay_uses_archive_cutoff(self):
        _, _, provenance = operations_archive.load(date(2026, 12, 15))
        self.assertEqual(provenance['latest_archive_date'], '2026-12-15')

    def test_snapshots_merge_same_observation_only_and_preserve_sources(self):
        row = dict(platform='douyin', account_id='channel-export', video_id='one',
                   observed_at='2026-12-17T11:36:00+08:00', views=10)
        rows = list(content_experience.unique_snapshots([
            dict(row, archive_source='import-a'),
            dict(row, archive_source='import-b', observed_at='2026-12-17T03:36:00Z'),
            dict(row, archive_source='import-c', observed_at='2026-12-17T12:36:00+08:00'),
        ]))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['observation_sources'], ['import-a', 'import-b'])

    def test_candidate_state_and_publication_are_separate(self):
        topics = {'one': dict(status='researching'), 'other': dict(status='candidate')}
        preview = dict(status='in_production', recorded_at='2026-12-16T11:00:00+08:00',
                       timeline={'sha256': 'timeline'}, media={'sha256': 'a' * 64})
        self.assertEqual(topic_selection.apply_production_links(topics, {'one': preview}), ['one'])
        self.assertEqual(topics['one']['status'], 'in_production')
        self.assertEqual(topic_selection.apply_production_links(topics, {'one': preview}), [])
        formal = dict(preview, status='completed')
        topic_selection.apply_production_links(topics, {'one': formal})
        self.assertEqual(topics['one']['status'], 'completed')
        with TemporaryDirectory() as tmp:
            receipt = Path(tmp) / 'receipt.json'
            publication = dict(topic='one', platform='douyin', video_id='one-video', title='标题',
                               published_at='2026-12-16T12:00:00+08:00', uploaded_sha256='a' * 64,
                               evidence='docs/plans/evidence/operations-20261217/douyin-works.xlsx')
            cutoff = datetime.fromisoformat('2026-12-17T13:00:00+08:00')
            receipt.write_text(json.dumps(publication))
            self.assertTrue(topic_selection.record_publication(topics, receipt, cutoff))
            self.assertFalse(topic_selection.record_publication(topics, receipt, cutoff))
            self.assertEqual(topics['one']['status'], 'published')
            self.assertEqual(topics['one']['history'][-1]['candidate_match'], 'verified')
            receipt.write_text(json.dumps(dict(publication, topic='other')))
            with self.assertRaisesRegex(ValueError, 'already has a different topic'):
                topic_selection.record_publication(topics, receipt, cutoff)

    def test_machine_extension_and_duplicate_use_knowledge_and_cause(self):
        register, topics = topic_selection.load_register(topic_selection.REGISTER)
        old = topics['drip-coffee-bubble-pump']
        extension = dict(old, id='alternate', question='滤杯通气改变什么？', causal_mechanism='另一条因果',
                         similar=[dict(topic=old['id'], new_value='气路如何改变出水')])
        candidate = dict(id='alternate', topic=extension, signal_ids=[], batch={},
                         origin='original_exploration', recorded_at='2026-12-17T12:00:00+08:00')
        _, linked = topic_selection.merge_discovery(register, topics, {'alternate': candidate}, {}, {})
        self.assertIn('alternate', linked)
        duplicate = dict(old, id='duplicate', name='改题的新标题')
        _, linked = topic_selection.merge_discovery(register, topics,
            {'duplicate': dict(candidate, id='duplicate', topic=duplicate)}, {}, {})
        self.assertNotIn('duplicate', linked)
