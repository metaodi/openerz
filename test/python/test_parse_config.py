import os
import tempfile
import textwrap
import unittest

from openerzpy.parse.parse_config import generate_events


CONFIG = textwrap.dedent("""\
    region: testregion
    zip: 8000
    start_date: 2026-01-01
    end_date: 2026-01-31
    collections:
      organic:
        - schedule:
            - every Wednesday
          exclude:
            - 2026-01-14
      paper:
        - schedule:
            - every Wednesday
    exclude:
      - 2026-01-07
    """)


class GenerateEventsExcludeTest(unittest.TestCase):
    def setUp(self):
        fd, self.config_path = tempfile.mkstemp(suffix=".yml")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(CONFIG)

    def tearDown(self):
        os.remove(self.config_path)

    def dates(self, waste_type):
        return [
            e['col_date']
            for e in generate_events(self.config_path)
            if e['waste_type'] == waste_type
        ]

    def test_collection_exclude_applies_only_to_its_collection(self):
        # top-level exclude (01-07) and the organic exclude (01-14) apply
        self.assertEqual(self.dates('organic'), ['2026-01-21', '2026-01-28'])
        # only the top-level exclude applies, not the organic exclude
        self.assertEqual(self.dates('paper'), ['2026-01-14', '2026-01-21', '2026-01-28'])


if __name__ == '__main__':
    unittest.main()


HOLIDAY_CONFIG = textwrap.dedent("""\
    region: testregion
    canton: {canton}
    {holidays}
    start_date: 2027-01-01
    end_date: 2027-12-31
    collections:
      waste:
        - schedule:
            - every Monday
            - every Thursday
          exclude: {collection_exclude}
    exclude: {exclude}
    """)


class HolidaysKeywordTest(unittest.TestCase):
    def dates(self, canton="ZH", holidays="", exclude="[holidays]", collection_exclude="~"):
        fd, path = tempfile.mkstemp(suffix=".yml")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(HOLIDAY_CONFIG.format(canton=canton, holidays=holidays, exclude=exclude,
                                          collection_exclude=collection_exclude))
        try:
            return {e['col_date'] for e in generate_events(path)}
        finally:
            os.remove(path)

    def test_holidays_of_the_canton_are_excluded(self):
        dates = self.dates()
        self.assertNotIn('2027-03-29', dates)  # Ostermontag
        self.assertNotIn('2027-05-06', dates)  # Auffahrt (Thursday)
        self.assertIn('2027-05-27', dates)  # Fronleichnam is no holiday in ZH
        self.assertIn('2027-03-25', dates)

    def test_canton_specific_holidays(self):
        self.assertNotIn('2027-05-27', self.dates(canton="LU"))  # Fronleichnam
        self.assertNotIn('2027-11-01', self.dates(canton="LU"))  # Allerheiligen

    def test_holidays_of_the_region_replace_the_canton(self):
        dates = self.dates(canton="LU", holidays="holidays: [Neujahr, Ostermontag]")
        self.assertNotIn('2027-03-29', dates)
        self.assertIn('2027-05-27', dates)
        self.assertIn('2027-05-06', dates)

    def test_keyword_with_further_dates(self):
        dates = self.dates(exclude="[holidays, 2027-03-25]")
        self.assertNotIn('2027-03-25', dates)
        self.assertNotIn('2027-03-29', dates)

    def test_keyword_per_collection(self):
        dates = self.dates(exclude="~", collection_exclude="[holidays]")
        self.assertNotIn('2027-03-29', dates)
        self.assertIn('2027-03-25', dates)

    def test_without_keyword_nothing_is_excluded(self):
        self.assertIn('2027-03-29', self.dates(exclude="~"))
