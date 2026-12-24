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

# Nidau publiziert den Abfallkalender als HTML-Liste (Weblication-Modul "Abfallkalender") mit Einzelterminen pro
# Abfallart und Tour (1-3), inkl. der Verschiebungen an Feiertagen. Die Liste enthält nur Termine ab heute, ältere
# Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.nidau.ch/de/abfallwirtschaft/abfallkalender/'

# Abfallart der Liste -> Abfallarten, None = nicht übernommen (Glas ist keine Abfallart in OpenERZ)
types = {
    'Hauskehricht': ['waste'],
    'Grünabfälle': ['organic'],
    'Papier und Karton': ['paper', 'cardboard'],
    'Plastik': ['plastic'],
    'Glas': None,
}

areas = ['Tour 1', 'Tour 2', 'Tour 3']


def rows_for_entries(entries):
    rows = []
    for e in entries:
        if e['name'] not in types or e['zone'] not in areas:
            raise ValueError(f"Could not map {e['name']!r} / {e['zone']!r}")
        for waste_type in types[e['name']] or []:
            rows.append({
                'region': 'nidau',
                'area': e['zone'],
                'zip': '2560',
                'col_date': e['col_date'],
                'waste_type': waste_type,
                'description': '',
            })
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'nidau.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'nidau.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV nidau.csv from {cache_config['calendar']}...")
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

    log.info(f"Start writing nidau.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in nidau.py")
    sys.exit(1)
