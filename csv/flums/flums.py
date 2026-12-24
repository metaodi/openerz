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

# Flums publiziert Grünabfuhr, Karton, Papier und Alteisen als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen". Die Tabelle enthält nur Termine ab heute, ältere Termine werden
# aus dem Cache übernommen. Kehricht und Sperrgut sind als Regeln in der Config.
calendar_url = 'https://www.flums.ch/abfalldaten'

waste_type_map = {
    'Grünabfuhr': 'organic',
    'Karton': 'cardboard',
    'Papiersammlung': 'paper',
    'Alteisen': 'metal',
}


def row_for_entry(name, col_date, entry):
    # the paper collection has the club in the name, e.g. "Papiersammlung (Turnverein)"
    m = re.match(r'(.*?)\s*(?:\((.*)\))?\s*$', name)
    try:
        waste_type = waste_type_map[m[1]]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return {
        'region': 'flums',
        'area': '',
        'zip': '8890',
        'col_date': col_date,
        'waste_type': waste_type,
        'description': m[2] or '',
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'flums.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'flums.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV flums.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row_for_entry(name, col_date, entry)
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing flums.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in flums.py")
    sys.exit(1)
