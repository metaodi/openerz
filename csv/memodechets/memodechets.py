#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import time
import logging
from datetime import datetime
from urllib.parse import quote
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

# MEMODéchets (https://www.memodechets.ch, Fondation Arc Jurassien Déchets / UDITIS) ist die Abfall-App der
# Gemeinden in den Kantonen Neuchâtel, Jura, Freiburg, Waadt und im Berner Jura (Liste: /FR/Cities.json).
# Pro Gemeinde gibt es Zonen (Seite /MemoDechets/<Gemeinde>-<Zone>), pro Zone eine Tournée-ID.
# Die ID steht auf der Zonen-Seite im Logo (/Main/Logo/<id>), die Zonen einer Gemeinde stehen in der Strassenliste
# (/Main/Streets?lang=FR&commune=<Gemeinde>, jede Adresse verweist auf ihre Zonen-Seite).
# Die Termine einer Zone kommen als FullCalendar-Events (JSON) von /Main/Tournees/<id>, ohne start/end gibt es
# einen Fehler 500. Feiertage sind Ganztages-Events mit TypeDechetId 0 und werden ignoriert.
BASE_URL = 'https://www.memodechets.ch'
STREETS_URL = BASE_URL + '/Main/Streets?lang=FR&commune={commune}'
ZONE_URL = BASE_URL + '/MemoDechets/{slug}'
TOURNEES_URL = BASE_URL + '/Main/Tournees/{id}?__Language__=FR&start={start}&end={end}'

# Pause zwischen zwei Anfragen
PAUSE = 0.5

# region: Gemeinde (so wie in der URL, commune=...) und PLZ
# Um eine weitere MEMODéchets-Gemeinde aufzunehmen, genügt ein Eintrag hier plus die Config der Region.
municipalities = {
    'la-chaux-de-fonds': {
        'commune': 'La-Chaux-de-Fonds',
        'zip': '2300',
    },
}

# TypeDechetId -> waste_type, 0 sind Feiertage
waste_type_map = {
    36: 'organic',  # Déchets compostables ménagers
    26: 'paper',  # Papier
    12: 'cardboard',  # Carton propre
}


def zone_slugs(commune):
    """Return the slugs of all zones of a commune (e.g. La-Chaux-de-Fonds-Zone-A) from its street list."""
    streets = dl.jsondownload(STREETS_URL.format(commune=quote(commune)))
    slugs = sorted({s['Url'].rsplit('/', 1)[-1] for s in streets})
    if not slugs:
        raise ValueError(f"No zones found for {commune}")
    return slugs


def zone_id(slug):
    html = dl.download(ZONE_URL.format(slug=quote(slug)))
    ids = set(re.findall(r'/Main/Logo/(\d+)', html))
    if len(ids) != 1:
        raise ValueError(f"Cannot find the tour id of {slug}: {ids}")
    return ids.pop()


def area_name(commune, slug):
    # La-Chaux-de-Fonds-Zone-A -> Zone A, La-Chaux-de-Fonds-Cabanons-des-environs -> Cabanons des environs
    return slug[len(commune):].strip('-').replace('-', ' ')


def rows_for_zone(region, muni, slug, start, end):
    tour_id = zone_id(slug)
    time.sleep(PAUSE)
    url = TOURNEES_URL.format(id=tour_id, start=start, end=end)
    log.info(f"Download URL: {url}")
    events = dl.jsondownload(url)
    rows = []
    unknown = set()
    for event in events:
        type_id = event.get('TypeDechetId')
        if type_id == 0:
            continue
        waste_type = waste_type_map.get(type_id)
        if not waste_type:
            unknown.add((type_id, event.get('title')))
            continue
        # start ist ein UTC-Zeitpunkt (z.B. 2027-01-20 07:00:00Z), der Tag bleibt derselbe
        col_date = datetime.strptime(event['start'][:10], '%Y-%m-%d').date()
        rows.append({
            'region': region,
            'area': area_name(muni['commune'], slug),
            'zip': muni['zip'],
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': '',
        })
    for type_id, title in sorted(unknown, key=str):
        log.warning(f"{slug}: unknown waste type {type_id} ({title}) ignored")
    if not rows:
        log.warning(f"No events found in {url}")
    return rows


def generate_muni_csv(region, muni):
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{region}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, '..', region, f'{region}.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV {region}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        return

    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    rows = []
    for slug in zone_slugs(muni['commune']):
        rows.extend(rows_for_zone(region, muni, slug, start, end))
        time.sleep(PAUSE)
    if not rows:
        raise ValueError(f"No events found for {region}")

    log.info(f"Start writing {region}.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)


# a failing region does not stop the others
failed = []
for region, muni in municipalities.items():
    try:
        generate_muni_csv(region, muni)
    except Exception:
        log.exception(f"Error in memodechets.py for {region}")
        failed.append(region)

if failed:
    log.error(f"Failed regions: {', '.join(failed)}")
    sys.exit(1)
