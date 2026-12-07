#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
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

# Birmensdorf publiziert die Sammeltermine (Grüngut, Papier, Karton, Sonderabfall) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallkalender".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht und Sperrgut sind als Regeln in der Config.
calendar_url = 'https://www.birmensdorf.ch/abfalldaten'

waste_type_map = {
    'Grüngut': 'organic',
    'Papier': 'paper',
    'Karton': 'cardboard',
    'Sonderabfall': 'special',
}


def row_for_entry(name, col_date):
    try:
        current_waste_type = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return {
        'region': 'birmensdorf',
        'area': '',
        'zip': '8903',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': '',
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'birmensdorf.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'birmensdorf.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV birmensdorf.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [row_for_entry(name, col_date) for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing birmensdorf.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in birmensdorf.py")
    sys.exit(1)
