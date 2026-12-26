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

# Hofstetten-Flüh publiziert die Sammeltermine (ausser Hauskehricht) als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen". Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache
# übernommen. Der Häckseldienst findet in Flüh und Hofstetten an verschiedenen Tagen statt.
# Die wöchentliche Kehrichtabfuhr ist als Regel in der Config.
calendar_url = 'https://www.hofstettenflueh.ch/abfalldaten'

chipping_description = 'Häckseldienst, Haus zu Haus auf Anmeldung, ab 06.30 Uhr'

# name -> (waste type, area, description)
entries = {
    'Weihnachtsbaumsammlung': ('organic', '', 'Weihnachtsbäume (max. 2.5 m, ohne Dekoration), ab 07.00 Uhr'),
    'Altpapier + Karton': (('paper', 'cardboard'), '', 'ab 06.30 Uhr'),
    'Häckseldienst Flüh': ('chipping_service', 'Flüh', chipping_description),
    'Häckseldienst Hofstetten': ('chipping_service', 'Hofstetten', chipping_description),
    'Metallsammlung Hofstetten': ('metal', '', 'Alteisen, Hofstetten Parkplatz Primarschule, 10-12 Uhr'),
}


def rows_for_entry(name, col_date):
    try:
        waste_types, area, description = entries[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    if isinstance(waste_types, str):
        waste_types = (waste_types,)
    return [
        {
            'region': 'hofstetten-flueh',
            'area': area,
            'zip': '4114',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]

try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'hofstetten-flueh.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'hofstetten-flueh.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV hofstetten-flueh.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = []
    for name, col_date, _ in parse_iweb.parse_abfallsammlung(page):
        new_rows.extend(rows_for_entry(name, col_date))

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing hofstetten-flueh.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in hofstetten-flueh.py")
    sys.exit(1)
