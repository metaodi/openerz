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

# Hittnau publiziert die Sammeltermine (Grüngut, Karton, Papier, Häckseldienst, Sonderabfall) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht und Sperrgut (jeden Montag) sind als Regeln in der Config.
calendar_url = 'https://www.hittnau.ch/abfalldaten'

waste_type_map = {
    'Grüngutsammlung': 'organic',
    'Grüngutsammlung (inkl. Christbaumsammlung)': 'organic',
    'Kartonsammlung': 'cardboard',
    'Papiersammlung': 'paper',
    'Häckseldienst': 'chipping_service',
}
christmas_tree_entry = 'Grüngutsammlung (inkl. Christbaumsammlung)'


def row_for_entry(name, col_date):
    description = ''
    # mobile Sonderabfallsammlung in Hittnau oder einer Nachbargemeinde, z.B. "Sonderabfall Bauma"
    m = re.match(r'Sonderabfall (?P<ort>.+)$', name)
    if m:
        current_waste_type = 'special'
        description = m['ort']
    else:
        try:
            current_waste_type = waste_type_map[name]
        except KeyError:
            log.error(f"Could not map {name}")
            raise
        if name == christmas_tree_entry:
            description = 'inkl. Christbäume'
    return {
        'region': 'hittnau',
        'area': '',
        'zip': '8335',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'hittnau.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'hittnau.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV hittnau.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [row_for_entry(name, col_date) for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)]
    # the Christmas tree collection is listed in addition to the organic waste collection of the same day
    trees = {r['col_date'] for r in new_rows if r['description'] == 'inkl. Christbäume'}
    new_rows = [
        r for r in new_rows
        if not (r['waste_type'] == 'organic' and r['col_date'] in trees and not r['description'])
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing hittnau.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in hittnau.py")
    sys.exit(1)
