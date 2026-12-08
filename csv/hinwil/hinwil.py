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

# Hinwil publiziert die Sammeltermine (Grüngut, Karton, Papier, Christbaumsammlung) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht, Sperrgut und Häckseldienst sind als Regeln in der Config.
#
# Hinwil teilt jede Abfallart anders ein. Die Gebiete heissen wie im Abfallplan:
# `dorf`, `berg`, `aussenrum` und `industrie` (Karton-Kreise 1-4), Grüngut gibt es für Dorf und Berg
# (Berg inkl. Industrie). Wer z.B. in Erlosen wohnt, wählt `aussenrum` (Karton) und `dorf` (Grüngut).
calendar_url = 'https://www.hinwil.ch/abfalldaten'

# Name in der Tabelle -> (Abfallart, [Gebiete])
waste_type_map = {
    'Kartonabfuhr Kreis Hinwil Dorf': ('cardboard', ['dorf']),
    'Kartonabfuhr Kreis Berg': ('cardboard', ['berg']),
    'Kartonabfuhr Kreis Aussenrum': ('cardboard', ['aussenrum']),
    'Kartonabfuhr Kreis Industrie': ('cardboard', ['industrie']),
    'Grüngut Kreis Dorf': ('organic', ['dorf']),
    'Grüngut Kreis Berg': ('organic', ['berg', 'industrie']),
}

# Papiersammlung: ohne Kreis für die ganze Gemeinde, sonst nach den Ortsteilen in `abfallkreisNameList`
paper_areas = {
    '': [''],
    'Wernetshausen, Girenbad, Ringwil': ['berg'],
    'übriges Gemeindegebiet und Unterbach': ['dorf', 'aussenrum', 'industrie'],
}

# Christbaumsammlung mit der Grüngutabfuhr, nach Grüngut-Kreis
christmas_tree_areas = {
    'Hinwil Dorf inkl. Erlosen, Bossikon': ['dorf'],
    'Berg inkl. Wernetshausen, Hadlikon, Betzholz, Industrie': ['berg', 'industrie'],
}


def rows_for_entry(name, col_date, entry):
    kreis = entry.get('abfallkreisNameList') or ''
    description = ''
    if name == 'Papiersammlung':
        waste_type = 'paper'
        areas = paper_areas[kreis]
        if kreis:
            description = kreis
    elif name == 'Christbaumsammlung':
        waste_type = 'organic'
        areas = christmas_tree_areas[kreis]
        description = 'Christbäume'
    else:
        try:
            waste_type, areas = waste_type_map[name]
        except KeyError:
            log.error(f"Could not map {name}")
            raise
    return [
        {
            'region': 'hinwil',
            'area': area,
            'zip': '8340',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for area in areas
    ]


def merge_christmas_trees(rows):
    """
    The Christbaumsammlung takes place with the Grüngutabfuhr: mark the Grüngut entry of that day
    instead of adding a second entry.
    """
    organic = {(r['area'], r['col_date']): r for r in rows if r['waste_type'] == 'organic' and not r['description']}
    result = []
    for r in rows:
        if r['waste_type'] == 'organic' and r['description'] == 'Christbäume':
            match = organic.get((r['area'], r['col_date']))
            if match:
                match['description'] = 'mit Christbaumsammlung'
                continue
        result.append(r)
    return result


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'hinwil.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'hinwil.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV hinwil.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = merge_christmas_trees([
        row
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date, entry)
    ])

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing hinwil.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in hinwil.py")
    sys.exit(1)
