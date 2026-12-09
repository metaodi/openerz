#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import logging
from zoneinfo import ZoneInfo
from icalendar import Calendar
import recurring_ical_events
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

# Bülach publiziert zwei Kalender (Gebiet Ost und West) über eventfrog.ch, verlinkt auf
# https://www.buelach.ch/entsorgung-versorgung/69790. Der Parameter addId ist nötig, damit auch
# Papier, Sonderabfall und Häckseldienst enthalten sind.
ADD_ID = '6663904187270590577'
calendars = {
    'Ost': f'https://eventfrog.ch/stream/de/eventgroup/6652857603254677856.ics?addId={ADD_ID}',
    'West': f'https://eventfrog.ch/stream/de/eventgroup/6653761904609096256.ics?addId={ADD_ID}',
}

# "Kehricht- und Sperrgutsammlung" gilt für beide Abfallarten. Die separate "Kehrichtsammlung"
# gibt es nur bis Dezember 2026, sie wird auf Kehricht abgebildet (Duplikate werden entfernt).
waste_type_map = {
    'Kehricht- und Sperrgutsammlung': ['waste', 'bulky_goods'],
    'Kehrichtsammlung': ['waste'],
    'Grüngutsammlung': ['organic'],
    'Kartonsammlung': ['cardboard'],
    'Altpapiersammlung': ['paper'],
    'Altmetallsammlung': ['metal'],
    'Sonderabfall': ['special'],
    'Häckseldienst - nur auf Anmeldung': ['chipping_service'],
}
# Keine Abfallart
ignored = {'Flickwerkstatt'}

ZURICH = ZoneInfo('Europe/Zurich')


def rows_for_event(area, event):
    summary = str(event.get('SUMMARY', '')).strip()
    if summary in ignored:
        return []
    try:
        waste_types = waste_type_map[summary]
    except KeyError:
        log.error(f"Could not map {summary}")
        raise
    col_date = event['DTSTART'].dt
    if hasattr(col_date, 'astimezone'):
        # Zeiten sind in UTC angegeben, das Datum gilt in Zürcher Zeit
        col_date = col_date.astimezone(ZURICH).date()
    return [
        {
            'region': 'buelach',
            'area': area,
            'zip': '8180',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': '',
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'buelach.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'buelach.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV buelach.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    start_date, end_date = parse_config.date_range(config)
    unique_rows = {}
    for area, url in calendars.items():
        log.info(f"Download URL: {url}")
        # parse the raw bytes, the server doesn't declare the charset (UTF-8)
        cal = Calendar.from_ical(dl.download_content(url))
        for event in recurring_ical_events.of(cal).between(start_date, end_date):
            for row in rows_for_event(area, event):
                unique_rows.setdefault((row['area'], row['waste_type'], row['col_date']), row)

    log.info(f"Start writing buelach.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in buelach.py")
    sys.exit(1)
