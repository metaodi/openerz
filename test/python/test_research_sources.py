import csv
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import research_sources as rs  # noqa: E402

WINTER = datetime.date(2026, 12, 28)


def row(name, status="offen", due="", einwohner="100", kanton="LU"):
    return {"bfs_nr": "1", "gemeinde": name, "kanton": kanton, "bezirk": "", "einwohner": einwohner, "status": status,
            "openerz_region": "", "quelle_url": "", "format": "", "plattform": "", "verband": "",
            "naechste_pruefung": due, "notizen": ""}


class NextCheckTest(unittest.TestCase):
    def test_calendar_found(self):
        self.assertEqual(rs.next_check("recherchiert", "2027", WINTER), "")
        self.assertEqual(rs.next_check("ungeeignet", "", WINTER), "")

    def test_calendar_missing(self):
        self.assertEqual(rs.next_check("nicht-publiziert", "2026", WINTER), "2027-01-11")
        self.assertEqual(rs.next_check("nicht-publiziert", "2026", datetime.date(2027, 5, 1)), "2027-12-01")

    def test_target_year(self):
        self.assertEqual(rs.target_year(datetime.date(2026, 10, 31)), 2026)
        self.assertEqual(rs.target_year(datetime.date(2026, 11, 1)), 2027)

    def test_apply_result(self):
        r = row("A", "nicht-publiziert", "2026-12-20")
        result = {"status": "recherchiert", "quelle_url": "", "format": "pdf", "plattform": "", "verband": "",
                  "jahr": "2027", "notiz": "Text"}
        rs.apply_result(r, result, WINTER)
        self.assertEqual((r["status"], r["naechste_pruefung"]), ("recherchiert", ""))
        rs.apply_result(r, {**result, "status": "offen", "jahr": ""}, WINTER)
        self.assertEqual((r["status"], r["naechste_pruefung"]), ("recherchiert", "2027-01-11"))


class SelectTest(unittest.TestCase):
    def test_due(self):
        rows = [
            row("spaeter", due="2026-12-29"),
            row("leer"),
            row("klein", "nicht-publiziert", "2026-12-28"),
            row("gross", "ungeeignet", "2026-12-28", "900"),
            row("frueh", due="2026-12-01"),
            row("integriert", "integriert", "2026-12-01"),
            row("anderer Kanton", due="2026-12-01", kanton="ZG"),
        ]
        names = [r["gemeinde"] for r in rs.select(rows, [], "LU", None, ["offen"], 0, WINTER)]
        self.assertEqual(names, ["frueh", "gross", "klein"])

    def test_without_due(self):
        rows = [row("A", due="2030-01-01"), row("B", "nicht-publiziert")]
        self.assertEqual([r["gemeinde"] for r in rs.select(rows, [], "LU", None, ["offen"], 0)], ["A"])


class DataTest(unittest.TestCase):
    def test_dates_and_status(self):
        with open(rs.CSV_PATH, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["naechste_pruefung"]:
                    datetime.date.fromisoformat(r["naechste_pruefung"])
                if r["status"] == "nicht-publiziert":
                    self.assertTrue(r["naechste_pruefung"], r["gemeinde"])


if __name__ == "__main__":
    unittest.main()
