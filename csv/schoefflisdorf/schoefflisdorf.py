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

# Schöfflisdorf publiziert die Sammeltermine (Grüngut im Winter, Papier, Karton, Sonderabfall, Häckselservice)
# als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Sammeltage".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentlichen Abfuhren (Kehricht, Sperrgut, Grüngut von März bis November) sind als Regeln in der Config.
base_url = 'https://www.schoefflisdorf.ch'
calendar_url = f'{base_url}/sammeltage'

waste_type_map = {
    'Grüngut': 'organic',
    'Grüngut (Christbäume)': 'organic',
    'Papiersammlung': 'paper',
    'Kartonsammlung': 'cardboard',
    'Sonderabfälle': 'special',
    'Häckselservice': 'chipping_service',
}

# Einträge in der Tabelle, die keine Abfuhr sind
ignored_entries = [
    'Bring- und Holtag',
    'Aktuelle Grüngutvignette nicht vergessen',
]


def special_location(entry_id):
    """
    Read the time and place of a special waste collection from the detail page of the event,
    e.g. "08:00 – 11:30 Uhr Kiesplatz Gemeindehaus Niederweningen".
    """
    try:
        page = dl.download(f'{base_url}/_rte/anlass/{entry_id}')
    except Exception:
        log.warning(f"Could not load details of event {entry_id}")
        return ''
    text = re.sub(r'<script.*?</script>|<style.*?</style>', '', page, flags=re.S)
    lines = [line.strip() for line in html.unescape(re.sub(r'<[^>]+>', '\n', text)).split('\n') if line.strip()]
    for i, line in enumerate(lines[:-1]):
        # the line after the date ("9. Feb. 2027, 8.00 Uhr - 11.30 Uhr") contains time and place
        if re.match(r'\d{1,2}\. \S+ \d{4},', line):
            return lines[i + 1]
    return ''


def row_for_entry(name, col_date, entry):
    try:
        current_waste_type = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    description = ''
    if name == 'Grüngut (Christbäume)':
        description = 'Christbäume'
    elif current_waste_type == 'special':
        description = special_location(entry['id'])
    return {
        'region': 'schoefflisdorf',
        'area': '',
        'zip': '8165',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'schoefflisdorf.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'schoefflisdorf.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV schoefflisdorf.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row_for_entry(name, col_date, entry)
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
        if name not in ignored_entries
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    # organic waste comes from the table (winter) and from a rule in the config (summer)
    rows = cache.merge_with_cache(config, new_rows, source_types=set(waste_type_map.values()))

    log.info("Start writing schoefflisdorf.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in schoefflisdorf.py")
    sys.exit(1)
