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

# Hägendorf publiziert alle Sammeltermine (Kehricht, Grüngut, Häckseldienst, Papier und Karton,
# Annahmestelle Werkhof, Schadstoffmobil) als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen". Die Tabelle enthält nur Termine ab heute,
# ältere Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.haegendorf.ch/abfalldaten'

# Papier und Karton werden am selben Tag gesammelt (getrennt gebündelt)
waste_type_map = {
    'Kehrichtabfuhr': [('waste', '')],
    'Grünabfuhr': [('organic', '')],
    # Weihnachtsbäume: werden mit der Grünabfuhr am selben Tag (13.01.2027) abgeholt, kein eigener Termin
    'Weihnachtsbäume': [],
    'Häckseldienst': [('chipping_service', '')],
    'Papier- und Kartonsammlung': [('paper', ''), ('cardboard', '')],
    # jeden letzten Samstag im Monat, nur kleine Mengen nicht brennbarer Materialien (Alteisen, Bauschutt, ...)
    'Annahmestelle: Werkhof-Areal': [('incombustibles', 'Annahmestelle Werkhof-Areal, 10.00-12.00 Uhr')],
    'Schadstoffmobil Werkhof-Areal': [('special', 'Werkhof-Areal, Solothurnerstrasse 23')],
}


def rows_for_entry(name, col_date):
    try:
        waste_types = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'haegendorf',
            'area': '',
            'zip': '4614',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type, description in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'haegendorf.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'haegendorf.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV haegendorf.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = []
    for name, col_date, _ in parse_iweb.parse_abfallsammlung(page):
        new_rows.extend(rows_for_entry(name, col_date))

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing haegendorf.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in haegendorf.py")
    sys.exit(1)
