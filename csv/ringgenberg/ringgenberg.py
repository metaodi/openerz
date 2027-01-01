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


# Ringgenberg publiziert die Sammeltermine als Tabelle (JSON im Attribut `data-entities`) auf der Seite
# "Abfallsammlungen". Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentliche Kehrichtabfuhr ist eine Regel in der Config.
calendar_url = 'https://www.ringgenberg.ch/abfalldaten'

# Reihenfolge ist relevant: der erste passende Anfang des Namens gilt
waste_type_map = (
    ('Papiersammlung', ('paper', 'cardboard'), 'Ringgenberg, Goldswil und Niederried, bis 8.00 Uhr'),
    ('Grünabfuhr', ('organic',), 'Ringgenberg und Goldswil, bis 7.00 Uhr'),
    ('Sperrgutabfuhr', ('bulky_goods',), 'Mit Sperrgutmarke, auch Altmetall, bis 8.00 Uhr'),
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
        'region': 'ringgenberg',
        'area': '',
        'zip': '3852',
        'col_date': col_date,
        'waste_type': waste_type,
        'description': description,
    } for waste_type in waste_types]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'ringgenberg.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'ringgenberg.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV ringgenberg.csv from {cache_config['calendar']}...")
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
    rows = cache.merge_with_cache(config, new_rows, source_types=('bulky_goods',))

    log.info("Start writing ringgenberg.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in ringgenberg.py")
    sys.exit(1)
