#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the municipalities of the Zweckverband Abfallverwertung Bazenheid (ZAB)
from the ZAB app (anthrazit app https://zab.citymobile.ch). One script for several regions.

The app has an iCalendar per category and area (/appl/ical.php?apid=<id>). The feeds only contain
dates from today on, older dates are kept from the cache (cache: calendar).

Regions:
  - flawil: areas Flawil (Wednesday, "Dorf" = Kreis 1+2+Burgau) and Obere Gegend (Tuesday)
  - uzwil:  the whole municipality (Wednesday)

Households put their bags into the Unterflurbehälter (UFB), the Kehricht collection only serves
the Gewerbecontainer and bulky waste (Sperrgut). Same approach as csv/gossau-sg/gossau-sg.py
(Gossau is not part of this script).
"""
import sys
import os
import time
import logging
import requests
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

ICS_URL = 'https://zab.citymobile.ch/appl/ical.php?apid={apid}'
# the server limits the requests: pause between the downloads
DELAY = 2

UFB_NOTE = 'Haushalte entsorgen Säcke täglich im Kehricht-Unterflurbehälter (UFB). Bereitstellung bis 7.00 Uhr'
PAPER_DESCRIPTION = 'Papier und Karton getrennt bündeln, Bereitstellung vor 7.00 Uhr'


def waste_description(label):
    # the Kehricht collection only serves business containers and bulky goods: one description per waste type
    return {
        'waste': f'{label}. {UFB_NOTE}',
        'bulky_goods': 'Sperrgut am Abfuhrtag zum Kehricht-UFB stellen oder im easydrive entsorgen, '
                       'Bereitstellung bis 7.00 Uhr',
    }


# region: feeds {name: (apid, expected title of the events, waste types, description: text or dict per waste type)}
# and areas {area: (zip, feeds)}
REGIONS = {
    'flawil': {
        'feeds': {
            'waste_dorf': (1691612155, 'Kehrichtsammlung Flawil', ['waste', 'bulky_goods'],
                           waste_description('Nur Gewerbecontainer')),
            'waste_obere_gegend': (547830032, 'Kehrichtsammlung Flawil Obere Gegend', ['waste', 'bulky_goods'],
                                   waste_description('Nur Gewerbecontainer (Ebni, Sägen, Egg, Tal, Hinterschwil, '
                                                     'Grobenentschwil, Alterschwil, Raaschberg)')),
            'paper_dorf': (6603316, 'Papier und Karton Flawil Dorf', ['paper', 'cardboard'], PAPER_DESCRIPTION),
            'paper_obere_gegend': (4735862, 'Papier und Karton Flawil Obere Gegend', ['paper', 'cardboard'],
                                   PAPER_DESCRIPTION),
            'metal': (12660346, 'Metall', ['metal'],
                      'Keine Strassensammlung, Sammelplätze Werkhof, Bahnhof, Schulhaus Egg, Sammelstelle '
                      'Unterstrasse, Reithalle beim Fussballplatz. Keine Elektro- und Elektronikgeräte'),
            'organic': (5147309, 'Bioabfuhr Flawil', ['organic'],
                        'Gebührenpflichtig (Gebührenmarken), Bereitstellung bis 7.00 Uhr'),
        },
        'areas': {
            'Flawil': ('9230', ['waste_dorf', 'paper_dorf', 'metal', 'organic']),
            'Obere Gegend': ('9230', ['waste_obere_gegend', 'paper_obere_gegend', 'metal', 'organic']),
        },
    },
    'uzwil': {
        'feeds': {
            'waste': (391059, 'Kehrichtsammlung Uzwil ganzes Gemeindegebiet', ['waste', 'bulky_goods'],
                      waste_description('Nur Gewerbecontainer')),
            'paper': (9839454, 'Papier und Karton', ['paper', 'cardboard'], PAPER_DESCRIPTION),
            'organic': (9541350, 'Grünabfuhr ganzes Gemeindegebiet Uzwil', ['organic'],
                        'Grünabfuhr, Bereitstellung bis 7.00 Uhr (Start ab 6.30 Uhr in Ober- und Niederstetten, '
                        'Algetshausen, Henau)'),
            'metal': (3355629, 'Metall Uzwil / Niederuzwil', ['metal'],
                      'Sammelstellen: Uzwil Bahnhof Friedbergstrasse, Marktplatz Niederuzwil, Dorfbrunnen Stolzenberg, '
                      'Parkplatz Bahnhof Algetshausen, Feuerwehrdepot Henau, Tunnel Niederstetten, Dorfbrunnen '
                      'Oberstetten. Keine Elektro- und Elektronikgeräte'),
        },
        'areas': {
            'Uzwil': ('9240', ['waste', 'paper', 'organic', 'metal']),
        },
    },
}


def download_dates(apid, title):
    """Return the dates of an iCalendar of the app (each feed is only downloaded once)."""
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


def run(region, definition):
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{region}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, '..', region, f'{region}.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV {region}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        return

    feed_dates = {
        name: download_dates(apid, title)
        for name, (apid, title, _, _) in definition['feeds'].items()
    }

    new_rows = []
    for area, (zip_code, names) in definition['areas'].items():
        for name in names:
            _, _, waste_types, description = definition['feeds'][name]
            for col_date in feed_dates[name]:
                for waste_type in waste_types:
                    new_rows.append({
                        'region': region,
                        'area': area,
                        'zip': zip_code,
                        'col_date': col_date.isoformat(),
                        'waste_type': waste_type,
                        'description': description[waste_type] if isinstance(description, dict) else description,
                    })

    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing {region}.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)


try:
    for region, definition in REGIONS.items():
        run(region, definition)
except Exception:
    log.exception("Error in zab.py")
    sys.exit(1)
