"""Bounded capture behavior without opening a real browser."""
from contextlib import nullcontext
from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from zoneinfo import ZoneInfo

from mechanical_video_next import operations_archive
from operations.import_exports import channel_daily_sources
from operations.diagnose import account_window


class CreatorObservationTests(unittest.TestCase):
    def test_account_window_separates_snapshot_totals_from_attribution(self):
        data = [['日期', '吸粉量', '脱粉量', '总粉丝量'], ['2026-12-25', 3, 0, 101], ['2026-12-24', 1, 2, 98]]
        sheet = dict(platform='douyin', window_start='2026-12-24', window_end='2026-12-25',
                     sheets=dict(Sheet1=data))
        totals = account_window(sheet)
        self.assertEqual((totals['粉丝净增'], totals['期末粉丝']), (2, 101))
        self.assertIsNone(totals['收益原值'])
        data[2][2] = None
        self.assertNotIn('粉丝净增', account_window(sheet))
        data[2][0] = data[1][0]
        self.assertFalse(account_window(sheet)['window_complete'])
        note = dict(platform='xiaohongshu', sheets={
            '账号总体观看数据': [['指标', '数值'], ['观看', 16], ['观看环比(%)', 5]],
            '观看趋势': [['日期', '数值'], ['2026-12-25', 16]]})
        self.assertEqual(account_window(note), {'观看': 16, '收益原值': None})

    def test_browser_capture_imports_a_new_timestamped_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            now = datetime(2026, 12, 26, 18, 0, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            captured = {"status": "OBSERVED", "platforms": {"douyin": [], "xiaohongshu": [],
                                                                 "wechat_channels": []}}
            process = Mock(returncode=0, stdout="CREATOR_CAPTURE " + json.dumps(captured), stderr="")
            with patch.object(operations_archive, "ROOT", root), \
                    patch.object(operations_archive, "BROWSER", root / "ego-browser"), \
                    patch("mechanical_video_next.workflow.lock", return_value=nullcontext()), \
                    patch("mechanical_video_next.operations_archive.subprocess.run", return_value=process), \
                    patch("operations.import_exports.import_exports", return_value={"status": "imported"}) as importer:
                (root / "scripts").mkdir()
                (root / "scripts/creator_observations.js").write_text("const outputDir = OUTPUT_DIR;")
                operations_archive.BROWSER.touch()
                outcome = operations_archive.collect_current(now, force=True)
                importer.assert_called_once_with(root / "output/operations/live-capture/2026-12-26-180000",
                                                 root / "operations/observations", "2026-12-26-180000")
                self.assertEqual(outcome["status"], "OBSERVED")
                self.assertEqual(outcome["observations"], {"status": "imported"})

    def test_successful_capture_uses_recent_observation_during_cooldown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store = root / "output/operations/live-capture"
            store.mkdir(parents=True)
            earlier = "2026-12-26T12:00:00+08:00"
            (store / "latest.json").write_text(json.dumps({"status": "OBSERVED", "attempted_at": earlier,
                                                           "observations": {"outputs": {"2026-12-26-work-rows.json": 3}}}))
            now = datetime(2026, 12, 26, 17, 59, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            with patch.object(operations_archive, "ROOT", root), \
                    patch("mechanical_video_next.workflow.lock", return_value=nullcontext()), \
                    patch("mechanical_video_next.operations_archive.subprocess.run") as runner:
                result = operations_archive.collect_current(now)
                runner.assert_not_called()
            self.assertEqual(result["status"], "COOLDOWN")
            self.assertEqual(result["observations"]["outputs"]["2026-12-26-work-rows.json"], 3)

    def test_browser_timeout_imports_exports_already_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            now = datetime(2026, 12, 26, 18, 5, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            raw = root / "output/operations/live-capture/2026-12-26-180500"

            def timeout_after_export(*_args, **_kwargs):
                (raw / "douyin-works.xlsx").write_bytes(b"captured")
                raise __import__("subprocess").TimeoutExpired("ego-browser", 90)

            with patch.object(operations_archive, "ROOT", root), \
                    patch.object(operations_archive, "BROWSER", root / "ego-browser"), \
                    patch("mechanical_video_next.workflow.lock", return_value=nullcontext()), \
                    patch("mechanical_video_next.operations_archive.subprocess.run", side_effect=timeout_after_export), \
                    patch("operations.import_exports.import_exports", return_value={"status": "imported"}):
                (root / "scripts").mkdir()
                (root / "scripts/creator_observations.js").write_text("const outputDir = OUTPUT_DIR;")
                operations_archive.BROWSER.touch()
                outcome = operations_archive.collect_current(now, force=True)
            self.assertEqual(outcome["status"], "PARTIAL")
            self.assertIn("douyin-works.xlsx", outcome["captured_files"])

    def test_browser_script_uses_existing_pages_and_read_only_exports(self):
        script = (Path(__file__).resolve().parents[1] / "scripts/creator_observations.js").read_text()
        self.assertIn('https://creator.douyin.com/creator-micro/content/manage', script)
        self.assertIn('https://creator.xiaohongshu.com/statistics/data-analysis', script)
        self.assertIn('https://channels.weixin.qq.com/platform/statistic/post', script)
        self.assertIn('waitForEvent("download"', script)
        self.assertIn('status: "LOGIN_REQUIRED"', script)
        self.assertNotIn('process.env', script)

    def test_archived_channels_daily_csv_keeps_unknown_time_and_deduplicates_exact_rows(self):
        result = channel_daily_sources()
        self.assertEqual(result["summary"], {
            "snapshots": 4,
            "source_rows": 74,
            "unique_metric_date_rows": 60,
            "duplicate_source_rows": 14,
            "existing_core_matches": 20,
            "added_to_existing_daily": 0,
        })
        self.assertEqual({snapshot["archive_date"] for snapshot in result["snapshots"]},
                         {"2026-12-18", "2026-12-20"})
        self.assertTrue(all(snapshot["observed_at"] == "UNKNOWN" for snapshot in result["snapshots"]))
        self.assertTrue(all(len(snapshot["source_sha256"]) == 64 for snapshot in result["snapshots"]))
        self.assertTrue(all(row["source_row_id"] and row["raw_fields"]
                            for snapshot in result["snapshots"] for row in snapshot["rows"]))


if __name__ == "__main__":
    unittest.main()
