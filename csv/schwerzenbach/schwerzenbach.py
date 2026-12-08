#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import html
import logging
from urllib.parse import urljoin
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

# Hochfelden publiziert pro Jahr ICS-Dateien (gesamt und pro Abfallart) auf der Seite "Abfallkalender",
# z.B. /files/content/aktuelles/2027/Entsorgungskalender/Agenda_2027_Gesamt.ics.
# Die Links auf die Gesamt-Kalender werden von der Seite gelesen, da sich die URL jedes Jahr ändert.

# Schwerzenbach publiziert pro Jahr ICS-Dateien (gesamt und pro Abfallart) auf der Seite "Digitaler Abfallkalender",
# z.B. /fileadmin/user_upload/Abfall_und_Entsorgung/digitaler_Abfallkalender_2027/2027_Abfalldaten_für_digitalen_Kalender..ics.
# Die Links auf die Gesamt-Kalender ("für digitalen Kalender") werden von der Seite gelesen,
# da sich die URL jedes Jahr ändert.
calendar_page_url = 'https://www.schwerzenbach.ch/dienstleistungen/umwelt-und-bauen/recycling-und-entsorgung/digitaler-abfallkalender-1/'

waste_type_map = {
    'Kehricht & Sperrgut': ['waste', 'bulky_goods'],
    'Grüngut': ['organic'],
    'Grüngut *inkl. Christbäume': ['organic'],
    'Papiersammlung': ['paper'],
    'Kartonabfuhr': ['cardboard'],
    'Altmetall': ['metal'],
    'Deponiegut': ['incombustibles'],
    'Sonderabfall': ['special'],
    'Häckseldienst': ['chipping_service'],
    'Clean-up-Day': [],
}


def ics_urls(page):
    urls = re.findall(r'href="([^"]+f(?:%C3%BC|ü)r_digitalen_Kalender[^"]*\.ics)"', page)
    if not urls:
        raise ValueError(f"No ICS link (*für_digitalen_Kalender*.ics) found on {calendar_page_url}")
    return sorted({urljoin(calendar_page_url, html.unescape(u)) for u in urls})


def rows_for_event(event):
    summary = str(event.get('SUMMARY', '')).strip()
    try:
        waste_types = waste_type_map[summary]
    except KeyError:
        log.error(f"Could not map {summary}")
        raise
    description = ''
    # Ort und Zeit der Sonderabfallsammlung stehen in der Beschreibung
    if 'special' in waste_types:
        description = str(event.get('DESCRIPTION', '')).strip()
    col_date = event['DTSTART'].dt
    col_date = col_date.date() if hasattr(col_date, 'date') else col_date
    return [
        {
            'region': 'schwerzenbach',
            'area': '',
            'zip': '8603',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'schwerzenbach.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'schwerzenbach.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV schwerzenbach.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_page_url}")
    page = dl.download(calendar_page_url)

    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    unique_rows = {}
    for url in ics_urls(page):
        log.info(f"Download URL: {url}")
        cal = Calendar.from_ical(dl.download_content(url))
        # only VEVENTs are used, the VTIMEZONE contains DTSTARTs and RRULEs as well
        for event in cal.walk('VEVENT'):
            for row in rows_for_event(event):
                if start <= row['col_date'] < end:
                    unique_rows.setdefault((row['waste_type'], row['col_date']), row)

    log.info(f"Start writing schwerzenbach.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in schwerzenbach.py")
    sys.exit(1)
