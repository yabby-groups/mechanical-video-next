from argparse import Namespace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

from mechanical_video_next import douyin_inspiration as mobile
from mechanical_video_next import joint_timeline as joint, topic_discovery as discovery, topic_selection
from scripts.common import writejson


class TopicDiscoveryTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.store = self.root / 'batches'
        self.now = datetime(2026, 12, 7, 1, tzinfo=timezone.utc)
        for module, field, path in [
            (discovery, 'STORE', self.store), (topic_selection, 'ACCOUNT_EVIDENCE', self.root/'none'),
            (mobile, 'INBOX', self.root/'inbox'), (mobile, 'ARCHIVE', self.root/'screenshots'),
        ]:
            patcher = patch.object(module, field, path)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.args = Namespace(next_topic='', topic_register=None, account_evidence=None,
                              as_of=None, observations=None, content_experience=self.root/'absent',
                              offline_discovery=True, discovery_input=None)

    def signal(self, *, source=None, observed_at=None):
        stamp = observed_at or self.now
        row = dict(platform='douyin', type='mobile_inspiration', key='原理知识', original='原理知识',
                   column='为你推荐', observation_basis='screenshot' if source else 'user_transcription',
                   observed_at=stamp.isoformat(), expires_at=(stamp+timedelta(days=1)).isoformat(),
                   scope='网页之外的手机栏目观察', credibility='provided',
                   metrics=dict(works=15, participants='UNKNOWN', recommendation_labels=['高热涨粉']))
        if source:
            row['evidence'] = joint.binding(source)
        return row

    def import_rows(self, stamp, *, signals=(), candidates=()):
        path = self.root/'batch.json'
        writejson(path, dict(version=1, recorded_at=stamp.isoformat(), signals=list(signals),
                             candidates=list(candidates)))
        return discovery.import_batch(path, self.store)

    def research(self, key, topic, signal):
        return dict(id=key, topic=topic, origin='douyin_mobile', audience='工程入门观众',
                    conversion='用受控的工作状态比较接触和失效', feasibility='以型号资料核对',
                    disposition='参与比较', signal_ids=[discovery.signal_id(signal)])

    def test_inbox_copy_reuses_verified_screenshot_and_keeps_counts_separate(self):
        mobile.INBOX.mkdir()
        image = mobile.INBOX/'first.png'
        Image.new('RGB', (5, 5), 'white').save(image)
        shutil.copyfile(image, mobile.INBOX/'identical.png')
        queue = mobile.queue(set())
        self.assertEqual(len(queue['pending']), 1)
        stored = queue['pending'][0]
        signal = self.signal(source=image)
        self.import_rows(self.now, signals=[signal])
        image.unlink()
        signals, _, _, errors = discovery.review(self.store, as_of=self.now)
        row = signals[discovery.signal_id(signal)]
        self.assertFalse(errors)
        self.assertEqual(row['metrics']['works'], 15)
        self.assertEqual(row['metrics']['participants'], 'UNKNOWN')
        self.assertFalse(mobile.queue({stored['sha256']})['pending'])
        signal = self.signal()
        signal['metrics']['attributed_followers'] = 15
        with self.assertRaisesRegex(ValueError, 'numeric performance'):
            self.import_rows(self.now, signals=[signal])

    def test_revisions_freshness_and_bound_candidate(self):
        first = self.signal()
        base = self.import_rows(self.now, signals=[first])
        topic = dict(id='recent-signal', name='新机构', status='candidate', question='为什么分两次动作？',
                     applications=['工业制造'], principles=['传动'], sources=[])
        candidate = self.research('recent-signal', topic, first)
        revision_path = self.import_rows(self.now, candidates=[candidate])
        self.assertEqual(revision_path, self.import_rows(self.now, candidates=[candidate]))
        later = self.now + timedelta(hours=1)
        updated = self.signal(observed_at=later)
        updated['metrics']['works'] = 25
        self.import_rows(later, signals=[updated])
        signals, research, revisions, errors = discovery.review(self.store, as_of=later)
        key = discovery.signal_id(first)
        self.assertEqual((signals[key]['freshness'], signals[key]['observations']), ('CURRENT', 2))
        self.assertEqual(signals[key]['history'][0]['metrics']['works'], 15)
        self.assertEqual(signals[key]['history'][0]['scope'], first['scope'])
        provenance = discovery.provenance(research['recent-signal'], revisions)
        self.assertEqual(Path(provenance['signals'][key]['path']), base.resolve())
        discovery.validate_provenance('recent-signal', provenance, root=self.root, decided_at=later.isoformat())
        base.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'missing or changed'):
            discovery.validate_provenance('recent-signal', provenance, root=self.root, decided_at=later.isoformat())
        future, _, _, errors = discovery.review(self.store, as_of=later+timedelta(days=2))
        self.assertEqual(future[key]['freshness'], 'EXPIRED')
        self.assertEqual(len(errors), 1)

    def test_portable_discovery_binding_records_completed_production(self):
        signal = self.signal()
        topic = 'recent-signal'
        batch = self.import_rows(self.now, signals=[signal],
                                 candidates=[self.research(topic, dict(id=topic), signal)])
        _, research, revisions, _ = discovery.review(self.store, as_of=self.now)
        canonical = discovery.provenance(research[topic], revisions)
        episode = self.root/'episode'
        episode.mkdir()
        copy = episode/'discovery.json'
        shutil.copyfile(batch, copy)
        source = dict(path=copy.name, sha256=joint.binding(copy)['sha256'])
        portable = dict(candidate=source, origin=canonical['origin'],
                        signals={discovery.signal_id(signal): source})
        self.assertTrue(discovery.same_provenance(portable, canonical))
        account = episode/'account.json'
        writejson(account, {})
        selection = dict(account_evidence=dict(path=account.name, sha256=joint.binding(account)['sha256']),
                         decision=dict(topic=topic, discovery=portable, decided_at=self.now.isoformat()))
        timeline = episode/'timeline.json'
        writejson(timeline, dict(creative=dict(topic_selection=selection)))
        media = episode/'candidate.mp4'
        media.write_bytes(b'media identity')
        receipt = episode/'completed.json'
        writejson(receipt, dict(version=1, recorded_at=self.now.isoformat(), productions=[
            dict(topic=topic, format='video', timeline=joint.binding(timeline), media=joint.binding(media))]))
        discovery.import_batch(receipt, self.store)
        self.assertEqual(discovery.production_links(self.store, as_of=self.now)[topic]['origin'],
                         canonical['origin'])
        copy.write_text('{}')
        changed = dict(portable, candidate=joint.binding(copy))
        self.assertFalse(discovery.same_provenance(changed, canonical))
        self.assertEqual(discovery.production_links(self.store, as_of=self.now), {})

    def test_actual_review_merges_candidates_and_deduplicates_history(self):
        row = self.signal()
        _, topics = topic_selection.load_register(topic_selection.REGISTER)
        duplicate = dict(topics['kettle'], id='duplicate-kettle', status='candidate')
        new_topic = dict(duplicate, id='recent-signal', name='新设备', aliases=[],
                         question='为什么分两次动作？', similar=[])
        self.import_rows(self.now, signals=[row], candidates=[
            self.research('duplicate-kettle', duplicate, row), self.research('recent-signal', new_topic, row)])
        result = topic_selection.review(self.args)
        self.assertIn('recent-signal', {candidate['id'] for candidate in result['candidates']})
        self.assertIn('kettle', result['discovery']['research']['duplicate-kettle']['duplicate_of'])
        self.assertEqual(result['discovery']['capture']['status'], 'NOT_REQUESTED')

    def test_register_only_the_new_candidate_bound_to_the_rendered_batch(self):
        from copy import deepcopy
        register, topics = topic_selection.load_register(topic_selection.REGISTER)
        persisted = deepcopy(register)
        new = dict(topics['kettle'], id='my-new-valve', name='阀门', status='candidate', history=[])
        register['topics'].append(new)
        key = new['id']
        linked = {key: {'batch': {'sha256': 'v1'}}}
        links = {key: dict(candidate_sha256='another', recorded_at=self.now.isoformat(),
                           timeline=dict(sha256='timeline'), media=dict(sha256='preview'))}
        promote = lambda: topic_selection.register_new_productions(persisted, register, linked, links)
        self.assertNotIn(key, promote())
        links[key]['candidate_sha256'] = 'v1'
        self.assertEqual(topic_selection.apply_production_links(promote(), links), [key])
        self.assertEqual(topic_selection.apply_production_links(promote(), links), [])
        self.assertEqual(promote()[key]['status'], 'in_production')
        self.assertEqual(len(promote()[key]['history']), 1)

    def test_recent_douyin_works_distinguishes_video_from_search_and_other_platforms(self):
        work = dict(platform='douyin', type='peer_work', freshness='CURRENT',
                    url='https://www.douyin.com/video/123', published_at=self.now.isoformat())
        signals = {
            'recent': work,
            'old': dict(work, published_at=(self.now - timedelta(days=31)).isoformat()),
            'undated': dict(work, published_at='UNKNOWN'),
            'search': dict(work, type='hot_search', url='https://www.douyin.com/search/工程'),
            'other_platform': dict(work, platform='bilibili', url='https://www.bilibili.com/video/BV123'),
            'expired': dict(work, freshness='EXPIRED'),
        }
        self.assertEqual(discovery.recent_douyin_works(signals, as_of=self.now), {'recent': work})

    def test_browser_failure_preserves_prior_observations(self):
        signal = self.signal()
        self.import_rows(self.now, signals=[signal])
        with patch.object(discovery, 'BROWSER', self.root/'unavailable'):
            capture = discovery.collect(self.store, self.now, force=True)
        self.assertEqual(capture['status'], 'UNAVAILABLE')
        self.assertIn(discovery.signal_id(signal), discovery.review(self.store, as_of=self.now)[0])

    def test_publish_copy_is_current_and_outcomes_use_actual_age(self):
        signal = self.signal()
        key = discovery.signal_id(signal)
        candidate = {'publication': dict(title='原理', body='研究过程', tags=['#原理知识'], match_reason='本集可见原理',
                                         mobile_signal_ids=[key])}
        self.import_rows(self.now, signals=[signal])
        signals, _, _, _ = discovery.review(self.store, as_of=self.now)
        self.assertEqual(mobile.publication(candidate, signals)['mobile_topics'][0]['topic'], '原理知识')
        expired, _, _, _ = discovery.review(self.store, as_of=self.now+timedelta(days=2))
        self.assertIsNone(mobile.publication(candidate, expired))
        snap = dict(platform='douyin', account_id='episode', video_id='work', format='video',
                    topic_id='built', published_at=self.now.isoformat(),
                    observed_at=(self.now+timedelta(hours=24)).isoformat(), attributed_followers=3)
        rows = discovery.outcomes([snap], {'built': {'origin': 'douyin_mobile'}})
        self.assertEqual([(r['target_age_hours'], r['origin'], r['attributed_followers']) for r in rows],
                         [(24, 'douyin_mobile', 3)])
        self.assertIsNone(rows[0]['shares'])
        rows[0]['shares'] = 4
        cohort = discovery.compare_outcomes(rows)[0]
        self.assertEqual(cohort['metrics']['shares']['n'], 1)
        self.assertEqual(cohort['metrics']['likes']['n'], 0)
