#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import logging
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config
from openerzpy import parse_weblication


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

# Münchenbuchsee publiziert den Abfallkalender als HTML-Liste (Weblication-Modul "Abfallkalender") mit Einzelterminen
# pro Abfallart und Zone, inkl. der Verschiebungen an Feiertagen. Die Liste enthält nur Termine ab heute, ältere
# Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.muenchenbuchsee.ch/de/abfallwirtschaft/abfallkalender/'

# Zone der Liste -> (Abfallarten, Gebiet). Gebiet '' gilt für die ganze Gemeinde.
# Papier und Karton werden am selben Tag gesammelt.
zones = {
    'Brennbar Hauskehricht - montags (ganzes Gemeindegebiet - excl. Diemerswil)': (['waste'], 'Montag'),
    'Brennbar Hauskehricht - freitags (ganzes Gemeindegebiet - inkl. Diemerswil)': (['waste'], 'Freitag'),
    'Grüngut nur PLZ 3052': (['organic'], '3052'),
    'Grüngut nur PLZ 3053 (inkl. Diemerswil)': (['organic'], '3053'),
    'Papier/Karton Dorfteil Nord': (['paper', 'cardboard'], 'Nord'),
    'Papier/Karton Dorfteil Süd': (['paper', 'cardboard'], 'Süd'),
    'Häckseln (ganzes Gemeindegebiet - inkl. Diemerswil)': (['chipping_service'], ''),
}

# PLZ der Gemeinde: 3053 (Hauptort und Diemerswil) und 3052
default_zip = '3053'


def rows_for_entries(entries):
    rows = []
    for e in entries:
        try:
            waste_types, area = zones[e['zone']]
        except KeyError:
            log.error(f"Could not map {e['name']!r} / {e['zone']!r}")
            raise
        for waste_type in waste_types:
            rows.append({
                'region': 'muenchenbuchsee',
                'area': area,
                'zip': area if area in ('3052', '3053') else default_zip,
                'col_date': e['col_date'],
                'waste_type': waste_type,
                'description': '',
            })
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'muenchenbuchsee.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'muenchenbuchsee.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV muenchenbuchsee.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    entries = parse_weblication.parse_entries(page)
    if not entries:
        raise ValueError("No entries found on the page")
    new_rows = rows_for_entries(entries)

    # the list only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing muenchenbuchsee.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in muenchenbuchsee.py")
    sys.exit(1)
