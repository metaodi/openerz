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

# Gebiete = Kombination aus Dorfteil (Papier Nord/Süd) und PLZ (Grüngut 3052/3053), dazu Diemerswil (PLZ 3053).
# Die Liste kennt Zonen pro Abfallart; die App wählt genau ein Gebiet, daher wird jede Zone auf alle
# betroffenen Gebiete abgebildet. Gebiet -> PLZ
areas = {
    'Nord (3053)': '3053',
    'Süd (3053)': '3053',
    'Nord (3052)': '3052',
    'Süd (3052)': '3052',
    'Diemerswil': '3053',
}
without_diemerswil = [a for a in areas if a != 'Diemerswil']

# Zone der Liste -> (Abfallarten, Gebiete). Gebiete [] gilt für die ganze Gemeinde.
# Kehricht Montag: ganzes Gemeindegebiet ohne Diemerswil, Freitag: inkl. Diemerswil (also alle Gebiete Mo und Fr,
# Diemerswil nur Fr). Papier und Karton werden am selben Tag gesammelt.
zones = {
    'Brennbar Hauskehricht - montags (ganzes Gemeindegebiet - excl. Diemerswil)': (['waste'], without_diemerswil),
    'Brennbar Hauskehricht - freitags (ganzes Gemeindegebiet - inkl. Diemerswil)': (['waste'], list(areas)),
    'Grüngut nur PLZ 3052': (['organic'], ['Nord (3052)', 'Süd (3052)']),
    'Grüngut nur PLZ 3053 (inkl. Diemerswil)': (['organic'], ['Nord (3053)', 'Süd (3053)', 'Diemerswil']),
    'Papier/Karton Dorfteil Nord': (['paper', 'cardboard'], ['Nord (3053)', 'Nord (3052)']),
    'Papier/Karton Dorfteil Süd': (['paper', 'cardboard'], ['Süd (3053)', 'Süd (3052)']),
    'Häckseln (ganzes Gemeindegebiet - inkl. Diemerswil)': (['chipping_service'], []),
}


def rows_for_entries(entries):
    rows = []
    for e in entries:
        try:
            waste_types, zone_areas = zones[e['zone']]
        except KeyError:
            log.error(f"Could not map {e['name']!r} / {e['zone']!r}")
            raise
        for waste_type in waste_types:
            for area in zone_areas or ['']:
                rows.append({
                    'region': 'muenchenbuchsee',
                    'area': area,
                    'zip': areas.get(area, '3053'),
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
