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

# Urtenen-Schönbühl publiziert alle Sammeltermine als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen". Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem
# Cache übernommen.
calendar_url = 'https://www.urtenen-schoenbuehl.ch/abfalldaten'

werkhof = 'Werkhof, Holzgasse 57'

# Name in der Tabelle -> (Abfallarten, Beschreibung). In der Beschreibung steht {time} für die Zeit aus der Tabelle.
waste_type_map = {
    # Sperrgut wird mit dem Kehricht gesammelt
    'Brennbarer Abfall und Sperrgut': (['waste', 'bulky_goods'], ''),
    'Kompostierbarer Abfall': (['organic'], ''),
    'Laub': (['organic'], f'Laubannahme beim {werkhof}, {{time}}'),
    # ab 2027 gemeinsame Sammlung
    'Papier/Karton': (['paper', 'cardboard'], ''),
    # 2026 gab es noch Papierabfuhrkreise
    'Altpapier West': (['paper'], 'Nur Papierabfuhrkreis West'),
    'Kunststoff': (['plastic'], f'Abgabe beim {werkhof} im Sammelsack, {{time}}'),
    'Häckselaktion': (['chipping_service'], 'Mit Voranmeldung bei der Bauverwaltung, 031 850 60 90'),
    'Altmetall': (['metal'], ''),
    'Sonderabfälle': (['special'], f'Abgabe beim {werkhof}, {{time}}'),
}

# keine passende Abfallart
ignore_entries = [
    'Elektroschrott',
]


def rows_for_entry(name, col_date, entry):
    if name in ignore_entries:
        return []
    try:
        waste_types, description = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    if '{time}' in description:
        # e.g. "27.10.2027, 14 - 16 Uhr"
        text = re.sub(r'<[^>]+>', '|', entry['_anlassDate'])
        time = re.search(r'\d{4}, ([^|]*Uhr)', text)
        if not time:
            raise ValueError(f"No time found for {name} on {col_date}")
        description = description.format(time=time[1])
    return [
        {
            'region': 'urtenen-schoenbuehl',
            'area': '',
            'zip': '3322',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'urtenen-schoenbuehl.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'urtenen-schoenbuehl.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV urtenen-schoenbuehl.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = []
    for name, col_date, entry in parse_iweb.parse_abfallsammlung(page):
        new_rows.extend(rows_for_entry(name, col_date, entry))

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing urtenen-schoenbuehl.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in urtenen-schoenbuehl.py")
    sys.exit(1)
