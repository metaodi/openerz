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

# Aarwangen publiziert die Sammeltermine (Grünabfuhr, Weihnachtsbäume, Papier, Karton, Häckseldienst)
# als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentlichen Abfuhren (Kehricht, Sperrgut) sind als Regeln in der Config.
calendar_url = 'https://www.aarwangen.ch/abfalldaten'

waste_type_map = {
    'Grünabfuhr': 'organic',
    'Weihnachtsbäume': 'organic',
    'Papiersammlung': 'paper',
    'Kartonsammlung': 'cardboard',
    'Häckseln': 'chipping_service',
}

# die Grünsammelstelle ist eine Bringsammlung am Samstag, keine Abfuhr
ignored_entries = [
    'Grünsammelstelle',
]


def rows_from_page(page):
    rows = {}
    christmas_trees = set()
    for name, col_date, _ in parse_iweb.parse_abfallsammlung(page):
        if name in ignored_entries:
            continue
        try:
            waste_type = waste_type_map[name]
        except KeyError:
            log.error(f"Could not map {name}")
            raise
        description = ''
        if name == 'Weihnachtsbäume':
            christmas_trees.add(col_date)
            description = 'Weihnachtsbäume (vor 7 Uhr bereitstellen)'
        elif waste_type == 'chipping_service':
            description = 'Anmeldung bis 2 Arbeitstage vorher, Tel. 062 926 63 63'
        # Grünabfuhr and Christmas trees can be on the same day: keep one entry per date
        if (waste_type, col_date) in rows and col_date in christmas_trees:
            description = 'Grünabfuhr und Weihnachtsbäume (vor 7 Uhr bereitstellen)'
        rows[(waste_type, col_date)] = {
            'region': 'aarwangen',
            'area': '',
            'zip': '4912',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
    return list(rows.values())


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'aarwangen.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'aarwangen.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV aarwangen.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, rows_from_page(page))

    log.info("Start writing aarwangen.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in aarwangen.py")
    sys.exit(1)
