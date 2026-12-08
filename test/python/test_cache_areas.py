import csv
import os
import sys
import tempfile
import unittest

from openerzpy.file import cache

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import compare_data  # noqa: E402


def row(area, col_date, waste_type="waste", region="testregion"):
    return {
        "region": region, "zip": "6000", "area": area, "station": "",
        "waste_type": waste_type, "col_date": col_date, "description": "",
    }


def mapping(area, tour, region="testregion"):
    return {"region": region, "area": area, "tour": tour}


class ExpandAreasTest(unittest.TestCase):
    def test_rows_are_repeated_for_each_area_of_the_tour(self):
        tours = [row("1", "2026-01-05"), row("2", "2026-01-06")]
        areas = [mapping("Bahnhofstrasse", "1"), mapping("Haldenstrasse 4-34 gerade", "1"), mapping("Weg", "2")]
        result = cache.expand_areas(tours, areas)
        self.assertEqual(
            sorted((r["area"], r["col_date"]) for r in result),
            [
                ("Bahnhofstrasse", "2026-01-05"),
                ("Haldenstrasse 4-34 gerade", "2026-01-05"),
                ("Weg", "2026-01-06"),
            ],
        )
        # the input rows are not changed
        self.assertEqual(tours[0]["area"], "1")

    def test_rows_without_area_are_kept_and_tours_without_area_dropped(self):
        tours = [row("", "2026-01-05"), row("9", "2026-01-06")]
        result = cache.expand_areas(tours, [mapping("Weg", "1")])
        self.assertEqual([(r["area"], r["col_date"]) for r in result], [("", "2026-01-05")])

    def test_mapping_of_other_region_is_ignored(self):
        result = cache.expand_areas([row("1", "2026-01-05")], [mapping("Weg", "1", region="other")])
        self.assertEqual(result, [])


class WriteAreasTest(unittest.TestCase):
    def test_sorted_unique_and_quoted(self):
        fd, path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            cache.write_areas(path, [mapping("Weg", "2"), mapping("allee", "1"), mapping("Weg", "2")])
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertEqual(lines, [
                '"region","area","tour"',
                '"testregion","allee","1"',
                '"testregion","Weg","2"',
            ])
            self.assertEqual(cache.load_rows(path)[1], mapping("Weg", "2"))
        finally:
            os.remove(path)


class MultipleToursTest(unittest.TestCase):
    """An area can belong to several tours, e.g. one per waste type (Schaffhausen)."""

    def test_expand_area_with_several_tours(self):
        tours = [row("waste-1", "2026-01-05"), row("paper-2", "2026-01-06", waste_type="paper")]
        areas = [mapping("Weg", "waste-1"), mapping("Weg", "paper-2"), mapping("Gasse", "waste-1")]
        result = cache.expand_areas(tours, areas)
        self.assertEqual(
            sorted((r["area"], r["waste_type"]) for r in result),
            [("Gasse", "waste"), ("Weg", "paper"), ("Weg", "waste")],
        )

    def test_write_keeps_all_tours_of_an_area(self):
        fd, path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            cache.write_areas(path, [mapping("Weg", "waste-1"), mapping("Weg", "paper-2")])
            self.assertEqual(
                [(r["area"], r["tour"]) for r in cache.load_rows(path)],
                [("Weg", "paper-2"), ("Weg", "waste-1")],
            )
        finally:
            os.remove(path)

    def test_area_changes_with_several_tours(self):
        old = [mapping("A", "waste-1"), mapping("A", "paper-1"), mapping("B", "waste-1")]
        new = [mapping("A", "paper-1"), mapping("A", "waste-1"), mapping("B", "waste-2")]
        added, removed, moved = compare_data.area_changes(old, new)
        self.assertEqual((added, removed, moved), (set(), set(), {("testregion", "B")}))


class AreaChangesTest(unittest.TestCase):
    def test_added_removed_and_moved_areas(self):
        old = [mapping("A", "1"), mapping("B", "1"), mapping("C", "2")]
        new = [mapping("A", "1"), mapping("B", "2"), mapping("D", "2")]
        added, removed, moved = compare_data.area_changes(old, new)
        self.assertEqual(added, {("testregion", "D")})
        self.assertEqual(removed, {("testregion", "C")})
        self.assertEqual(moved, {("testregion", "B")})


class CompareDataAreasTest(unittest.TestCase):
    """compare_data.py compares <region>_tours.csv and <region>_areas.csv for regions with `cache: areas`."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = __import__("pathlib").Path(self.tmp.name)
        (self.root / "config" / "regions").mkdir(parents=True)
        (self.root / "cache").mkdir()
        (self.root / "csv" / "testregion").mkdir(parents=True)
        (self.root / "config" / "regions" / "testregion.yml").write_text(
            "region: testregion\nstart_date: 2026-01-01\nend_date: 2099-12-31\nstatus: done\n"
            "cache:\n  calendar: cache/testregion.csv\n  areas: cache/testregion_areas.csv\n"
            "collections:\n  waste: ~\n",
            encoding="utf-8",
        )
        self.old_root = compare_data.ROOT
        compare_data.ROOT = self.root

    def tearDown(self):
        compare_data.ROOT = self.old_root
        self.tmp.cleanup()

    def write_calendar(self, path, rows):
        compare_data.write_cache(self.root / path, rows)

    def run_compare(self):
        report = self.root / "report.md"
        argv = sys.argv
        sys.argv = ["compare_data.py", "--report", str(report), "--apply"]
        try:
            compare_data.main()
        finally:
            sys.argv = argv
        return report.read_text(encoding="utf-8")

    def test_unchanged_tours_and_areas(self):
        rows = [row("1", "2098-01-05")]
        areas = [mapping("Weg", "1")]
        self.write_calendar("cache/testregion.csv", rows)
        cache.write_areas(self.root / "cache/testregion_areas.csv", areas)
        self.write_calendar("csv/testregion/testregion_tours.csv", rows)
        cache.write_areas(self.root / "csv/testregion/testregion_areas.csv", areas)
        # the calendar per area must not be compared with the cache per tour
        self.write_calendar("csv/testregion/testregion.csv", cache.expand_areas(rows, areas))
        self.assertIn("unverändert", self.run_compare())

    def test_changed_areas_are_applied(self):
        rows = [row("1", "2098-01-05"), row("2", "2098-01-06")]
        self.write_calendar("cache/testregion.csv", rows)
        cache.write_areas(self.root / "cache/testregion_areas.csv", [mapping("Weg", "1")])
        self.write_calendar("csv/testregion/testregion_tours.csv", rows)
        cache.write_areas(
            self.root / "csv/testregion/testregion_areas.csv", [mapping("Weg", "2"), mapping("Gasse", "1")]
        )
        report = self.run_compare()
        self.assertIn("Gebiete: 1 neu, 0 entfernt, 1 andere Tour", report)
        with open(self.root / "cache/testregion_areas.csv", encoding="utf-8") as f:
            self.assertEqual(
                [(r["area"], r["tour"]) for r in csv.DictReader(f)], [("Gasse", "1"), ("Weg", "2")]
            )

    def test_missing_areas_file_is_reported_as_failed(self):
        rows = [row("1", "2098-01-05")]
        self.write_calendar("cache/testregion.csv", rows)
        cache.write_areas(self.root / "cache/testregion_areas.csv", [mapping("Weg", "1")])
        self.write_calendar("csv/testregion/testregion_tours.csv", rows)
        self.assertIn("Skript fehlgeschlagen", self.run_compare())


if __name__ == "__main__":
    unittest.main()
