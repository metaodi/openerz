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

# Ermensee publiziert die Sammeltermine als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen" (/abfallsammlungen).
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht (fehlt in der Tabelle) und Christbäume kommen aus Regeln in der Config.
calendar_url = 'https://www.ermensee.ch/abfallsammlungen'

# Name in der Tabelle -> (Abfallarten, Beschreibung)
waste_type_map = {
    'Grünabfuhr': (['organic'], ''),
    'Papier- und Kartonsammlung': (['paper', 'cardboard'], ''),
    'Häckseldienst': (['chipping_service'], 'Mit Anmeldung bei der Gemeindeverwaltung'),
    'Entsorgungstag (Alteisen- und Sperrgutsammlung)': (
        ['metal', 'bulky_goods'], 'Entsorgungstag beim Schulhaus, 9.00-11.00 Uhr'),
}

# Grüngut kommt aus der Tabelle und aus einer Regel (Christbäume)
source_types = ('organic',)


def rows_for_entry(name, col_date):
    try:
        waste_types, description = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'ermensee',
            'area': '',
            'zip': '6294',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'ermensee.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'ermensee.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV ermensee.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows, source_types=source_types)

    log.info("Start writing ermensee.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in ermensee.py")
    sys.exit(1)
