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


# Zweisimmen publiziert die Sammeltermine als Tabelle (JSON im Attribut `data-entities`) auf der Seite
# "Abfallsammlung". Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentliche Kehrichtabfuhr ist eine Regel in der Config.
calendar_url = 'https://www.zweisimmen.ch/abfall'

# Reihenfolge ist relevant: der erste passende Anfang des Namens gilt
waste_type_map = (
    ('Abfuhr Weihnachtsbäume', ('organic',), 'Weihnachtsbäume'),
    ('Abfallsammlungen Papier / Karton', ('paper', 'cardboard'), ''),
    ('Abfallsammlung Grünabfälle', ('organic',), 'Gebührenpflichtig'),
)
# zurzeit keine
ignored = ()


def rows_for_entry(name, col_date):
    if name.startswith(ignored):
        return []
    for prefix, waste_types, description in waste_type_map:
        if name.startswith(prefix):
            break
    else:
        log.error(f"Could not map {name}")
        raise KeyError(name)

    return [{
        'region': 'zweisimmen',
        'area': '',
        'zip': '3770',
        'col_date': col_date,
        'waste_type': waste_type,
        'description': description,
    } for waste_type in waste_types]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'zweisimmen.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'zweisimmen.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV zweisimmen.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows, source_types=())

    log.info("Start writing zweisimmen.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in zweisimmen.py")
    sys.exit(1)
