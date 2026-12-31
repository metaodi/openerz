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


# Brislach publiziert die Sammeltermine als Tabelle (JSON im Attribut `data-entities`) auf der Seite
# "Abfallsammlungen". Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentliche Kehrichtabfuhr samt Verschiebedaten ist eine Regel in der Config.
# Beim zweitägigen Häckseldienst wird der erste Tag übernommen.
calendar_url = 'https://www.brislach.ch/abfalldaten'

# Reihenfolge ist relevant: der erste passende Anfang des Namens gilt
waste_type_map = (
    ('Weihnachtsbaum-Entsorgung', ('organic',), 'Weihnachtsbäume'),
    ('Papiersammlung', ('paper',), ''),
    ('Kartonsammlung', ('cardboard',), ''),
    ('Häckseldienst', ('chipping_service',), 'Freitag und Samstag, Voranmeldung erforderlich'),
    ('Alteisen-Entsorgung', ('metal',), 'Container bei der Zivilschutzanlage'),
)
# die Verschiebedaten der Kehrichtabfuhr stehen in der Config
ignored = ('Verschiebedatum Kehrichtabfuhr',)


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
        'region': 'brislach',
        'area': '',
        'zip': '4225',
        'col_date': col_date,
        'waste_type': waste_type,
        'description': description,
    } for waste_type in waste_types]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'brislach.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'brislach.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV brislach.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date)
    ]

    # a new replacement date of the waste collection has to be added to the config
    replacements = {str(d) for d in config['collections']['waste'][0]['holiday_replacement'].values()}
    for name, col_date, _ in parse_iweb.parse_abfallsammlung(page):
        if name.startswith(ignored) and col_date not in replacements:
            log.warning(f"Replacement date {col_date} is missing in brislach.yml")

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows, source_types=())

    log.info("Start writing brislach.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in brislach.py")
    sys.exit(1)
