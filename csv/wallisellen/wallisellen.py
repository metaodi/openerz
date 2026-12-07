#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import logging
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config
from openerzpy import parse_iweb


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

# Wallisellen publiziert alle Sammeltermine als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen", aufgeteilt in die Gebiete Blau und Gelb (Spalte abfallkreisNameList).
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.wallisellen.ch/abfalldaten'

areas = ['Blau', 'Gelb']

# Sperrgut wird zusammen mit dem Kehricht abgeholt (Entsorgungsinformation der Stadt Wallisellen)
waste_type_map = {
    'Haushaltkehricht': ['waste', 'bulky_goods'],
    'Grüngut': ['organic'],
    'Haushaltkarton': ['cardboard'],
    'Metallsammlung': ['metal'],
    'Papiersammlung': ['paper'],
    'Häckseldienst': ['chipping_service'],
    'Sonderabfallmobil': ['special'],
}

ignore_entries = [
    'ReparierBar',
]


def rows_for_entry(name, col_date, entry):
    if name in ignore_entries:
        return []
    # the area is part of the name (e.g. "Grüngut Blau") and in the column abfallkreisNameList
    art = re.sub(r' (%s)$' % '|'.join(areas), '', name)
    try:
        waste_types = waste_type_map[art]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    entry_areas = re.findall(r'Gebiet (\w+)', entry.get('abfallkreisNameList') or '') or areas
    return [
        {
            'region': 'wallisellen',
            'area': area,
            'zip': '8304',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': '',
        }
        for area in entry_areas
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'wallisellen.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'wallisellen.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV wallisellen.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = []
    for name, col_date, entry in parse_iweb.parse_abfallsammlung(page):
        new_rows.extend(rows_for_entry(name, col_date, entry))

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing wallisellen.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in wallisellen.py")
    sys.exit(1)
