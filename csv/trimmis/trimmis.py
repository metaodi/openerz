#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import json
import re
import logging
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

# Trimmis publiziert die Sammeltermine als Online-Kalender (Drupal, Modul fullcalendar_view).
# Die Termine stehen im JSON der Drupal-Settings, die Optionen des Kalenders darin nochmals als JSON-Text.
calendar_url = 'https://www.trimmis.ch/abfallkalender'

# Kategorie im Kalender -> (Abfallart, Beschreibung)
waste_type_map = {
    'Haushaltskehricht': (
        'waste',
        'Sammelplätze Calandaweg, Underhaagweg, Deutsche Strasse 1 sowie Gewerbe- und Industriegebiet; '
        'sonst Molok-Standorte',
    ),
    'Grünabfuhr': ('organic', ''),
    'Karton': ('cardboard', ''),
    'Papier': ('paper', ''),
    'Sperrgut': ('bulky_goods', 'Abgabe beim Werkhof'),
}


def parse_events(page):
    """Return the events (category `des`, date `start`) of the calendar on the page."""
    script = re.search(
        r'<script type="application/json" data-drupal-selector="drupal-settings-json">(.*?)</script>', page, re.S)
    if not script:
        raise ValueError("Drupal settings not found on the page")
    views = json.loads(script.group(1))['fullCalendarView']
    events = [e for view in views for e in json.loads(view['calendar_options'])['events']]
    if not events:
        raise ValueError("No events found in the calendar")
    return events


def row_for_event(event):
    try:
        waste_type, description = waste_type_map[event['des']]
    except KeyError:
        log.error(f"Could not map {event['des']}")
        raise
    return {
        'region': 'trimmis',
        'area': '',
        'zip': 7203,
        'station': '',
        'col_date': event['start'][:10],
        'waste_type': waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'trimmis.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'trimmis.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV trimmis.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    new_rows = [row_for_event(e) for e in parse_events(dl.download(calendar_url))]

    # keep older entries from the cache, in case the calendar drops past years
    rows = cache.merge_with_cache(config, new_rows)
    rows.sort(key=lambda r: (r['col_date'], r['waste_type']))

    log.info("Start writing trimmis.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in trimmis.py")
    sys.exit(1)
