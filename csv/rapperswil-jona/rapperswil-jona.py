#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import csv
import time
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

# Rapperswil-Jona publiziert alle Abfuhren (Kehricht, Grüngut, Karton, Papier, Metall) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlung".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Für Termine im nächsten Jahr sind die Spalten mit dem Abfallkreis leer: der Kreis (1-8) steht nur auf der
# Detailseite des Termins (/_rte/anlass/<id>). Er wird pro Termin-ID einmal geholt und in
# cache/rapperswil-jona_kreise.csv (id -> Kreis) gespeichert, damit spätere Läufe nur neue IDs abfragen.
base_url = 'https://www.rapperswil-jona.ch'
calendar_url = f'{base_url}/abfallsammlung'
kreise_cache = os.path.join(__location__, '..', '..', 'cache', 'rapperswil-jona_kreise.csv')
# Pause zwischen den Anfragen an die Detailseiten (ca. 1000 Anfragen beim ersten Lauf)
DELAY = 0.5

waste_type_map = {
    'Kehricht': 'waste',
    'Grüngut': 'organic',
    'Karton': 'cardboard',
    'Papier': 'paper',
    'Metall': 'metal',
}


def load_kreise():
    if not os.path.exists(kreise_cache):
        return {}
    with open(kreise_cache, encoding='utf-8', newline='') as f:
        return {r['id']: r['area'] for r in csv.DictReader(f)}


def save_kreise(kreise):
    with open(kreise_cache, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator='\n')
        writer.writerow(['id', 'area'])
        for entry_id, area in sorted(kreise.items(), key=lambda kv: int(kv[0])):
            writer.writerow([entry_id, area])


def kreis_from_detail(entry_id):
    """Read the Kreis of an event from its detail page, e.g. "Kreis 8"."""
    page = dl.download(f'{base_url}/_rte/anlass/{entry_id}')
    kreise = set(re.findall(r'class="icms-link-ortsplan">\s*(Kreis \d+)\s*</a>', page))
    if len(kreise) != 1:
        raise ValueError(f"Expected exactly one Kreis for event {entry_id}, found {sorted(kreise)}")
    return kreise.pop()


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'rapperswil-jona.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'rapperswil-jona.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV rapperswil-jona.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    entries = list(parse_iweb.parse_abfallsammlung(page))

    kreise = load_kreise()
    new_rows = []
    requests_made = 0
    for name, col_date, entry in entries:
        try:
            current_waste_type = waste_type_map[name]
        except KeyError:
            log.error(f"Could not map {name}")
            raise
        entry_id = str(entry['id'])
        area = entry.get('abfallkreisNameList') or ''
        if ',' in area:
            raise ValueError(f"Several Kreise for event {entry_id}: {area}")
        if area:
            kreise[entry_id] = area
        else:
            if entry_id not in kreise:
                kreise[entry_id] = kreis_from_detail(entry_id)
                requests_made += 1
                if requests_made % 100 == 0:
                    log.info(f"{requests_made} detail pages loaded")
                    save_kreise(kreise)
                time.sleep(DELAY)
            area = kreise[entry_id]
        new_rows.append({
            'region': 'rapperswil-jona',
            'area': area,
            'zip': '',
            'col_date': col_date,
            'waste_type': current_waste_type,
            'description': '',
        })
    save_kreise(kreise)
    log.info(f"{requests_made} detail pages loaded")

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing rapperswil-jona.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in rapperswil-jona.py")
    sys.exit(1)
