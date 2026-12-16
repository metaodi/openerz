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

# Oberkirch publiziert die Sammeltermine als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen" (/abfalldaten).
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Der Kehricht im Dorf und in Haselwart fehlt in der Tabelle, er kommt aus Regeln in der Config.
# Grüngut, Christbäume sowie Papier und Karton werden im Berggebiet (Aussentouren) nicht abgeholt.
# Die Giftsammlungen (in Luzern, Sempach und Sursee) und das Repair Café werden nicht übernommen.
calendar_url = 'https://www.oberkirch.ch/abfalldaten'

# Gebiete klein geschrieben wie in den Regeln (parse_config schreibt sie klein)
AREA_VILLAGE = 'dorf und münigen'
AREA_HASELWART = 'haselwart, haselmatte, breiten, campus sursee'
AREA_MOUNTAIN = 'berggebiet'
SETTLEMENT = [AREA_VILLAGE, AREA_HASELWART]

# Name in der Tabelle -> (Abfallarten, Gebiete, Beschreibung)
waste_type_map = {
    'Kehrichtentsorgung Berggebiet / Aussentouren': (['waste'], [AREA_MOUNTAIN], ''),
    'Grüngutsammlung': (['organic'], SETTLEMENT, ''),
    'Christbaumabfuhr': (['organic'], SETTLEMENT, 'Christbäume'),
    'Papier- und Kartonsammlung': (['paper', 'cardboard'], SETTLEMENT, ''),
    # mit Voranmeldung, für die ganze Gemeinde
    'Häckseldienst': (['chipping_service'], [''], ''),
}
ignored = ('Giftsammlung', 'Repair Café Region Sursee')

# Kehricht im Dorf und in Haselwart kommt aus Regeln in der Config, im Berggebiet aus der Tabelle
source_types = ('waste',)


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
            'region': 'oberkirch',
            'area': area,
            'zip': '6208',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for area in areas
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'oberkirch.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'oberkirch.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV oberkirch.csv from {cache_config['calendar']}...")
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

    log.info("Start writing oberkirch.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in oberkirch.py")
    sys.exit(1)
