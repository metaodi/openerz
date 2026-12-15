import glob
import os
import tempfile
import textwrap
import unittest
from datetime import date, timedelta

import yaml

from openerzpy import summary


def weekly(start, weeks, count, step=7):
    return [start + timedelta(days=step * k) for k in range(count)]


class FormatTest(unittest.TestCase):
    def test_dates_text(self):
        dates = [date(2027, 3, 12), date(2027, 3, 13), date(2027, 3, 14), date(2027, 10, 29), date(2027, 10, 31)]
        self.assertEqual(summary.dates_text(dates), "12.–14. März und 29. und 31. Oktober")

    def test_dates_text_years(self):
        dates = [date(2026, 12, 24), date(2026, 12, 31), date(2027, 1, 7)]
        self.assertEqual(summary.dates_text(dates, year=True), "24. und 31. Dezember 2026 und 7. Januar 2027")

    def test_dates_text_too_many(self):
        self.assertIsNone(summary.dates_text(weekly(date(2027, 1, 4), 1, summary.MAX_LISTED_DATES + 1)))


class DescribeTest(unittest.TestCase):
    period = (date(2027, 1, 1), date(2027, 12, 31))

    def describe(self, dates):
        return summary.describe(dates, *self.period)

    def test_weekly_whole_period(self):
        mondays = [d for d in summary.days_between(*self.period) if d.weekday() == 0]
        self.assertEqual(self.describe(mondays), "jeden Montag")

    def test_weekly_months(self):
        mondays = [d for d in summary.days_between(date(2027, 3, 1), date(2027, 11, 30)) if d.weekday() == 0]
        self.assertEqual(self.describe(mondays), "jeden Montag von März bis November")

    def test_weekly_dates(self):
        self.assertEqual(self.describe(weekly(date(2027, 3, 16), 1, 10)), "jeden Dienstag vom 16. März bis 18. Mai")

    def test_every_second_week_names_the_week(self):
        fridays = weekly(date(2027, 1, 8), 2, 26, step=14)
        self.assertEqual(self.describe(fridays), "jeden zweiten Freitag (ab 8. Januar)")

    def test_monthly(self):
        first_saturdays = [d for d in summary.days_between(*self.period) if d.weekday() == 5 and d.day <= 7]
        self.assertEqual(self.describe(first_saturdays), "am ersten Samstag im Monat")

    def test_monthly_in_months(self):
        # not every second week: 22 March to 12 April are three weeks
        mondays = [d for d in summary.days_between(date(2027, 1, 1), date(2027, 4, 30))
                   if d.weekday() == 0 and summary.nth_of_month(d) in (2, 4)]
        self.assertEqual(self.describe(mondays), "am zweiten und vierten Montag im Monat, von Januar bis April")

    def test_no_pattern(self):
        self.assertIsNone(self.describe([date(2027, 1, 4), date(2027, 2, 9), date(2027, 3, 1), date(2027, 5, 3)]))
        # too few dates for a pattern
        self.assertIsNone(self.describe(weekly(date(2027, 1, 4), 1, 3)))

    def test_segments(self):
        # every 3 weeks in winter (no pattern), every week in summer without Pfingstmontag, moved to Wednesday
        winter = [date(2027, 1, 11), date(2027, 2, 1), date(2027, 2, 22)]
        summer = [d for d in weekly(date(2027, 4, 12), 1, 30) if d != date(2027, 5, 17)]
        parts, single = summary.segments(winter + summer + [date(2027, 5, 19)])
        self.assertEqual(parts, [(summer, [date(2027, 5, 17)])])
        self.assertEqual(single, winter + [date(2027, 5, 19)])


