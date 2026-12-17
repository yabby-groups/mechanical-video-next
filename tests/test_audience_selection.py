import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from mechanical_video_next import feedback, topic_selection
from scripts.common import filehash


class AudienceSelectionTests(unittest.TestCase):
    def test_default_archive_retains_metrics_when_local_video_was_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local = root / 'local.mp4'
            local.write_bytes(b'original')
            observations = root / 'observations.json'
            observations.write_text(json.dumps([dict(
                platform='douyin', video_id='one', views=800, attributed_followers=3,
                local_media=dict(path=local.name, sha256=filehash(local)),
            )]))
            document = root / 'account.json'
            document.write_text(json.dumps(dict(
                version=3, observed_at='2026-12-04T22:00:00+08:00', sources={},
                observations=[dict(path=observations.name, sha256=filehash(observations))],
            )))
            args = SimpleNamespace(topic_register=None, account_evidence=None, observations=[],
                                   as_of=None, next_topic='',
                                   content_experience=root / 'absent-experience.json')
            with (patch.object(topic_selection, 'ACCOUNT_EVIDENCE', document),
                  patch.object(topic_selection.operations_archive, 'load', return_value=([], [], {}))):
                self.assertNotIn('unavailable_local_media', topic_selection.review(args))
                local.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'local_media binding'):
                    topic_selection.review(args)
                local.unlink()
                result = topic_selection.review(args)
                self.assertEqual(result['account_history'][0]['lifetime']['attributed_followers'], 3)
                self.assertEqual(result['unavailable_local_media'][0]['video_id'], 'one')
                self.assertTrue(result['decision_needs_review'])
                args.account_evidence = document
                with self.assertRaisesRegex(ValueError, 'local_media binding'):
                    topic_selection.review(args)

    def test_separate_lifetime_and_segmented_same_age(self):
        start = dict(video_id='id', account_id='a', platform='douyin',
                     published_at='2026-11-01T10:00:00+08:00',
                     observed_at='2026-11-02T10:00:00+08:00',
                     views=80, attributed_followers=2, fan_view_share=.1,
                     recommendation_share=.75, applications=['工具'], principles=['锁止'])
        later = dict(start, observed_at='2026-11-03T10:00:00+08:00', views=100,
                     attributed_followers='UNKNOWN', fan_view_share=None, recommendation_share=None)
        other = dict(start, platform='xiaohongshu', attributed_followers=0, nonfan_views=72)
        accounts = list(feedback.account_history(map(feedback.ingest, [start, later, other])))
        douyin, xiaohongshu = accounts
        self.assertEqual(douyin['lifetime']['attributed_followers'], 2)
        self.assertEqual(douyin['lifetime']['follows_per_thousand_views'], 25)
        self.assertEqual(douyin['contribution']['principles']['锁止']['attributed_followers'], 2)
        self.assertEqual(douyin['latest_metrics']['views']['median'], 100)
        self.assertEqual(douyin['windows'][24]['fan_vs_recommendation']['n'], 1)
        self.assertEqual(douyin['windows'][72]['posts'], 0)
        self.assertEqual(xiaohongshu['lifetime']['attributed_followers'], 0)
        self.assertEqual(xiaohongshu['latest_metrics']['follows_per_thousand_nonfan_views']['median'], 0)
        self.assertIsNone(feedback.ingest(start)['follows_per_thousand_nonfan_views'])

    def test_producer_uses_a_versioned_decision_and_protects_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'detail.txt'
            source.write_text('platform evidence')
            obs = root / 'observations.json'
            obs.write_text(json.dumps([dict(platform='douyin', video_id='one',
                                            observed_at='2026-11-29T08:00:00+08:00')]))
            document = root / 'account.json'
            decision = dict(mode='open_discovery', topic='torque',
                            decided_at='2026-11-29T09:00:00+08:00', evidence_ids=['detail'],
                            primary_platform='douyin',
                            operating_goal=dict(stage='Recovery', objective='Reach', metric='7-day views',
                                                core_audience_evidence='Prior work', reason='Audience evidence',
                                                evidence_ids=['detail']),
                            supporting_observations=[dict(platform='xiaohongshu', finding='Related demand',
                                                          evidence_ids=['detail'])],
                            portfolio=[dict(topic=topic, role='core', stock_hypothesis='Stock audience',
                                            growth_hypothesis='New viewers', mechanical_discovery='Moving parts',
                                            verification='Viewers by age')
                                       for topic in ('torque', 'lockstitch')],
                            stock_hypothesis='Stock audience', growth_hypothesis='New viewers',
                            verification='Read same-age snapshots', uncertainty='Traffic unknown',
                            compared=[dict(topic=topic, content='Value', feasibility='Evidence',
                                           disposition='Compare') for topic in ('torque', 'lockstitch')])
            document.write_text(json.dumps(dict(
                version=3, observed_at='2026-11-29T08:00:00+08:00',
                sources={'detail': dict(path=source.name, sha256=filehash(source))},
                observations=[dict(path=obs.name, sha256=filehash(obs))],
                decision=decision)))
            register = json.loads(topic_selection.REGISTER.read_text())
            selected = ('torque', 'lockstitch')
            register['future'] = list(dict.fromkeys([*selected, *register['future']]))
            for topic in register['topics']:
                if topic['id'] in selected:
                    topic['status'] = 'candidate'
                    for key in ('local_film', 'local_film_on', 'status_evidence'):
                        topic.pop(key, None)
            registry_snapshot = root / 'register.json'
            registry_snapshot.write_text(json.dumps(register))
            args = SimpleNamespace(topic_register=registry_snapshot, account_evidence=document, observations=[],
                                   as_of=None, next_topic='', content_experience=root / 'no-experience.json')
            result = topic_selection.review(args)
            self.assertFalse(result['decision_needs_review'])
            self.assertEqual(result['last_decision']['topic'], 'torque')
            self.assertEqual(result['last_decision']['portfolio'][0]['topic'], 'torque')
            self.assertTrue(set(selected) <= {topic['id'] for topic in result['candidates']})
            self.assertEqual(result['research_handoff']['topic_id'], 'torque')
            self.assertTrue(all(lead['status'] == 'UNKNOWN'
                                for lead in result['research_handoff']['leads']))
            selection = result['episode_topic_selection']
            topic_selection.validate_episode_selection(selection, episode=root)
            evidence, _ = topic_selection.read_account_evidence(document)
            with self.assertRaisesRegex(ValueError, 'lead the single candidate portfolio'):
                topic_selection.validate_decision(dict(decision, topic='lockstitch'), evidence)
            with self.assertRaisesRegex(ValueError, 'Douyin operating goal'):
                topic_selection.validate_decision(dict(decision, primary_platform='xiaohongshu'), evidence)
            with self.assertRaisesRegex(ValueError, 'evidence only'):
                topic_selection.validate_decision(dict(decision, supporting_observations=[
                    dict(decision['supporting_observations'][0], preferred_topic='lockstitch'),
                ]), evidence)
            old_document = root / 'old.json'
            legacy = dict(decision, operating_goals={'xiaohongshu': {'preferred_topic': 'lockstitch'}})
            old_document.write_text(json.dumps(dict(evidence, version=2, decision=legacy)))
            args.account_evidence = old_document
            archived = topic_selection.review(args)
            self.assertTrue(archived['decision_needs_review'])
            self.assertEqual(set(archived['last_decision']), {'topic', 'decided_at'})
            topic_selection.validate_episode_selection(dict(
                decision=legacy, account_evidence=dict(path=old_document.name, sha256=filehash(old_document)),
            ), episode=root)
            args.account_evidence = document
            newer = root / 'newer.json'
            args.observations = [newer]
            newer.write_text(json.dumps([dict(platform='xiaohongshu', video_id='two',
                                              observed_at='2026-11-30T08:30:00+08:00')]))
            self.assertFalse(topic_selection.review(args)['decision_needs_review'])
            newer.write_text(json.dumps([dict(platform='douyin', video_id='two',
                                              observed_at='2026-11-29T08:30:00+08:00')]))
            stale = topic_selection.review(args)
            self.assertTrue(stale['decision_needs_review'])
            self.assertNotIn('episode_topic_selection', stale)
            source.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'missing or changed'):
                topic_selection.validate_episode_selection(selection, episode=root)

    def test_exploration_and_user_choice_can_proceed_with_unknown_data(self):
        decision = dict(mode='user_specified', topic='any machine',
                        decided_at='2026-11-29T09:00:00+08:00',
                        stock_hypothesis='UNKNOWN', growth_hypothesis='UNKNOWN',
                        verification='Compare after publishing', uncertainty='Missing evidence')
        topic_selection.validate_decision(decision, {})
        with self.assertRaisesRegex(ValueError, 'competing topics'):
            topic_selection.validate_decision(dict(decision, mode='exploration'), {})
        with self.assertRaisesRegex(ValueError, 'references'):
            topic_selection.validate_decision(dict(decision, mode='open_discovery'), {})
