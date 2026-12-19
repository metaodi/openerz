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

# Regensdorf publiziert zwei ICS-Kalender (Tour Nord und Süd, Süd = südlich der Bahnlinie) in der
# Dienstleistung "Entsorgungskalender" (https://www.regensdorf.ch/_rtr/dienst_11209).
# Die Dokumente (_doc/<id>) leiten auf die Datei weiter, die ID ändert sich mit dem Jahr.
calendars = {
    'Nord': 'https://www.regensdorf.ch/_doc/7406926',
    'Süd': 'https://www.regensdorf.ch/_doc/7406929',
}

# Christbäume werden mit dem Grüngut abgeholt
waste_type_map = {
    'Kehricht': ['waste'],
    'Grüngut': ['organic'],
    'Grüngut und Christbäume': ['organic'],
    'Karton': ['cardboard'],
    'Papiersammlung': ['paper'],
    'Häckseldienst': ['chipping_service'],
    'Sonderabfallmobil': ['special'],
}

ZURICH = ZoneInfo('Europe/Zurich')


def rows_for_event(area, event):
    summary = str(event.get('SUMMARY', '')).strip()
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
            'region': 'regensdorf',
            'area': area,
            'zip': '8105',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': '',
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'regensdorf.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'regensdorf.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV regensdorf.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    start_date, end_date = parse_config.date_range(config)
    unique_rows = {}
    for area, url in calendars.items():
        log.info(f"Download URL: {url}")
        cal = Calendar.from_ical(dl.download_content(url))
        for event in recurring_ical_events.of(cal).between(start_date, end_date):
            for row in rows_for_event(area, event):
                unique_rows.setdefault((row['area'], row['waste_type'], row['col_date']), row)

    log.info(f"Start writing regensdorf.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in regensdorf.py")
    sys.exit(1)