CONFIG = textwrap.dedent("""\
    region: testregion
    name: Testregion
    canton: ZH
    bfs: 9999
    start_date: 2027-01-01
    end_date: 2027-12-31
    collections:
      waste:
        - area: a
          schedule:
            - weekly every Friday
          holiday_replacement: previous day
        - area: b
          schedule:
            - weekly every Thursday
          holiday_replacement: next day
      paper:
        - area: a
          schedule:
            - every first Saturday of the month
        - area: b
          schedule:
            - every first Saturday of the month
      organic:
        - schedule:
            - weekly every Monday
      bulky_goods:
        - area: a
          schedule:
            - every first Saturday of the month
        - area: b
          schedule:
            - every first Saturday of the month
      chipping_service:
        - schedule:
            - 2027-03-12
            - 2027-03-13
            - 2027-10-29
          station: Werkhof
    exclude:
      - holidays
      - 2027-10-01
    """)


class SummarizeTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".yml")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(CONFIG)

    def tearDown(self):
        os.remove(self.path)

    def types(self, today=date(2027, 1, 1)):
        return {t["type"]: t for t in summary.summarize(self.path, today=today)["types"]}

    def test_areas_and_holidays(self):
        types = self.types()
        waste = types["waste"]["groups"]
        self.assertEqual([(g["areas"], g["items"]) for g in waste],
                         [(["Gebiet A"], ["jeden Freitag"]), (["Gebiet B"], ["jeden Donnerstag"])])
        self.assertEqual(waste[0]["holiday_rule"], "findet sie am Werktag davor statt")
        self.assertIn("Karfreitag (26. März) → Donnerstag, 25. März", waste[0]["holidays"])
        self.assertIn("Auffahrt (6. Mai) → Freitag, 7. Mai", waste[1]["holidays"])
        self.assertEqual(waste[0]["excluded"], ["Keine Abfuhr am 1. Oktober"])

    def test_same_rule_for_all_areas(self):
        paper = self.types()["paper"]
        self.assertEqual([(g["areas"], g["items"]) for g in paper["groups"]], [([], ["am ersten Samstag im Monat"])])

    def test_same_rules_share_one_entry(self):
        types = self.types()
        self.assertNotIn("bulky_goods", types)
        self.assertEqual(types["paper"]["types"], ["paper", "bulky_goods"])
        self.assertEqual(types["paper"]["name"], "Altpapier und Sperrgut")

    def test_holidays_without_replacement(self):
        organic = self.types()["organic"]["groups"][0]
        self.assertEqual(organic["holidays"], [])
        self.assertEqual(organic["excluded"], ["Keine Abfuhr an Ostermontag (29. März) und Pfingstmontag (17. Mai)"])

    def test_single_dates(self):
        chipping = self.types()["chipping_service"]["groups"][0]
        self.assertEqual(chipping["items"], ["am 12.–13. März und 29. Oktober"])
        self.assertEqual(chipping["station"], "Werkhof")

    def test_past_is_left_out(self):
        chipping = self.types(today=date(2027, 6, 1))["chipping_service"]["groups"][0]
        self.assertEqual(chipping["items"], ["am 29. Oktober"])
        holidays = self.types(today=date(2027, 6, 1))["waste"]["groups"][0]["holidays"]
        self.assertFalse(any("Karfreitag" in h for h in holidays))


class AllConfigsTest(unittest.TestCase):
    def test_all_rule_configs(self):
        """Every config with rules can be summarized, every collection with dates has a text."""
        regions = os.path.join(os.path.dirname(__file__), "..", "..", "config", "regions")
        for path in sorted(glob.glob(os.path.join(regions, "*.yml"))):
            with open(path, encoding="utf-8") as f:
                config = yaml.safe_load(f)
            with self.subTest(region=config["region"]):
                result = summary.summarize(path, today=date.fromisoformat(str(config["start_date"])))
                for t in result["types"]:
                    for g in t["groups"]:
                        self.assertTrue(g["items"] or g["holidays"] or g["excluded"], (t["type"], g))
                        self.assertTrue(all(item and "None" not in item for item in g["items"]), (t["type"], g))


if __name__ == "__main__":
    unittest.main()
