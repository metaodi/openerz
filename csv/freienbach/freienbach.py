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

# Freienbach publiziert die Sammeltermine (Grüngut, Karton, Altpapier, Häckselservice, Nachholtage der
# Kehrichtabfuhr) als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Sammeltage Entsorgung".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentliche Kehricht- und Sperrgutabfuhr (Dienstag) ist als Regel in der Config.
calendar_url = 'https://www.freienbach.ch/sammelstellenentsorgunglist'

# name -> (waste types, area, description)
waste_type_map = {
    'Grüngutsammlung': (['organic'], '', ''),
    'Kartonsammlung': (['cardboard'], '', ''),
    'Altpapiersammlung – Wilen, Bäch, Freienbach': (['paper'], 'wilen-baech-freienbach', ''),
    'Altpapiersammlung – Pfäffikon / Hurden': (['paper'], 'pfaeffikon-hurden', ''),
    'Häckselservice': (['chipping_service'], '', ''),
    # Ersatztermin, wenn der Dienstag auf einen Feiertag fällt
    'Nachholtag Kehrichtabfuhr': (['waste', 'bulky_goods'], '', 'Nachholtag'),
}

# Abfallarten, die aus der Tabelle und aus einer Regel in der Config kommen (Nachholtage der Kehrichtabfuhr)
source_types = ('waste', 'bulky_goods')


def rows_for_entry(name, col_date):
    # Bring-Hol-Tag (z.B. "Bring-Hol-Tag 2027") ist keine Sammlung
    if name.startswith('Bring-Hol-Tag'):
        return []
    try:
        waste_types, area, description = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'freienbach',
            'area': area,
            'zip': '8808',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'freienbach.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'freienbach.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV freienbach.csv from {cache_config['calendar']}...")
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

    log.info("Start writing freienbach.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in freienbach.py")
    sys.exit(1)
