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

# Volketswil publiziert pro Jahr eine ICS-Datei pro Abfuhrkreis (Abfuhrkreis 1, 2 und 3+4) auf der Seite
# "Abfall und Recycling", z.B. /public/upload/assets/14887/Volketswil_Entsorgungstermine_2027_Abfuhrkreis1.ics.
# Die Links werden von der Seite gelesen, da sich die URL jedes Jahr ändert.
# Die Kreise unterscheiden sich nur beim Kehricht/Sperrgut, alle anderen Abfuhren gelten für die ganze Gemeinde.
calendar_page_url = 'https://www.volketswil.ch/alltag-und-gesellschaft/abfall-und-recycling.html/401'

waste_type_map = {
    'Kehricht, Sperrgut': ['waste', 'bulky_goods'],
    'Grüngut': ['organic'],
    'Grüngut, Christbaum': ['organic'],
    'Papier': ['paper'],
    'Karton': ['cardboard'],
    'Sonderabfall': ['special'],
    'Metall': ['metal'],
    'Grubengut': ['incombustibles'],
    'Häckseldienst': ['chipping_service'],
}
# Waste types collected per Abfuhrkreis, all others are the same in every Kreis
area_types = {'waste', 'bulky_goods'}


def ics_urls(page):
    """Return a list of (url, areas) for all ICS files of the Abfuhrkreise, e.g. Abfuhrkreise3_4 -> ['3', '4']."""
    urls = {}
    for url in re.findall(r'href="([^"]+_Abfuhrkreise?([0-9_]+)\.ics(?:\?[^"]*)?)"', page):
        urls[urljoin(calendar_page_url, html.unescape(url[0]))] = url[1].split('_')
    if not urls:
        raise ValueError(f"No ICS link (*_Abfuhrkreis*.ics) found on {calendar_page_url}")
    return sorted(urls.items())


def rows_for_event(event, areas):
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
            'region': 'volketswil',
            'area': area if waste_type in area_types else '',
            'zip': '8604',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': '',
        }
        for waste_type in waste_types
        for area in areas
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'volketswil.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'volketswil.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV volketswil.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_page_url}")
    page = dl.download(calendar_page_url)

    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date(), end_date.date()
    unique_rows = {}
    for url, areas in ics_urls(page):
        log.info(f"Download URL: {url} (Abfuhrkreis {', '.join(areas)})")
        cal = Calendar.from_ical(dl.download_content(url))
        # only VEVENTs are used, the VTIMEZONE may contain DTSTARTs as well
        for event in cal.walk('VEVENT'):
            for row in rows_for_event(event, areas):
                if start.isoformat() <= row['col_date'] < end.isoformat():
                    unique_rows.setdefault((row['area'], row['waste_type'], row['col_date']), row)

    log.info(f"Start writing volketswil.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in volketswil.py")
    sys.exit(1)
