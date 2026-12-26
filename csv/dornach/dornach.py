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

# Dornach publiziert Grünabfuhr, Altpapier und Karton als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen". Die Grünabfuhr ist in die Gebiete Ost und West aufgeteilt.
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Hauskehricht und Kleinsperrgut sind als Regeln in der Config, die Tabelle führt davon nur einzelne Termine.
calendar_url = 'https://www.dornach.ch/abfallsammlung'

areas = ['Ost', 'West']


def rows_for_entry(name, col_date):
    if name.startswith('Hauskehricht und Kleinsperrgut'):
        log.info(f"Skip {name} {col_date} (rule in config)")
        return []
    description = ''
    entry_areas = ['']
    m = re.match(r'Grünabfuhr \((?P<area>Ost|West)\)(?P<xmas> \+ Weihnachtsbaumentsorgung)?$', name)
    if m:
        waste_type = 'organic'
        entry_areas = [m['area']]
        if m['xmas']:
            description = 'Grünabfuhr und Weihnachtsbäume (max. 2.5 m, ohne Dekoration)'
    elif name == 'Altpapier':
        waste_type = 'paper'
    elif name == 'Kartonsammlung':
        waste_type = 'cardboard'
    else:
        log.error(f"Could not map {name}")
        raise KeyError(name)
    return [
        {
            'region': 'dornach',
            'area': area,
            'zip': '4143',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for area in entry_areas
    ]

try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'dornach.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'dornach.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV dornach.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = []
    for name, col_date, _ in parse_iweb.parse_abfallsammlung(page):
        new_rows.extend(rows_for_entry(name, col_date))

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing dornach.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in dornach.py")
    sys.exit(1)
