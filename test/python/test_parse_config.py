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
