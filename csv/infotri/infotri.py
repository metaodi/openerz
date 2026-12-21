#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import time
import logging
from datetime import date, timedelta
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config


__location__ = os.path.realpath(
    os.path.join(
        os.getcwd(),
        os.path.dirname(__file__)
    )
)

# Logging
log = logging.getLogger(__name__)
log.setLevel(logging.DEBUG)

logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.captureWarnings(True)

# info-tri.ch ist die Abfall-Plattform (Guide des déchets) von Gemeinden der Waadtländer Riviera.
# Pro Gemeinde gibt es eine Seite /<gemeinde>/calendrier.php?[secteur=<Sektor>&]month=<M>&year=<J> mit allen Terminen
# des Monats als serverseitiges HTML: <h3 class="date-agenda"> (Datum) gefolgt von <h5 class="titre-agenda">
# (Abfallart) je Abfuhr. Feiertagsverschiebungen sind schon eingerechnet.
# Das angezeigte Jahr im Datum ist nicht verlässlich (Montreux/Vevey: «samedi 2 janvier 2026» im Januar 2027),
# deshalb kommt das Datum aus den Parametern month/year und dem Tag der Überschrift (Wochentag wird geprüft).
# Um eine weitere info-tri-Gemeinde aufzunehmen, genügt ein Eintrag hier plus die Config der Region.
BASE_URL = 'https://info-tri.ch'
CALENDAR_URL = BASE_URL + '/{slug}/calendrier.php?{secteur}month={month}&year={year}'

# Pause zwischen zwei Anfragen
PAUSE = 0.5

MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
          'novembre', 'décembre']
WEEKDAYS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']

# Abfallart der Seite -> waste_type(s). Papier und Karton werden gemeinsam gesammelt (dieselben Daten für beide).
WASTE_TYPES = {
    'Déchets incinérables ménagers': ('waste',),
    'Déchets compostables': ('organic',),
    'Végétaux de jardin': ('organic',),
    'Papier et carton': ('paper', 'cardboard'),
}

# region: Gemeinde. `slug`: Pfad auf info-tri.ch, `zip`: PLZ, `sectors`: {Gebiet: Parameter secteur}
# (ohne `sectors`: eine Zone, kein Gebiet)
municipalities = {
    'montreux': {
        'slug': 'montreux',
        'zip': '1820',
        'sectors': {'Est': 'Est', 'Ouest': 'Ouest'},
    },
    'vevey': {
        'slug': 'vevey',
        'zip': '1800',
    },
    'la-tour-de-peilz': {
        'slug': 'la-tour-de-peilz',
        'zip': '1814',
    },
}


def parse_month(html, month, year):
    """Return a list of (date, title) of an info-tri calendar page."""
    events = []
    current = None
    pattern = r'<h3 class="date-agenda">(.*?)</h3>|<h5 class="titre-agenda">(.*?)</h5>'
    for m in re.finditer(pattern, html, flags=re.S):
        if m.group(1) is not None:
            head = re.match(r'\s*(\w+)\s+(\d+)\s+(\S+)', m.group(1))
            if not head:
                raise ValueError(f"Unexpected date heading: {m.group(1)!r}")
            weekday, day, month_name = head.group(1).lower(), int(head.group(2)), head.group(3).lower()
            if MONTHS.index(month_name) + 1 != month:
                raise ValueError(f"Heading {m.group(1)!r} not in month {month}")
            current = date(year, month, day)
            if WEEKDAYS[current.weekday()] != weekday:
                raise ValueError(f"Weekday of {m.group(1)!r} does not match {current}")
        else:
            if current is None:
                raise ValueError("Collection before the first date heading")
            events.append((current, re.sub(r'\s+', ' ', m.group(2)).strip()))
    return events


def rows_for_page(region, muni, area, secteur, month, year):
    secteur_param = f'secteur={secteur}&' if secteur else ''
    url = CALENDAR_URL.format(slug=muni['slug'], secteur=secteur_param, month=month, year=year)
    log.info(f"Download {url}")
    html = dl.download(url)
    rows = []
    unknown = set()
    for col_date, title in parse_month(html, month, year):
        if title not in WASTE_TYPES:
            unknown.add(title)
            continue
        for waste_type in WASTE_TYPES[title]:
            rows.append({
                'region': region,
                'area': area,
                'zip': muni['zip'],
                'col_date': col_date.isoformat(),
                'waste_type': waste_type,
                'description': '',
            })
    for title in sorted(unknown):
        log.warning(f"{region}: unknown waste type {title!r} ignored")
    return rows


def generate_muni_csv(region, muni):
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{region}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, '..', region, f'{region}.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV {region}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        return

    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date(), end_date.date()  # end is exclusive
    sectors = muni.get('sectors') or {'': ''}
    rows = []
    year, month = start.year, start.month
    while (year, month) <= ((end - timedelta(days=1)).year, (end - timedelta(days=1)).month):
        for area, secteur in sectors.items():
            rows.extend(rows_for_page(region, muni, area, secteur, month, year))
            time.sleep(PAUSE)
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    rows = [r for r in rows if start.isoformat() <= r['col_date'] < end.isoformat()]
    rows = list({(r['area'], r['col_date'], r['waste_type']): r for r in rows}.values())
    if not rows:
        raise ValueError(f"No events found for {region}")

    log.info(f"Start writing {region}.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)


# a failing region does not stop the others
failed = []
for region, muni in municipalities.items():
    try:
        generate_muni_csv(region, muni)
    except Exception:
        log.exception(f"Error in infotri.py for {region}")
        failed.append(region)

if failed:
    log.error(f"Failed regions: {', '.join(failed)}")
    sys.exit(1)
