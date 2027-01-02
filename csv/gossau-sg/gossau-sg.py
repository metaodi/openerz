#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the city of Gossau SG from the Abfallkalender Gossau of the ZAB app
(Zweckverband Abfallverwertung Bazenheid, anthrazit app https://zab.citymobile.ch/index.php?apid=3414158).

The app has an iCalendar per category and area (/appl/ical.php?apid=<id>). The feeds only contain
dates from today on, older dates are kept from the cache (cache: calendar).

Areas (`area`):
  - Gossau:           Kehricht on Tuesday, Papier und Karton "Gossau"
  - Arnegg:           Kehricht on Tuesday (Gossau inkl. Arnegg), Papier und Karton "Arnegg"
  - Degenau:          Kehricht on Monday (Gewerbecontainer Degenau), Papier und Karton "Gossau"
  - Weiler und Höfe:  Kehricht on Tuesday, Papier und Karton only on the two dates "inkl. Weiler und Höfe"
Organic waste, Metall and Häckseldienst are the same in the whole city.

From 2027 the Kehricht is collected on Tuesday in the whole municipality ("Gossau Süd" on Thursday ends in 2026).
Households put their bags into the Unterflurbehälter (UFB) every day, the Kehricht collection only
serves the Gewerbecontainer and bulky waste (Sperrgut).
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

REGION = 'gossau-sg'
ICS_URL = 'https://zab.citymobile.ch/appl/ical.php?apid={apid}'
# the server limits the requests: pause between the downloads
DELAY = 2

UFB_NOTE = 'Haushalte entsorgen Säcke täglich im Kehricht-Unterflurbehälter (UFB). Bereitstellung bis 7.00 Uhr'
# the Kehricht collection only serves business containers and bulky goods: one description per waste type
WASTE_DESCRIPTION = {
    'waste': f'Nur Gewerbecontainer. {UFB_NOTE}',
    'bulky_goods': 'Sperrgut, Bereitstellung bis 7.00 Uhr',
}
DEGENAU_DESCRIPTION = {
    'waste': f'Nur Gewerbecontainer Degenau. {UFB_NOTE}',
    'bulky_goods': 'Sperrgut, Bereitstellung bis 7.00 Uhr',
}
ORGANIC_DESCRIPTION = 'Gebührenpflichtig, Bereitstellung bis 7.00 Uhr in Grüncontainer an den Sammelstellen'
CHIPPING_DESCRIPTION = 'Häckseldienst, gebührenpflichtig, Anmeldung bei der Beratungsstelle der Gemeinde'
PAPER_DESCRIPTION = 'Papier und Karton getrennt bündeln, Bereitstellung vor 7.00 Uhr'

# feed: (apid, expected title of the events, waste types, description: text or dict per waste type)
FEEDS = {
    'waste_gossau': (269019599, 'Kehrichtsammlung Gossau inkl. Arnegg', ['waste', 'bulky_goods'], WASTE_DESCRIPTION),
    'waste_degenau': (1847422605, 'Kehrichtsammlung Gewerbecontainer Degenau', ['waste', 'bulky_goods'], DEGENAU_DESCRIPTION),
    'paper_gossau': (6368758, 'Papier und Karton Gossau', ['paper', 'cardboard'], PAPER_DESCRIPTION),
    'paper_arnegg': (2920107, 'Papier und Karton Arnegg', ['paper', 'cardboard'], PAPER_DESCRIPTION),
    'paper_weiler': (7878469, 'Papier und Karton Gossau inkl. Weiler und Höfe', ['paper', 'cardboard'], PAPER_DESCRIPTION),
    'metal': (6315287, 'Metall', ['metal'], ''),
    'organic': (2988125, 'Bioabfuhr', ['organic'], ORGANIC_DESCRIPTION),
    'chipping': (15542687, 'Häckseldienst', ['chipping_service'], CHIPPING_DESCRIPTION),
}

# area: (zip, feeds)
AREAS = {
    'Gossau': ('9200', ['waste_gossau', 'paper_gossau', 'metal', 'organic', 'chipping']),
    'Arnegg': ('9212', ['waste_gossau', 'paper_arnegg', 'metal', 'organic', 'chipping']),
    'Degenau': ('9200', ['waste_degenau', 'paper_gossau', 'metal', 'organic', 'chipping']),
    'Weiler und Höfe': ('9200', ['waste_gossau', 'paper_weiler', 'metal', 'organic', 'chipping']),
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


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{REGION}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, f'{REGION}.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV {REGION}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    feed_dates = {
        name: download_dates(apid, title)
        for name, (apid, title, _, _) in FEEDS.items()
    }

    new_rows = []
    for area, (zip_code, names) in AREAS.items():
        for name in names:
            _, _, waste_types, description = FEEDS[name]
            for col_date in feed_dates[name]:
                for waste_type in waste_types:
                    new_rows.append({
                        'region': REGION,
                        'area': area,
                        'zip': zip_code,
                        'col_date': col_date.isoformat(),
                        'waste_type': waste_type,
                        'description': description[waste_type] if isinstance(description, dict) else description,
                    })

    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing {REGION}.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception(f"Error in {REGION}.py")
    sys.exit(1)
