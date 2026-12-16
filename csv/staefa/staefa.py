#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import logging
from datetime import datetime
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

# Stäfa publiziert pro Jahr ein ICS ("<Jahr> Staefa Abfalltermine komplett.ics") auf der Seite
# "Abfallkalender". Die Links werden von der Seite gelesen, da sich die URL jedes Jahr ändert.
calendar_page_url = 'https://www.staefa.ch/verwaltung/gemeindeverwaltung/dienstleistungen-a-z.html/339/egov_service/754'

# Termine ab diesem Datum stehen als Regeln in config/regions/staefa.yml (Abfallkalender 2027 nur als PDF).
# Termine aus dem ICS werden nur bis dahin übernommen, sonst entstehen Duplikate.
ICS_UNTIL = datetime(2027, 1, 1)

waste_type_map = {
    'Kehricht/Sperrgut': ['waste', 'bulky_goods'],
    'Grüngut': ['organic'],
    'Grüngut/Christbäume': ['organic'],
    'Karton': ['cardboard'],
    'Papier': ['paper'],
    'Sonderabfall': ['special'],
}


def ics_urls(page):
    urls = re.findall(r'href="([^"]+\.ics(?:\?[^"]*)?)"', page)
    if not urls:
        raise ValueError(f"No ICS link found on {calendar_page_url}")
    return sorted({urljoin(calendar_page_url, u) for u in urls})


def rows_for_event(event):
    summary = str(event.get('SUMMARY', '')).strip()
    try:
        waste_types = waste_type_map[summary]
    except KeyError:
        log.error(f"Could not map {summary}")
        raise
    location = str(event.get('LOCATION', '')).strip()
    description = ''
    # Sonderabfall wird an einem bestimmten Ort gesammelt (z.B. Ürikon)
    if 'special' in waste_types and location:
        description = location
    col_date = event['DTSTART'].dt
    col_date = col_date.date() if hasattr(col_date, 'date') else col_date
    return [
        {
            'region': 'staefa',
            'area': '',
            'zip': '8712',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'staefa.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'staefa.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV staefa.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_page_url}")
    page = dl.download(calendar_page_url)

    start_date, end_date = parse_config.date_range(config)
    if end_date > ICS_UNTIL:
        log.info(f"Use ICS only until {ICS_UNTIL:%Y-%m-%d}, later dates come from the rules in the config")
        end_date = ICS_UNTIL
    unique_rows = {}
    for url in ics_urls(page):
        log.info(f"Download URL: {url}")
        cal = Calendar.from_ical(dl.download_content(url))
        for event in recurring_ical_events.of(cal).between(start_date, end_date):
            for row in rows_for_event(event):
                unique_rows.setdefault((row['waste_type'], row['col_date'], row['description']), row)

    log.info(f"Start writing staefa.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in staefa.py")
    sys.exit(1)
