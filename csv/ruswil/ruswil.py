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

# Ruswil publiziert alle Sammeltermine als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen" (/abfalldaten).
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die Gebiete folgen den Namen in der Tabelle: Kehricht und Karton für Ruswil/Sigigen/Buholz bzw.
# Werthenstein (nur der Teil der Gemeinde Ruswil), Papier pro Ortsteil, Kehricht in zwei Aussentouren.
# Ziswil hat nur eine Papiersammlung, Buholz keine; die Aussentouren nur Kehricht.
# Die Kartonabfuhr für das Gewerbe wird nicht übernommen. Grüngut wird nicht abgeholt.
calendar_url = 'https://www.ruswil.ch/abfalldaten'

# Gebiete klein geschrieben (wie parse_config sie schreibt)
RUSWIL = 'ruswil'
SIGIGEN = 'sigigen'
BUHOLZ = 'buholz'
WERTHENSTEIN = 'werthenstein'
ZISWIL = 'ziswil'
BIG_TOUR = 'grosse aussentour'
SMALL_TOUR = 'kleine aussentour'
VILLAGE = [RUSWIL, SIGIGEN, BUHOLZ]

# Die Postleitzahl 6017 gilt für alle übrigen Gebiete
zips = {SIGIGEN: '6019', WERTHENSTEIN: '6106'}

# Name in der Tabelle -> (Abfallarten, Gebiete, Beschreibung)
waste_type_map = {
    'Kehrichtabfuhr (Ruswil, Sigigen, Buholz)': (['waste'], VILLAGE, ''),
    'Kehrichtabfuhr (Werthenstein, inkl. Horüti/Höchweid)': (['waste'], [WERTHENSTEIN], ''),
    'Kehrichtabfuhr (Grosse Aussentour)': (
        ['waste'], [BIG_TOUR], 'Homberg bis Hellbühl, Windblose, Etzenerle, Wigarte'),
    'Kehrichtabfuhr (Kleine Aussentour)': (
        ['waste'], [SMALL_TOUR], 'Hauptstrasse Richtung Hellbühl, Honig, Holz, Riede'),
    'Kartonabfuhr (Ruswil, Sigigen, Buholz)': (['cardboard'], VILLAGE, ''),
    'Kartonabfuhr (Werthenstein)': (['cardboard'], [WERTHENSTEIN], ''),
    'Papiersammlung (Ruswil)': (['paper'], [RUSWIL], ''),
    'Papiersammlung (Sigigen)': (['paper'], [SIGIGEN], ''),
    'Papiersammlung (Werthenstein)': (['paper'], [WERTHENSTEIN], ''),
    'Papiersammlung (Ziswil)': (['paper'], [ZISWIL], ''),
    # gemäss Terminseite "inkl. Sigigen, Werthenstein, ohne Aussentouren"
    'Christbaumabfuhr': (['organic'], VILLAGE + [WERTHENSTEIN], 'Christbäume'),
    # an zwei Tagen, erfasst ist der erste; für die ganze Gemeinde
    'Häckseldienst': (['chipping_service'], [''], 'Nur auf Anmeldung'),
}
ignored = ('Kartonabfuhr (Gewerbe)',)


def rows_for_entry(name, col_date):
    if name in ignored:
        return []
    try:
        waste_types, areas, description = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'ruswil',
            'area': area,
            'zip': zips.get(area, '6017'),
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for area in areas
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'ruswil.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'ruswil.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV ruswil.csv from {cache_config['calendar']}...")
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
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing ruswil.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in ruswil.py")
    sys.exit(1)
