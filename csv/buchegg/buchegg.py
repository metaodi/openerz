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

# Buchegg publiziert die Sammeltermine als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Sammeltage".
# Die Titel nennen die Dörfer der Tour, z.B. "Grüngutabfuhr Hessigkofen, Mühledorf, Tscheppach". Kehricht und
# Grüngut sind unterschiedlich aufgeteilt, deshalb ist das Gebiet (`area`) das Dorf.
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
calendar_url = 'https://www.buchegg-so.ch/abfalldaten'

waste_type_map = {
    'Kehrichtabfuhr': 'waste',
    'Grüngutabfuhr': 'organic',
}

villages = {
    'Aetigkofen': '4583',
    'Aetingen': '4587',
    'Bibern': '4578',
    'Brittern': '4588',
    'Brügglen': '4582',
    'Gossliwil': '4579',
    'Hessigkofen': '4577',
    'Küttigkofen': '4581',
    'Kyburg-Buchegg': '4586',
    'Lüterswil-Gächliwil': '4584',
    'Mühledorf': '4583',
    'Tscheppach': '4576',
}


def rows_for_entry(name, col_date):
    m = re.match(r'(?P<type>\S+)\s+(?P<villages>.+)$', name)
    if not m or m['type'] not in waste_type_map:
        raise ValueError(f"Could not map {name}")
    for village in (v.strip() for v in m['villages'].split(',')):
        yield {
            'region': 'buchegg',
            'area': village,
            'zip': villages[village],
            'col_date': col_date,
            'waste_type': waste_type_map[m['type']],
            'description': '',
        }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'buchegg.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'buchegg.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV buchegg.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date)
    ]

    # every village needs collections of each waste type
    found = {(r['area'], r['waste_type']) for r in new_rows}
    missing = [(v, t) for v in villages for t in waste_type_map.values() if (v, t) not in found]
    if missing:
        raise ValueError(f"Villages without collections: {missing}")

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)
    rows = sorted(rows, key=lambda r: (r['col_date'], r['area'], r['waste_type']))

    log.info("Start writing buchegg.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in buchegg.py")
    sys.exit(1)
