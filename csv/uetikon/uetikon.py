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

# Uetikon am See publiziert die Sammeltermine (Papier, Karton, Metall, Sonderabfall) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentlichen Abfuhren (Kehricht, Sperrgut, Grüngut) sind als Regeln in der Config.
calendar_url = 'https://www.uetikonamsee.ch/abfalldaten'

waste_type_map = {
    'Karton': 'cardboard',
    'Altpapier': 'paper',
    'Metall/Alteisen, Strassensammlungen': 'metal',
}


def row_for_entry(name, col_date):
    description = ''
    # mobile Sonderabfallsammlung, z.B. "Sonderabfälle Männedorf"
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
    return {
        'region': 'uetikon',
        'area': '',
        'zip': '8707',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'uetikon.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'uetikon.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV uetikon.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [row_for_entry(name, col_date) for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing uetikon.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in uetikon.py")
    sys.exit(1)
