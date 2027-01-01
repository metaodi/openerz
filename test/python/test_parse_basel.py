import unittest

from openerzpy import parse_basel

HEADER = "  Hauskehricht   Kleinsperrgut   Papier   Karton   Metall   Grobsperrgut   Unbrennbares   Grüngut   Häckseldienst"
WEEKDAYS = "  Dienstag & Freitag  Dienstag & Freitag   Mittwoch   Mittwoch   Mittwoch   Mittwoch   Mittwoch   Donnerstag   Dienstag"

HEADER_GUF = "  Hauskehricht   Kleinsperrgut   Grobsperrgut   Papier   Karton   Metall   Unbrennbares   Grüngut   Häckseldienst"
WEEKDAYS_GUF = "  *Täglich zugänglich   Mittwoch   Mittwoch   Mittwoch   Mittwoch   Donnerstag   Dienstag"


def table(rows, header=HEADER, weekdays=WEEKDAYS):
    """Layout text of a calendar, months that are not in rows have no dates."""
    lines = [header, "  Gratis, separat gebündelt", weekdays]
    for month in parse_basel.MONTHS:
        cells = rows.get(month, ['–'] * 7)
        name = month if month in ('März', 'April', 'Mai', 'Juni', 'Juli') else f'{month}.'
        lines.append('   '.join(['', name, *cells, name]))
    return '\n'.join(lines)


def dates(collections, waste_type, month):
    return [d.day for d, t in collections if t == waste_type and d.month == month]


class ParseTableTest(unittest.TestCase):
    def test_dates(self):
        result = parse_basel.parse_table(table({
            'Jan': ['01. Neujahrestag', '13. / 27.', '13. / 27.', '–', '06.', '27.', 'jeden Donnerstag', '–'],
            'Febr': ['10. / 24.', '10. / 24.', 'Mo. 08.', '03.', '24.', 'jeden Donnerstag', '23.'],
            'Mai': ['05. /19.', '05. /19.', '–', '26.', '19.', '13. / 20. / 27.', '–'],
        }), 2027)
        self.assertEqual(dates(result, 'paper', 1), [13, 27])
        self.assertEqual(dates(result, 'bulky_goods', 1), [6])
        self.assertEqual(dates(result, 'incombustibles', 1), [27])
        self.assertEqual(dates(result, 'organic', 1), [7, 14, 21, 28])
        self.assertEqual(dates(result, 'metal', 2), [8])
        self.assertEqual(dates(result, 'chipping_service', 2), [23])
        self.assertEqual(dates(result, 'paper', 5), [5, 19])
        self.assertEqual(dates(result, 'organic', 5), [13, 20, 27])

    def test_household_waste_without_holidays(self):
        result = parse_basel.parse_table(table({'Jan': ['01. Neujahrestag'] + ['–'] * 7}), 2027)
        self.assertEqual(dates(result, 'waste', 1), [5, 8, 12, 15, 19, 22, 26, 29])
        self.assertEqual(dates(result, 'waste', 2), [2, 5, 9, 12, 16, 19, 23, 26])

    def test_several_holidays(self):
        weekdays = WEEKDAYS.replace('Dienstag & Freitag', 'Montag & Donnerstag')
        result = parse_basel.parse_table(
            table({'Mai': ['06. Auffahrt, 17. Pfingstmontag'] + ['–'] * 7}, weekdays=weekdays), 2027)
        self.assertEqual(dates(result, 'waste', 5), [3, 10, 13, 20, 24, 27, 31])

    def test_underground_containers_have_no_household_waste(self):
        result = parse_basel.parse_table(
            table({'Jan': ['13.', '06. / 20.', '06. / 20.', '–', '06.', '–', '–']}, HEADER_GUF, WEEKDAYS_GUF), 2027)
        self.assertEqual(dates(result, 'bulky_goods', 1), [13])
        self.assertEqual(dates(result, 'paper', 1), [6, 20])
        self.assertNotIn('waste', {t for _, t in result})

    def test_calendar_of_another_year(self):
        with self.assertRaisesRegex(ValueError, 'is not a Mittwoch'):
            parse_basel.parse_table(table({'Jan': ['13.', '13.', '–', '–', '–', '–', '–']}), 2026)

    def test_unexpected_cells(self):
        for cells in (['–'] * 6, ['–'] * 8, ['siehe App'] + ['–'] * 6):
            with self.subTest(cells=cells), self.assertRaises(ValueError):
                parse_basel.parse_table(table({'Jan': cells}), 2027)


class FindCalendarLinksTest(unittest.TestCase):
    page = ''.join(
        f'<h3 class="h4">Basler Abfuhrpläne {year} als PDF-Datei</h3></div><p>…</p><ul>'
        f'<li><a class="link" href="/media/{year}a"><span>Zone A <!----></span></a></li>'
        f'<li><a class="link" href="https://media.bs.ch/{year}/zone-g-uf.pdf"><span>Zone G-UF'
        f'<span> (Startet einen Download) </span></span></a></li></ul>'
        for year in (2026, 2027)
    )

    def test_links_of_the_year(self):
        self.assertEqual(
            parse_basel.find_calendar_links(self.page, 2027),
            {'A': '/media/2027a', 'GUF': 'https://media.bs.ch/2027/zone-g-uf.pdf'},
        )

    def test_year_not_published(self):
        self.assertEqual(parse_basel.find_calendar_links(self.page, 2028), {})


if __name__ == '__main__':
    unittest.main()
