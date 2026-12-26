import csv
import glob
import os
import tempfile
import unittest

from openerzpy import csv_file
from openerzpy.stations import RECYCLING_MAP_MATERIALS, STATION_TYPES

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')


class TestStations(unittest.TestCase):
    def test_mapping_has_all_types(self):
        self.assertEqual(set(RECYCLING_MAP_MATERIALS), set(STATION_TYPES))
        self.assertEqual(
            RECYCLING_MAP_MATERIALS['metal'],
            RECYCLING_MAP_MATERIALS['cans'] | RECYCLING_MAP_MATERIALS['scrap_metal'],
        )

    def test_missing_types_are_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'x_stationen.csv')
            csv_file.write_station_to_csv(path, [
                {'region': 'x', 'zip': 8000, 'name': 'A', 'oil': False, 'glass': True, 'metal': True,
                 'textile': False, 'cans': True, 'description': ''},
            ])
            with open(path, encoding='utf-8') as f:
                row = next(csv.DictReader(f))
        self.assertEqual(row['cans'], 'True')
        self.assertEqual(row['oil'], 'False')
        self.assertEqual(row['pet'], '')

    def test_metal_is_umbrella_term(self):
        """`cans` or `scrap_metal` without `metal` would hide the station in the filter `metal=true`."""
        for path in sorted(glob.glob(os.path.join(ROOT, 'csv', '*', '*_stationen.csv'))):
            with open(path, encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    if not row.get('region'):
                        continue
                    with self.subTest(file=os.path.basename(path), name=row['name']):
                        for t in STATION_TYPES[4:]:
                            self.assertIn(row.get(t) or '', ('', 'True', 'False'))
                        if 'True' in (row.get('cans'), row.get('scrap_metal')):
                            self.assertEqual(row['metal'], 'True')
                        if row.get('cans') == row.get('scrap_metal') == 'False':
                            self.assertEqual(row['metal'], 'False')


if __name__ == '__main__':
    unittest.main()
