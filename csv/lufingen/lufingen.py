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

# Lufingen publiziert die Sammeltermine (Grüngut, Papier, Karton, Metall, Grubengut, Sonderabfall) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentliche Abfuhr (Kehricht und Sperrgut) ist als Regel in der Config.
calendar_url = 'https://www.lufingen.ch/abfalldaten'

waste_type_map = {
    'Grüngut': 'organic',
    'Altpapier': 'paper',
    'Karton': 'cardboard',
    'Metalle': 'metal',
    'Grubengut': 'incombustibles',
    'Häckseltour': 'chipping_service',
}

# Einträge in der Tabelle, die keine Abfuhr sind
ignored_entries = [
    'Bring- und Holtag',
]


def row_for_entry(name, col_date):
    description = ''
    # mobile Sonderabfallsammlung, z.B. "Sonderabfälle Oberembrach"
    m = re.match(r'Sonderabfälle (?P<ort>.+)$', name)
    if m:
        current_waste_type = 'special'
        description = m['ort']
    else:
        try:
            current_waste_type = waste_type_map[name]
        except KeyError:
            log.error(f"Could not map {name}")
            raise
    return [{
        'region': 'lufingen',
        'area': '',
        'zip': '8426',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': description,
    }]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'lufingen.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'lufingen.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV lufingen.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)
        if not any(name.startswith(ignored) for ignored in ignored_entries)
        for row in row_for_entry(name, col_date)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing lufingen.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in lufingen.py")
    sys.exit(1)
