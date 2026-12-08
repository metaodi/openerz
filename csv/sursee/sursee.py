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

# Sursee publiziert alle Sammeltermine als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen" (/abfallsammlung, nicht /abfalldaten).
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Ab 2027 gibt es beim Kehricht zwei Zeilen im Wechsel: "Kehrichtabfuhr" (nur Stadt) und
# "Kehrichtabfuhr + Aussentour" (Stadt und Aussentour), die Stadt wird also jede Woche bedient,
# die Aussentour alle zwei Wochen. Welche Strassen zur Aussentour gehören, ist nicht publiziert.
# Verschobene Termine heissen z.B. "Kehrichtabfuhr anstelle von 27.05.".
calendar_url = 'https://www.sursee.ch/abfallsammlung'

# Gebiete klein geschrieben wie in den Regeln (parse_config schreibt sie klein)
AREA_CITY = 'stadt'
AREA_OUTSIDE = 'aussentour'

# Kleines Sperrgut wird zusammen mit dem Hauskehricht abgeholt (Entsorgungskalender Sursee 2026)
waste_type_map = {
    'Kehrichtabfuhr': ['waste', 'bulky_goods'],
    'Kehrichtabfuhr + Aussentour': ['waste', 'bulky_goods'],
    'Grünabfuhr': ['organic'],
    'Abfuhr der Christbäume (ohne Grünabfuhr)': ['organic'],
    'Häckseldienst': ['chipping_service'],
    # seit 2026 sammeln die Jugendvereine Papier und Karton gemeinsam
    'Papier- und Kartonsammlung': ['paper', 'cardboard'],
    'Papiersammlung': ['paper', 'cardboard'],
}

# Kehricht kommt im Dezember 2026 aus einer Regel in der Config und ab 2027 aus der Tabelle
source_types = ('waste', 'bulky_goods')


def rows_for_entry(name, col_date):
    art = re.sub(r' anstelle von [\d.]+$', '', name)
    try:
        waste_types = waste_type_map[art]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    if art == 'Kehrichtabfuhr':
        areas = [AREA_CITY]
    elif art == 'Kehrichtabfuhr + Aussentour':
        areas = [AREA_CITY, AREA_OUTSIDE]
    else:
        areas = ['']
    description = 'Christbäume' if art.startswith('Abfuhr der Christbäume') else ''
    return [
        {
            'region': 'sursee',
            'area': area,
            'zip': '6210',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for area in areas
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'sursee.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'sursee.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV sursee.csv from {cache_config['calendar']}...")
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

    log.info("Start writing sursee.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in sursee.py")
    sys.exit(1)
