#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import html
import logging
from datetime import datetime
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config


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

# Zuchwil (Weblication CMS) listet die Sammeltermine (Grünabfuhr, Papier, Karton, Häckseldienst, Sonderabfall)
# als Liste auf der Seite "Abfallkalender", pro Eintrag Datum, Abfallart und Zone, z.B.
#   <li class='  indexLI'><img .../>06.01.2027<br/><b>Grünabfuhr</b>  - Gesamtes Gemeindegebiet ...</li>
# Die Liste enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die Kehrichtabfuhr steht nicht in der Liste, sie kommt aus den Regeln der Config.
calendar_url = 'https://www.zuchwil.ch/de/abfallwirtschaft/abfallkalender/'

waste_type_map = {
    'Grünabfuhr': [('organic', '')],
    'Papier': [('paper', '')],
    'Karton': [('cardboard', '')],
    # nur auf Voranmeldung bei der Firma Reusser, das Häckselgut wird nicht mitgenommen
    'Häckseldienst': [('chipping_service', 'nur auf Voranmeldung')],
    # Sonderabfall und Elektroschrott beim Gemeindehaus
    'Sonderabfall': [('special', 'Gemeindehaus, Hauptstrasse 65')],
}

# alle Termine gelten bisher für das ganze Gemeindegebiet
zones = {'Gesamtes Gemeindegebiet'}

entry_re = re.compile(
    r"<li class='\s*indexLI'>.*?(\d{2}\.\d{2}\.\d{4})<br\s*/?>\s*<b>([^<]+)</b>\s*-\s*([^<]+?)\s*<",
    re.S,
)


def parse_entries(page):
    entries = entry_re.findall(page)
    if not entries:
        raise ValueError(f"No entries found on {calendar_url}")
    for date_str, name, zone in entries:
        name, zone = html.unescape(name).strip(), html.unescape(zone).strip()
        if zone not in zones:
            raise ValueError(f"Unknown zone {zone!r} for {name} on {date_str}")
        col_date = datetime.strptime(date_str, '%d.%m.%Y').date().isoformat()
        yield name, col_date


def rows_for_entry(name, col_date):
    try:
        waste_types = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'zuchwil',
            'area': '',
            'zip': '4528',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type, description in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'zuchwil.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'zuchwil.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV zuchwil.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = []
    for name, col_date in parse_entries(page):
        new_rows.extend(rows_for_entry(name, col_date))

    # the list only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing zuchwil.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in zuchwil.py")
    sys.exit(1)
