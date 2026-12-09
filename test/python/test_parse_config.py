import os
import tempfile
import textwrap
import unittest

from openerzpy.parse.parse_config import check_holiday_replacements, generate_events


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


REPLACEMENT_CONFIG = textwrap.dedent("""\
    region: testregion
    canton: ZH
    start_date: 2027-01-01
    end_date: 2027-12-31
    collections:
      waste:
        - schedule:
            - every {weekday}
          holiday_replacement: {replacement}
    exclude: [holidays{extra}]
    """)


class HolidayReplacementTest(unittest.TestCase):
    def dates(self, weekday="Monday", replacement="next day", extra=""):
        fd, path = tempfile.mkstemp(suffix=".yml")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(REPLACEMENT_CONFIG.format(weekday=weekday, replacement=replacement, extra=extra))
        try:
            return {e['col_date'] for e in generate_events(path)}
        finally:
            os.remove(path)

    def test_next_day(self):
        dates = self.dates()
        self.assertNotIn('2027-03-29', dates)  # Ostermontag
        self.assertIn('2027-03-30', dates)
        self.assertIn('2027-05-18', dates)  # Pfingstmontag -> Tuesday

    def test_next_day_skips_sundays_and_holidays(self):
        # Weihnachten (Saturday) -> Stephanstag (Sunday) is skipped -> Monday 27.12.
        dates = self.dates(weekday="Saturday")
        self.assertNotIn('2027-12-25', dates)
        self.assertIn('2027-12-27', dates)

    def test_previous_weekday(self):
        dates = self.dates(weekday="Friday", replacement="previous wednesday")
        self.assertNotIn('2027-03-26', dates)  # Karfreitag
        self.assertIn('2027-03-24', dates)

    def test_mapping_with_default_name_and_date(self):
        dates = self.dates(weekday="Monday", replacement=(
            "{default: next day, Pfingstmontag: next thursday, 2027-03-29: 2027-04-01}"))
        self.assertIn('2027-04-01', dates)  # date of the holiday as key, fixed date
        self.assertNotIn('2027-03-30', dates)
        self.assertIn('2027-05-20', dates)  # Pfingstmontag -> Thursday
        self.assertNotIn('2027-05-18', dates)

    def test_none_and_missing_default(self):
        self.assertNotIn('2027-03-30', self.dates(replacement="none"))
        dates = self.dates(replacement="{Pfingstmontag: next day}")
        self.assertIn('2027-05-18', dates)
        self.assertNotIn('2027-03-30', dates)  # Ostermontag without replacement

    def test_fixed_date_applies_even_if_excluded(self):
        # Neujahr (Friday) -> Saturday 2.1., although Berchtoldstag is excluded as holiday
        dates = self.dates(weekday="Friday", replacement="{default: next day, Neujahr: 2027-01-02}")
        self.assertNotIn('2027-01-01', dates)
        self.assertIn('2027-01-02', dates)
        self.assertIn('2027-03-27', dates)  # Karfreitag -> next day (rule)

    def test_rule_skips_excluded_holidays(self):
        # with a rule, the replacement for Neujahr skips Berchtoldstag and Sunday
        dates = self.dates(weekday="Friday", replacement="next day")
        self.assertNotIn('2027-01-02', dates)
        self.assertIn('2027-01-04', dates)

    def test_only_holidays_get_a_replacement(self):
        # 2027-03-22 is excluded, but no holiday: no replacement on 2027-03-23
        dates = self.dates(extra=", 2027-03-22")
        self.assertNotIn('2027-03-22', dates)
        self.assertNotIn('2027-03-23', dates)

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            self.dates(replacement="day after")


class CheckHolidayReplacementsTest(unittest.TestCase):
    def errors(self, spec, start="2027-01-01"):
        config = {
            'region': 'test', 'canton': 'ZH', 'start_date': start, 'end_date': '2027-12-31',
            'collections': {'waste': [{'schedule': ['every Monday'], 'holiday_replacement': spec}]},
        }
        return check_holiday_replacements(config)

    def test_valid(self):
        self.assertEqual(self.errors({'default': 'next day', 'Karfreitag': 'previous day',
                                      'Ostermontag': '2027-03-31', '2027-05-17': '2027-05-19'}), [])
        self.assertEqual(self.errors('next day'), [])

    def test_unknown_name_and_date(self):
        self.assertEqual(len(self.errors({'Ostermontg': 'next day', '2027-05-18': '2027-05-19'})), 2)

    def test_fixed_date_under_a_name_needs_one_occurrence(self):
        errors = self.errors({'Ostermontag': '2027-03-31'}, start="2026-01-01")
        self.assertEqual(len(errors), 1)
        self.assertIn('2 times', errors[0])
