#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import html
import logging
from openerzpy.download import download as dl
from openerzpy.file import csv_file, cache
from openerzpy.parse import parse_config, parse_iweb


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

# Bonstetten publiziert Grüngut, Christbäume, Papier, Karton und Sonderabfall als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die Kehrichtabfuhr steht nicht in der Tabelle und ist als Regel in der Config.
base_url = 'https://www.bonstetten.ch'
calendar_url = f'{base_url}/abfalldaten'

waste_type_map = {
    'Grüngut (Biogene Abfälle)': 'organic',
    'Grüngut-Sammlung': 'organic',
    'Christbaum-Abfuhr': 'organic',
    'Altpapier': 'paper',
    'Altpapiersammlung': 'paper',
    'Karton': 'cardboard',
    'Kartonsammlung': 'cardboard',
    'Sonderabfall-Mobil': 'special',
}

# Einträge in der Tabelle, die keine Abfuhr sind
ignored_entries = [
    'Bring- und Holtag',
]


def special_location(entry_id):
    """
    Read place and time of a special waste collection from the detail page of the event,
    e.g. "Beim Sportzentrum Schachen, 8.00 Uhr - 11.30 Uhr".
    """
    try:
        page = dl.download(f'{base_url}/_rte/anlass/{entry_id}')
    except Exception:
        log.warning(f"Could not load details of event {entry_id}")
        return ''
    text = re.sub(r'<script.*?</script>|<style.*?</style>', '', page, flags=re.S)
    lines = [line.strip() for line in html.unescape(re.sub(r'<[^>]+>', '\n', text)).split('\n') if line.strip()]
    for i, line in enumerate(lines):
        # the lines before the date ("25. Mai 2027, 8.00 Uhr - 11.30 Uhr") are place and "8906 Bonstetten"
        m = re.match(r'\d{1,2}\. \S+ \d{4}, (.+ Uhr)$', line)
        if m and i >= 2:
            return f'{lines[i - 2]}, {m[1]}'
    log.warning(f"No time and place found for event {entry_id}")
    return ''


def row_for_entry(name, col_date, entry):
    name = name.removeprefix('Abfallsammlung: ')
    try:
        current_waste_type = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    description = ''
    if name == 'Christbaum-Abfuhr':
        description = 'Christbäume'
    elif current_waste_type == 'special':
        description = special_location(entry['id'])
    return {
        'region': 'bonstetten',
        'area': '',
        'zip': '8906',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'bonstetten.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'bonstetten.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV bonstetten.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row_for_entry(name, col_date, entry)
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
        if name not in ignored_entries
    ]

    # Christmas trees are collected together with the green waste: one entry per date
    christmas_trees = {r['col_date'] for r in new_rows if r['description'] == 'Christbäume'}
    green_waste = {r['col_date'] for r in new_rows if r['waste_type'] == 'organic' and not r['description']}
    new_rows = [
        r for r in new_rows
        if not (r['description'] == 'Christbäume' and r['col_date'] in green_waste)
    ]
    for r in new_rows:
        if r['waste_type'] == 'organic' and not r['description'] and r['col_date'] in christmas_trees:
            r['description'] = 'Grüngut und Christbäume'

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing bonstetten.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in bonstetten.py")
    sys.exit(1)
