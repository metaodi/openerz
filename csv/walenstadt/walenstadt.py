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

# Walenstadt publiziert alle Sammeltermine als Tabelle (JSON im Attribut `data-entities`) auf der Seite
# "Abfalldaten". Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.walenstadt.ch/abfalldaten'

# Dörfer mit eigenen Terminen; Einträge ohne Gebiet gelten für das ganze Gemeindegebiet.
# Tscherlach gehört beim Kehricht zu Berschis, beim Altpapier zu Walenstadt.
WALENSTADT = 'Walenstadt/Walenstadtberg'
BERSCHIS = 'Berschis'
TSCHERLACH = 'Tscherlach'

# Berschis hat eine eigene PLZ; die übrigen Gebiete und die Sammlungen ohne Gebiet laufen unter 8880
zip_of_area = {BERSCHIS: '8892'}

# Name in der Tabelle -> (Abfallarten, Gebiete)
collection_map = {
    'Hauskehricht Walenstadt / Walenstadtberg': (('waste', 'bulky_goods'), (WALENSTADT,)),
    'Hauskehricht Berschis / Tscherlach': (('waste', 'bulky_goods'), (BERSCHIS, TSCHERLACH)),
    'Papiersammlung Walenstadt, Walenstadtberg und Tscherlach': (('paper',), (WALENSTADT, TSCHERLACH)),
    'Papiersammlung Berschis': (('paper',), (BERSCHIS,)),
    'Grünabfuhr': (('organic',), ('',)),
    'Kartonsammlung': (('cardboard',), ('',)),
    'Häckseldienst': (('chipping_service',), ('',)),
}


def collection_dates(col_date, entry):
    """
    Return all dates of an entry. Multi-day collections (Häckseldienst) are listed once,
    e.g. "06.04.2027 - 07.04.2027".
    """
    dates = {f'{y}-{m}-{d}' for d, m, y in re.findall(r'(\d{2})\.(\d{2})\.(\d{4})', entry['_anlassDate'])}
    return sorted(dates | {col_date})


def rows_for_entry(name, col_date, entry):
    try:
        waste_types, areas = collection_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    description = 'mit Voranmeldung' if 'chipping_service' in waste_types else ''
    return [
        {
            'region': 'walenstadt',
            'area': area,
            'zip': zip_of_area.get(area, '8880'),
            'col_date': day,
            'waste_type': waste_type,
            'description': description,
        }
        for day in collection_dates(col_date, entry)
        for waste_type in waste_types
        for area in areas
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'walenstadt.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'walenstadt.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV walenstadt.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date, entry)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing walenstadt.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in walenstadt.py")
    sys.exit(1)
