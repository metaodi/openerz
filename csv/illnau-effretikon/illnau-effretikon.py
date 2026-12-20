#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import html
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

# Illnau-Effretikon publiziert die Sammeltermine (Karton, Altpapier, Sonderabfallmobil) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Sammelkreise und Abfuhrtage".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht, Sperrgut und Grüngut (pro Kreis) sind als Regeln in der Config.
calendar_url = 'https://www.ilef.ch/abfalldaten'

waste_type_map = {
    'Kartonsammlung': 'cardboard',
    'Altpapier': 'paper',
    'Sonderabfallmobil': 'special',
}

# Einträge in der Tabelle, die nicht übernommen werden:
# Kehricht/Sperrgut und Gartenabraum stehen als Regeln (pro Kreis) in der Config.
ignored_prefixes = (
    'Kehricht- und Sperrgutabfuhr',
    'Gartenabraumabfuhr',
    'Kompostabgabetag',
    'Bring- und Holtag',
    'Clean-Up-Day',
)


def special_description(entry):
    """
    Place and time of the special waste collection, e.g. "Märtplatz, Effretikon, 08:00-11:30".
    """
    place = entry.get('abfallkreisNameList', '').strip()
    text = html.unescape(re.sub(r'<[^>]+>', ' ', entry.get('_anlassDate', '')))
    m = re.search(r'(\d{1,2})\.(\d{2}) - (\d{1,2})\.(\d{2}) Uhr', text)
    if m:
        return f"{place}, {int(m[1]):02d}:{m[2]}-{int(m[3]):02d}:{m[4]}"
    return place


def row_for_entry(name, col_date, entry):
    try:
        waste_type = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return {
        'region': 'illnau-effretikon',
        'area': '',
        'zip': '',
        'col_date': col_date,
        'waste_type': waste_type,
        'description': special_description(entry) if waste_type == 'special' else '',
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'illnau-effretikon.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'illnau-effretikon.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV illnau-effretikon.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row_for_entry(name, col_date, entry)
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
        if not name.startswith(ignored_prefixes)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing illnau-effretikon.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in illnau-effretikon.py")
    sys.exit(1)
