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

# Olten publiziert alle Sammeltermine als Tabelle (JSON im Attribut `data-entities`) auf der Seite
# "Abfallsammlungen", aufgeteilt in die Kreise Linke und Rechte Aareseite (Spalte abfallkreisNameList).
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.olten.ch/abfalldaten'

areas = ['Linke Aareseite', 'Rechte Aareseite']

# Der Name besteht aus der Abfallart und dem Kreis (z.B. "Kartonsammlung/linke Aareseite").
# Kehricht und Sperrgut werden zusammen abgeholt.
waste_type_map = {
    'Kehricht/Sperrgut': ['waste', 'bulky_goods'],
    'Altpapiersammlung': ['paper'],
    'Kartonsammlung': ['cardboard'],
    'Grünabfälle': ['organic'],
    'Häckseln': ['chipping_service'],
    'Altmetall': ['metal'],
    'Weihnachtsbaum-Abfuhr': ['organic'],
    'Kunststoffe': ['plastic'],
}

# Abfallarten ohne Entsprechung in OpenERZ
ignored = []


def rows_for_entry(name, col_date, entry):
    # the area is part of the name, e.g. "Kartonsammlung/linke Aareseite" or "Altmetall/linke und rechte Aareseite"
    art = re.split(r'[/ ](?:linke|rechte)\b', name)[0].strip()
    art = re.sub(r'/rechte Stadtseite$', '', art)
    if art in ignored:
        return []
    try:
        waste_types = waste_type_map[art]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    description = 'Christbäume' if art == 'Weihnachtsbaum-Abfuhr' else ''
    entry_areas = [a.strip() for a in (entry.get('abfallkreisNameList') or '').split(',') if a.strip()] or areas
    for a in entry_areas:
        if a not in areas:
            raise ValueError(f"Unknown area {a} in {name}")
    return [
        {
            'region': 'olten',
            'area': area,
            'zip': '4600',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for area in entry_areas
        for waste_type in waste_types
    ]


def merge_christmas_trees(rows):
    """
    The Christbaum-Abfuhr takes place on a Grünabfälle day: mark that entry instead of adding a second one.
    """
    green = {(r['area'], r['col_date']): r for r in rows if r['waste_type'] == 'organic' and not r['description']}
    result = []
    for r in rows:
        if r['description'] == 'Christbäume':
            match = green.get((r['area'], r['col_date']))
            if match:
                match['description'] = 'mit Christbaumsammlung'
                continue
        result.append(r)
    return result


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'olten.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'olten.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV olten.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = []
    for name, col_date, entry in parse_iweb.parse_abfallsammlung(page):
        new_rows.extend(rows_for_entry(name, col_date, entry))
    new_rows = merge_christmas_trees(new_rows)

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing olten.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in olten.py")
    sys.exit(1)
