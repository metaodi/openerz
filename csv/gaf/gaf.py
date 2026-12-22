#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the municipalities of the GAF (Gemeindeverband Abfallbewirtschaftung unteres Fricktal,
https://www.abfall-gaf.ch) from the Abfallkalender of the anthrazit app (https://m.abfall-gaf.ch).

Every municipality has its own app page (apid below) with one tour per waste type (and area), each with an
iCalendar under /appl/ical.php?apid=<id>. The feeds only contain dates from today on, older dates are kept from the
cache (cache: calendar). The server limits the requests (429): pause between the downloads.
The text PDFs of the app (Moehlin_Kalender_<year>.pdf, Rheinfelden_Kalender_<year>.pdf) are the control.

Regions (`area`):
  - moehlin:     Süd (south of the railway, Kehricht on Tuesday), Nord (north of the railway, on Thursday)
  - rheinfelden: Sektor A and Sektor C (Kehricht on Wednesday), Sektor B und Augarten (on Thursday)
    The app assigns the streets to the sectors (Strassenwähler, a JavaScript form), they are not mapped here.

The feeds "Sperrgut" are empty: Sperrgut is collected together with the Kehricht (PDF), so the Kehricht dates are
also entered as bulky_goods. Weihnachtsbäume in Möhlin and Rheinfelden (Tuesday/Thursday in January) are collected
with the Grüngut, these dates are already in the Grüngut feeds. Only the Häckseldienst for Christmas trees at the
Sammelorte of Rheinfelden (two Mondays in January) has its own dates.

The feeds also contain the dates that are cancelled on a holiday (Auffahrt, Thursday 6.5.2027, next to the
replacement dates Fr 7.5. / Sa 8.5.). They are listed in `cancelled` and dropped (control: PDF).

