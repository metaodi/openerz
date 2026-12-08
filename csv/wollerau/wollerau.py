#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import base64
import logging
from urllib.parse import quote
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

# Wollerau publiziert die Sammeltage als öffentliche Google-Kalender, einen pro Abfallart.
# Die Seite "Recycling und Entsorgung" verlinkt sie mit "In Google Kalender abonnieren"
# (https://calendar.google.com/calendar/u/0?cid=<base64 der Kalender-ID>). Das ICS liegt unter
# https://calendar.google.com/calendar/ical/<Kalender-ID>/public/basic.ics.
# Die Kalender enthalten wiederkehrende Termine (RRULE, EXDATE) und verschobene Termine (RECURRENCE-ID).
calendar_page_url = 'https://www.wollerau.ch/leben-in-wollerau/77323'

waste_type_map = {
    'Kehricht/Sperrgut': ['waste', 'bulky_goods'],
    'Grüngut': ['organic'],
    'Kartonsammlung': ['cardboard'],
    'Altpapiersammlung': ['paper'],
    'Häckselservice': ['chipping_service'],
}


def ics_urls(page):
    cids = re.findall(r'href="https://calendar\.google\.com/calendar/[^"]*[?&]cid=([A-Za-z0-9_=-]+)"', page)
    if not cids:
        raise ValueError(f"No Google calendar link found on {calendar_page_url}")
    urls = set()
    for cid in cids:
        calendar_id = base64.urlsafe_b64decode(cid + '=' * (-len(cid) % 4)).decode('utf-8')
        urls.add(f"https://calendar.google.com/calendar/ical/{quote(calendar_id)}/public/basic.ics")
    return sorted(urls)


def rows_for_event(event):
    summary = str(event.get('SUMMARY', '')).strip()
    try:
        waste_types = waste_type_map[summary]
    except KeyError:
        log.error(f"Could not map {summary}")
        raise
    description = ''
    if 'chipping_service' in waste_types:
        description = 'Anmeldung notwendig'
    col_date = event['DTSTART'].dt
    col_date = col_date.date() if hasattr(col_date, 'date') else col_date
    return [
        {
            'region': 'wollerau',
            'area': '',
            'zip': '8832',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'wollerau.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'wollerau.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV wollerau.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_page_url}")
    page = dl.download(calendar_page_url)

    start_date, end_date = parse_config.date_range(config)
    unique_rows = {}
    for url in ics_urls(page):
        log.info(f"Download URL: {url}")
        cal = Calendar.from_ical(dl.download_content(url))
        for event in recurring_ical_events.of(cal).between(start_date, end_date):
            for row in rows_for_event(event):
                unique_rows.setdefault((row['waste_type'], row['col_date']), row)

    log.info(f"Start writing wollerau.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in wollerau.py")
    sys.exit(1)
