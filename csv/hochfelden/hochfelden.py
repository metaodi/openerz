#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import logging
from urllib.parse import urljoin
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

# Hochfelden publiziert pro Jahr ICS-Dateien (gesamt und pro Abfallart) auf der Seite "Abfallkalender",
# z.B. /files/content/aktuelles/2027/Entsorgungskalender/Agenda_2027_Gesamt.ics.
# Die Links auf die Gesamt-Kalender werden von der Seite gelesen, da sich die URL jedes Jahr ändert.
calendar_page_url = 'https://hochfelden.ch/verwaltung/dienstleistungen/dienstleistungen-details/abfallkalender'

waste_type_map = {
    'Kehricht': ['waste'],
    'Grüngut': ['organic'],
    'Karton-Sammlung': ['cardboard'],
    'Altpapier-Sammlung': ['paper'],
    'Häckselaktion': ['chipping_service'],
}


def ics_urls(page):
    urls = re.findall(r'href="([^"]+Gesamt\.ics)"', page)
    if not urls:
        raise ValueError(f"No ICS link (*Gesamt.ics) found on {calendar_page_url}")
    return sorted({urljoin(calendar_page_url, u) for u in urls})


def rows_for_event(event):
    summary = str(event.get('SUMMARY', '')).strip()
    try:
        waste_types = waste_type_map[summary]
    except KeyError:
        log.error(f"Could not map {summary}")
        raise
    col_date = event['DTSTART'].dt
    col_date = col_date.date() if hasattr(col_date, 'date') else col_date
    return [
        {
            'region': 'hochfelden',
            'area': '',
            'zip': '8182',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': '',
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'hochfelden.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'hochfelden.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV hochfelden.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_page_url}")
    page = dl.download(calendar_page_url)

    start_date, end_date = parse_config.date_range(config)
    unique_rows = {}
    for url in ics_urls(page):
        log.info(f"Download URL: {url}")
        # parse the raw bytes, the server doesn't declare the charset (UTF-8)
        cal = Calendar.from_ical(dl.download_content(url))
        for event in recurring_ical_events.of(cal).between(start_date, end_date):
            for row in rows_for_event(event):
                unique_rows.setdefault((row['waste_type'], row['col_date']), row)

    log.info(f"Start writing hochfelden.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in hochfelden.py")
    sys.exit(1)
