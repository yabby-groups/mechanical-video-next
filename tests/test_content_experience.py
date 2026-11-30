import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from openpyxl import Workbook

from mechanical_video_next import content_experience as experience
from mechanical_video_next.feedback_import import read_export
from mechanical_video_next.joint_timeline import binding


class ExperienceTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = self.root / 'experience.json'

    def put(self, name, content):
        path = self.root / name
        path.write_text(content)
        return path

    def test_actual_windows_and_snapshot_reimport(self):
        source = self.put('works.csv',
                          '视频ID,作品名称,发布时间,体裁,视频时长,播放量,收藏量,粉丝增量,平均播放时长,其他\n'
                          '883,工具,2026-11-01 20:00:00,1-3min视频,1:30,2000,0,6,17,999\n'
                          '884,作品图集,2026-11-01 20:30:00,图文,-,2000,-,0,-,-\n')
        for observed in ('2026-11-02T20:00:00+08:00', '2026-11-04T20:00:00+08:00',
                         '2026-11-04T20:00:00+08:00'):
            result = experience.import_source(self.store, source, account='test', observed_at=observed)
        self.assertEqual(len(result['exports']), 2)
        self.assertEqual(len(result['snapshots']), 4)
        row = result['snapshots'][0]
        self.assertEqual(row['save_rate'], 0)
        self.assertIsNone(row['like_rate'])
        self.assertEqual(row['follows_per_thousand_views'], 3)
        self.assertEqual(row['average_watch_ratio'], 17/90)
        self.assertEqual(row['unmapped_fields'], {'其他': '999'})
        videos = next(item for item in result['analysis'] if item['format'] == 'video')
        self.assertEqual([videos['same_age_hours'][str(hour)]['posts'] for hour in (24, 72, 168)], [1, 1, 0])

    def test_missing_timestamp_and_headerless_export(self):
        source = self.put('works.csv', '机构,123,88\n')
        _, rows = read_export(source, account='test', columns=['选题', '播放量', ''])
        self.assertIsNone(rows[0]['observed_at'])
        self.assertIsNone(rows[0]['saves'])
        self.assertEqual(rows[0]['unmapped_fields'], {'column_3': '88'})

    def test_title_match_keeps_snapshot_times_and_agreed_labels(self):
        source = self.put('works.csv',
                          '作品名称,发布时间,体裁,播放量\n'
                          '旧作,2026-11-01 20:00:00,视频,40\n')
        old = dict(video_id='885', title='旧作', published_at='2026-11-01T12:00:00+00:00',
                   observed_at='2026-11-02T12:00:00+00:00', format='video', views=10,
                   saves=9, content_family='机械系列', creative_strategy='相对运动')
        history = self.put('history.json', json.dumps([old]))
        experience.import_source(self.store, history, account='test')
        data = experience.import_source(self.store, source, account='test',
                                        observed_at='2026-11-04T20:00:00+08:00')
        analysis = data['analysis'][0]
        latest = analysis['latest_cumulative_varied_age']
        self.assertEqual(latest['posts'], 1)
        self.assertEqual(latest['metrics']['views']['median'], 40)
        self.assertEqual(latest['metrics']['saves']['n'], 0)
        self.assertEqual(latest['by_strategy']['相对运动']['posts'], 1)
        self.assertEqual(analysis['same_age_hours']['24']['metrics']['saves']['median'], 9)

    def test_markdown_and_excel(self):
        source = self.put('works.md', '|选题|播放量|5秒完播率|\n|---|---|---|\n|机械|250|45%|\n')
        _, rows = read_export(source, account='test')
        self.assertEqual(rows[0]['retention_5s'], .45)
        book = Workbook()
        sheet = book.active
        sheet.append(['作品ID', '体裁', '播放量', '收藏量'])
        sheet.append(['7702807987345214754', '视频', 4, 0])
        path = self.root/'作品.xlsx'
        book.save(path)
        _, rows = read_export(path, account='test')
        self.assertEqual(rows[0]['video_id'], '7702807987345214754')
        self.assertEqual(rows[0]['saves'], 0)

    def test_experiment_revision_and_episode_binding(self):
        experiment = dict(id='test', hypothesis='Use opposite motion', basis='Observation 1',
                          decision='Cut on the return', measure='7-day save rate',
                          topics=['drive'], status='hypothesis')
        source = self.put('choices.json', json.dumps([experiment]))
        result = experience.import_source(self.store, None, experiments=source)
        self.assertEqual(experience.editorial_digest(result, topics=['pump'])['experiments'], [])
        excerpt = self.root/'excerpt.json'
        experience.atomic_write(excerpt, experience.editorial_digest(result, topics=['drive']))
        choice = {'experience': {'source': binding(excerpt), 'strategy': 'test', 'decision': 'Start on drive'}}
        experience.check_episode(choice, episode=self.root)
        experiment.update(status='withdrawn', outcome_evidence='Actual window comparison')
        self.put('choices.json', json.dumps([experiment]))
        result = experience.import_source(self.store, None, experiments=source)
        self.assertEqual(len(result['experiments']), 2)
        experience.atomic_write(excerpt, experience.editorial_digest(result))
        with self.assertRaises(ValueError):
            experience.check_episode(choice, episode=self.root)
        choice['experience']['source'] = binding(excerpt)
        with self.assertRaisesRegex(ValueError, 'active strategy'):
            experience.check_episode(choice, episode=self.root)
