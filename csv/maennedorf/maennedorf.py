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

# Männedorf publiziert die Sammeltermine (Papier, Karton, Altmetall, Sonderabfall, Laub, Christbäume) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentlichen Abfuhren (Kehricht, Sperrgut, Grüngut) sind als Regeln in der Config.
calendar_url = 'https://www.maennedorf.ch/abfalldaten'

waste_type_map = {
    'Kartonsammlung': 'cardboard',
    'Papiersammlung': 'paper',
    'Altmetallsammlung': 'metal',
    # Grüngut wird im Winter nur alle zwei Wochen abgeholt, Laub und Christbäume sind Grüngut-Abfuhren
    'Laubsammlung': 'organic',
    'Christbaumsammlung': 'organic',
    'Sonderabfallsammlung': 'special',
}


def row_for_entry(name, col_date):
    description = ''
    if name == 'Sonderabfallsammlung':
        # Sonderabfall-Mobil, 8.00-11.30 Uhr
        description = 'Park+Ride Mittelwies, 8.00-11.30 Uhr'
    try:
        current_waste_type = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return {
        'region': 'maennedorf',
        'area': '',
        'zip': '8708',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'maennedorf.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'maennedorf.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV maennedorf.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [row_for_entry(name, col_date) for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows, source_types={'organic'})

    log.info("Start writing maennedorf.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in maennedorf.py")
    sys.exit(1)
