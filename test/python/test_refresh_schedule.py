import datetime
import os
import sys
import tempfile
import unittest
from types import MappingProxyType

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import compare_data  # noqa: E402
import refresh_schedule  # noqa: E402

TODAY = datetime.date(2026, 12, 19)


class LastSuccessesTest(unittest.TestCase):
    def test_latest_successful_download_per_script(self):
        jobs = [
            ("Download zeba", "success", "2026-12-02T05:10:00Z"),
            ("Download zeba", "success", "2026-12-16T05:10:00Z"),
            ("Download zeba", "failure", "2026-12-18T05:10:00Z"),
            ("Download real", "success", "2026-12-01T05:10:00Z"),
        ]
        self.assertEqual(
            refresh_schedule.last_successes(jobs),
            {"zeba": datetime.date(2026, 12, 16), "real": datetime.date(2026, 12, 1)},
        )

    def test_skipped_jobs_and_other_jobs_dont_count(self):
        jobs = [
            ("Download zeba (übersprungen)", "success", "2026-12-18T05:10:00Z"),
            ("List regions", "success", "2026-12-18T05:00:00Z"),
            ("Compare and update pull request", "success", "2026-12-18T05:20:00Z"),
            ("Download real", "", ""),  # still running
        ]
        self.assertEqual(refresh_schedule.last_successes(jobs), {})


class SelectSkipsTest(unittest.TestCase):
    intervals = MappingProxyType({"zeba": 30})
    scripts = ("zeba", "real")

    def test_script_downloaded_within_interval_is_skipped(self):
        successes = {"zeba": datetime.date(2026, 12, 2), "real": datetime.date(2026, 12, 18)}
        self.assertEqual(
            refresh_schedule.select_skips(self.intervals, self.scripts, successes, TODAY),
            {"zeba": datetime.date(2026, 12, 2)},
        )

    def test_script_is_downloaded_after_interval(self):
        successes = {"zeba": datetime.date(2026, 11, 19)}  # exactly 30 days ago
        self.assertEqual(refresh_schedule.select_skips(self.intervals, self.scripts, successes, TODAY), {})

    def test_script_without_successful_download_is_downloaded(self):
        self.assertEqual(refresh_schedule.select_skips(self.intervals, self.scripts, {}, TODAY), {})

    def test_explicit_script_and_ignore_intervals_override(self):
        successes = {"zeba": datetime.date(2026, 12, 18)}
        select = refresh_schedule.select_skips
        self.assertEqual(select(self.intervals, self.scripts, successes, TODAY, explicit={"zeba"}), {})
        self.assertEqual(select(self.intervals, self.scripts, successes, TODAY, ignore_intervals=True), {})

    def test_intervals_file_is_valid(self):
        intervals = refresh_schedule.load_intervals()
        for script in intervals:
            self.assertTrue(
                os.path.exists(os.path.join(refresh_schedule.ROOT, "csv", script, f"{script}.py")),
                f"no script csv/{script}/{script}.py",
            )

    def test_invalid_interval_raises(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
            f.write("zeba: monthly\n")
        try:
            with self.assertRaises(ValueError):
                refresh_schedule.load_intervals(f.name)
        finally:
            os.unlink(f.name)


class LoadSkippedTest(unittest.TestCase):
    def test_regions_with_date_of_last_download(self):
        with tempfile.TemporaryDirectory() as d:
            for region in ("baar", "cham"):
                with open(os.path.join(d, f"{region}.txt"), "w", encoding="utf-8") as f:
                    f.write("2026-12-17\n")
            self.assertEqual(compare_data.load_skipped(d), {"baar": "2026-12-17", "cham": "2026-12-17"})

    def test_missing_directory(self):
        self.assertEqual(compare_data.load_skipped(None), {})
        self.assertEqual(compare_data.load_skipped("/does/not/exist"), {})


if __name__ == "__main__":
    unittest.main()