A new GAF municipality (Zeiningen, Zuzgen, Wallbach, ...) only needs an entry in `municipalities`.
"""
import sys
import os
import time
import logging
import requests
from datetime import date
from icalendar import Calendar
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

ICS_URL = 'https://m.abfall-gaf.ch/appl/ical.php?apid={apid}'
# the server limits the requests: pause between the downloads
DELAY = 2

PLACING = 'Bereitstellung frühestens am Vorabend ab 19.00 Uhr, spätestens bis 07.00 Uhr des Abfuhrtages'
WASTE_DESCRIPTION = {
    'waste': f'Hauskehricht und Container, {PLACING}. An Feiertagen findet keine Tour statt',
    'bulky_goods': f'Sperrgut brennbar, gebührenpflichtig mit GAF-Vignetten, Abfuhr mit dem Hauskehricht. {PLACING}',
}
ORGANIC_DESCRIPTION = 'Grüngutcontainer mit Datenträger, gebührenpflichtig, nur herausstellen, wenn sich die Leerung lohnt'
PAPER_DESCRIPTION = 'Papier gebündelt (kein Karton, nicht in Papiertaschen), bis 07.00 Uhr gut sichtbar bereitstellen'
CARDBOARD_DESCRIPTION = 'Karton gebündelt (kein Papier), bis 07.00 Uhr gut sichtbar bereitstellen'
PLASTIC_DESCRIPTION = 'Kunststoff in gelben GAF-Gebührensäcken, alle 14 Tage, frühestens am Vorabend, spätestens bis 07.00 Uhr'
CHIPPING_DESCRIPTION = ('Häckseldienst, gebührenpflichtig (GAF-Vignetten), Anmeldung bis 3 Arbeitstage vorher bei '
                        'Kämpfer Forst GmbH (www.kaempferforst.ch, 078 224 49 51), Bereitstellung bis 07.00 Uhr')
XMAS_DESCRIPTION = ('Weihnachtsbäume: kostenloser Häckseldienst an den Sammelorten (Standorte siehe Abfallkalender), '
                    'Bäume bis 09.00 Uhr deponieren')

AUFFAHRT = date(2027, 5, 6)

# feed: (apid, expected title of the events, waste types, description)
# region: zip, feeds, areas (area -> feed names)
municipalities = {
    'moehlin': {
        'zip': '4313',
        'feeds': {
            'waste_sued': (280182987, 'Kehrichtsammlung Süd', ['waste', 'bulky_goods'], WASTE_DESCRIPTION),
            'waste_nord': (376681184, 'Kehrichtsammlung Nord', ['waste', 'bulky_goods'], WASTE_DESCRIPTION),
            'organic': (206170546, 'Grüntour Süd & Nord', ['organic'], ORGANIC_DESCRIPTION),
            'paper': (670163980, 'Papiersammlung Süd & Nord', ['paper'], PAPER_DESCRIPTION),
            'cardboard': (1807093942, 'Kartonsammlung', ['cardboard'], CARDBOARD_DESCRIPTION),
            'plastic': (339897188, 'Kunststoffsammlung', ['plastic'], PLASTIC_DESCRIPTION),
            'chipping': (1656802711, 'Abholung Häckselmaterial', ['chipping_service'], CHIPPING_DESCRIPTION),
        },
        # dates in the feeds that do not take place (Auffahrt, replacement dates are in the feeds)
        'cancelled': {'waste_nord': [AUFFAHRT], 'organic': [AUFFAHRT]},
        'areas': {
            'Süd': ['waste_sued', 'organic', 'paper', 'cardboard', 'plastic', 'chipping'],
            'Nord': ['waste_nord', 'organic', 'paper', 'cardboard', 'plastic', 'chipping'],
        },
    },
    'rheinfelden': {
        'zip': '4310',
        'feeds': {
            'waste_a': (976074179, 'Kehrichtsammlung Sektor A', ['waste', 'bulky_goods'], WASTE_DESCRIPTION),
            'waste_b': (1157728763, 'Kehrichtsammlung Sektor B & Augarten', ['waste', 'bulky_goods'], WASTE_DESCRIPTION),
            'waste_c': (321652731, 'Kehrichtsammlung Sektor C', ['waste', 'bulky_goods'], WASTE_DESCRIPTION),
            'organic': (11610217, 'Grünguttour Alle Sektoren', ['organic'], ORGANIC_DESCRIPTION),
            'paper': (1054649224, 'Papiersammlung', ['paper'], PAPER_DESCRIPTION),
            'cardboard': (1143446488, 'Kartonsammlung', ['cardboard'], CARDBOARD_DESCRIPTION),
            'plastic': (1629072199, 'Kunststoffsammlung: Alle Sektoren', ['plastic'], PLASTIC_DESCRIPTION),
            'chipping': (1895330798, 'Abholung Häckselmaterial', ['chipping_service'], CHIPPING_DESCRIPTION),
            'xmas_chipping': (1514299283, 'Weihnachtsbäume Häckseldienst', ['chipping_service'], XMAS_DESCRIPTION),
        },
        'cancelled': {'waste_b': [AUFFAHRT]},
        'areas': {
            'Sektor A': ['waste_a', 'organic', 'paper', 'cardboard', 'plastic', 'chipping', 'xmas_chipping'],
            'Sektor B und Augarten': ['waste_b', 'organic', 'paper', 'cardboard', 'plastic', 'chipping', 'xmas_chipping'],
            'Sektor C': ['waste_c', 'organic', 'paper', 'cardboard', 'plastic', 'chipping', 'xmas_chipping'],
        },
    },
}


def download_dates(apid, title):
    """Return the dates of an iCalendar of the app."""
    url = ICS_URL.format(apid=apid)
    log.info(f"Download URL: {url}")
    content = None
    for attempt in range(1, 6):
        try:
            content = dl.download_content(url)
            break
        except requests.exceptions.RequestException as e:
            if attempt == 5:
                raise
            # the server blocks for a while after too many requests (429)
            log.warning(f"Download of {url} failed ({e}), retry in {30 * attempt}s")
            time.sleep(30 * attempt)
    time.sleep(DELAY)
    # only VEVENTs are used, the VTIMEZONE contains DTSTARTs as well
    cal = Calendar.from_ical(content)
    dates = []
    for event in cal.walk('VEVENT'):
        if title not in str(event.get('SUMMARY')):
            raise ValueError(f"Unexpected event {event.get('SUMMARY')} in {url}, expected {title}")
        col_date = event['DTSTART'].dt
        dates.append(col_date.date() if hasattr(col_date, 'date') else col_date)
    if not dates:
        raise ValueError(f"No events found in {url}")
    return sorted(set(dates))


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

    feed_dates = {}
    for name, (apid, title, _, _) in muni['feeds'].items():
        dates = download_dates(apid, title)
        cancelled = muni.get('cancelled', {}).get(name, [])
        for col_date in cancelled:
            if col_date not in dates:
                raise ValueError(f"Cancelled date {col_date} not in feed {name}, check the exceptions of the app")
        feed_dates[name] = [d for d in dates if d not in cancelled]

    new_rows = []
    for area, names in muni['areas'].items():
        for name in names:
            _, _, waste_types, description = muni['feeds'][name]
            for col_date in feed_dates[name]:
                for waste_type in waste_types:
                    new_rows.append({
                        'region': region,
                        'area': area,
                        'zip': muni['zip'],
                        'col_date': col_date.isoformat(),
                        'waste_type': waste_type,
                        'description': description[waste_type] if isinstance(description, dict) else description,
                    })

    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing {region}.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)


# a failing region does not stop the others
failed = []
for region, muni in municipalities.items():
    try:
        generate_muni_csv(region, muni)
    except Exception:
        log.exception(f"Error in gaf.py for {region}")
        failed.append(region)

if failed:
    log.error(f"Failed regions: {', '.join(failed)}")
    sys.exit(1)
