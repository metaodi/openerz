#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import logging
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config
from openerzpy import parse_weblication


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

# Thierachern publiziert den Abfallkalender als HTML-Liste (Weblication-Modul "Abfallkalender") mit Einzelterminen
# für Grüngut, Karton, Papier, Häckseldienst und Altmetall (ein Gebiet). Die Liste enthält nur Termine ab heute,
# ältere Termine werden aus dem Cache übernommen. Der Kehricht fehlt in der Liste, er kommt als Regel aus der Config.
calendar_url = 'https://www.thierachern.ch/de/abfallwirtschaft/abfallkalender/'

# Abfallart der Liste -> Abfallarten
types = {
    'Grüngut': ['organic'],
    'Karton': ['cardboard'],
    'Papier': ['paper'],
    'Häckseldienst': ['chipping_service'],
    'Altmetall': ['metal'],
}

default_zip = '3634'


def rows_for_entries(entries):
    rows = []
    for e in entries:
        # the calendar has no zones, a zone would need a change of the script
        if e['name'] not in types or e['zone']:
            log.error(f"Could not map {e['name']!r} / {e['zone']!r}")
            raise KeyError(e['name'])
        for waste_type in types[e['name']]:
            rows.append({
                'region': 'thierachern',
                'area': '',
                'zip': default_zip,
                'col_date': e['col_date'],
                'waste_type': waste_type,
                'description': '',
            })
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'thierachern.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'thierachern.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV thierachern.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    entries = parse_weblication.parse_entries(page)
    if not entries:
        raise ValueError("No entries found on the page")
    new_rows = rows_for_entries(entries)

    # the list only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing thierachern.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in thierachern.py")
    sys.exit(1)
