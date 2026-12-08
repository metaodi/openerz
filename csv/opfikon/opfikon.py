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

# Opfikon publiziert die Sammeltermine (Papier, Karton, Häckseldienst, Sonderabfall) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Karton wird im Glattpark zusätzlich gesammelt: Die Kartontermine sind deshalb in die Gebiete `glattpark`
# und `stadt` (übriges Stadtgebiet) aufgeteilt, die Termine für das ganze Stadtgebiet gelten für beide.
# Die wöchentlichen Abfuhren (Kehricht, Sperrgut, Grüngut) sind als Regeln in der Config.
calendar_url = 'https://www.opfikon.ch/abfalldaten'

# Name in der Tabelle -> [(Gebiet, Abfallart)]
waste_type_map = {
    'Papiersammlung (ganzes Stadtgebiet)': [('', 'paper')],
    'Kartonsammlung (ganzes Stadtgebiet)': [('glattpark', 'cardboard'), ('stadt', 'cardboard')],
    'Kartonsammlung nur Glattpark': [('glattpark', 'cardboard')],
    'Häckseldienst': [('', 'chipping_service')],
    'Sonderabfallsammlung': [('', 'special')],
}

# Einträge in der Tabelle, die keine Abfuhr sind, z.B. "keine Papier- und Kartonsammlung! - Fehler im Entsorgungskalender"
ignored_prefix = 'keine '


def row_for_entry(name, col_date):
    try:
        targets = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'opfikon',
            'area': area,
            'zip': '8152',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': '',
        }
        for area, waste_type in targets
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'opfikon.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'opfikon.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV opfikon.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)
        if not name.startswith(ignored_prefix)
        for row in row_for_entry(name, col_date)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing opfikon.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in opfikon.py")
    sys.exit(1)
