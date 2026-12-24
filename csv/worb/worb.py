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

# Worb publiziert den Abfallkalender als HTML-Liste (Weblication-Modul "Abfallkalender") mit Einzelterminen
# pro Abfallart und Kreis, inkl. der Ausfälle an Feiertagen. Die Liste enthält nur Termine ab heute,
# ältere Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.worb.ch/de/abfallwirtschaft/abfallkalender/'

# Abfallart der Liste -> Abfallarten. Papier und Karton werden am selben Tag gesammelt.
types = {
    'Brennbarer Abfall/Sperrgut': ['waste', 'bulky_goods'],
    'Kompostierbarer Abfall': ['organic'],
    'Papier und Karton': ['paper', 'cardboard'],
    'Eisen / Metall': ['metal'],
}

# Zone der Liste -> Gebiet
areas = {
    'Kreis 1 - Worb, Wattenwil/Bangerten': 'Kreis 1 (Worb, Wattenwil, Bangerten)',
    'Kreis 2 - Rüfenacht, Dorf Enggistein, Richigen, Ried': 'Kreis 2 (Rüfenacht, Enggistein, Richigen, Ried)',
    'Kreis 3 - Landwirtschaft I': 'Kreis 3 (Landwirtschaft I)',
    'Kreis 4 - Landwirtschaft II, Hinterenggistein': 'Kreis 4 (Landwirtschaft II, Hinterenggistein)',
}

# PLZ der Gemeinde: u.a. 3076 (Worb), 3075 (Rüfenacht), 3078 (Richigen)
default_zip = '3076'


def rows_for_entries(entries):
    rows = []
    for e in entries:
        try:
            waste_types = types[e['name']]
            area = areas[e['zone']]
        except KeyError:
            log.error(f"Could not map {e['name']!r} / {e['zone']!r}")
            raise
        for waste_type in waste_types:
            rows.append({
                'region': 'worb',
                'area': area,
                'zip': default_zip,
                'col_date': e['col_date'],
                'waste_type': waste_type,
                'description': '',
            })
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'worb.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'worb.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV worb.csv from {cache_config['calendar']}...")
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

    log.info(f"Start writing worb.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in worb.py")
    sys.exit(1)
