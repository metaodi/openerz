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

# Starrkirch-Wil publiziert die Sammeltermine (Grüngut, Papier und Karton, Häckselaktionen, Altmetall, Sondermüll)
# als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht und Sperrgut (jeden Freitag, Ausnahmen bei Feiertagen) sind als Regeln in der Config.
base_url = 'https://www.starrkirch-wil.ch'
calendar_url = f'{base_url}/abfalldaten'

# Abfallart(en) pro Eintrag der Tabelle
waste_type_map = {
    'Grünabfuhr': ['organic'],
    'Weihnachtsbaumsammlung': ['organic'],
    'Papier- und Kartonabfuhr': ['paper', 'cardboard'],
    'Häcksel-Aktion': ['chipping_service'],
    'Altmetallabfuhr': ['metal'],
    'Sondermüllsammlung': ['special'],
}

# Einträge in der Tabelle, die nicht als Abfallart übernommen werden
ignored_entries = [
    'Kehricht- und Sperrgutabfuhr',  # Regel in der Config (Ausnahmen bei Feiertagen als holiday_replacement)
    'Kunststoff-Sammlung',  # keine Abfallart in OpenERZ
    'Bring- und Holtag im Werkhof Olten',
]


def rows_for_entry(name, col_date):
    try:
        waste_types = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'starrkirch-wil',
            'area': '',
            'zip': '4656',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': 'Christbäume' if name == 'Weihnachtsbaumsammlung' else '',
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'starrkirch-wil.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'starrkirch-wil.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV starrkirch-wil.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _entry in parse_iweb.parse_abfallsammlung(page)
        if name not in ignored_entries
        for row in rows_for_entry(name, col_date)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    # organic waste comes from the table only, the types of the table must be kept from the cache
    source_types = {t for types in waste_type_map.values() for t in types}
    rows = cache.merge_with_cache(config, new_rows, source_types=source_types)

    log.info("Start writing starrkirch-wil.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in starrkirch-wil.py")
    sys.exit(1)
