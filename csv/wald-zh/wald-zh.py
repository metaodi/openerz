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

# Wald ZH publiziert die Sammeltermine (Papier, Karton, Christbäume, Häckseldienst, Sonderabfall) als Tabelle
# (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht, Sperrgut und Grüngut (Kreis I und II) sind als Regeln in der Config.
# Die Christbaumabfuhr ist Grüngut aus der Tabelle, deshalb steht `organic` in `source_types`.
base_url = 'https://www.wald-zh.ch'
calendar_url = f'{base_url}/abfalldaten'

waste_type_map = {
    'Papiersammlung': 'paper',
    'Kartonsammlung': 'cardboard',
    'Christbäume Einmalabfuhr': 'organic',
    'Häckseldienst': 'chipping_service',
    'Sonderabfallsammlung': 'special',
}

# Einträge in der Tabelle, die keine Abfuhr sind
ignored_entries = [
    'Bring- und Holtag',
]

source_types = {'organic'}


def special_location(entry_id):
    """
    Read place and time of a special waste collection from the detail page of the event,
    e.g. "Viehprämierungsplatz, Laupenstrasse 75, 08:00-11:30".
    The page lists the place, the street, the zip code and town, then the date with the time.
    """
    try:
        page = dl.download(f'{base_url}/_rte/anlass/{entry_id}')
    except Exception:
        log.warning(f"Could not load details of event {entry_id}")
        return ''
    text = re.sub(r'<script.*?</script>|<style.*?</style>', '', page, flags=re.S)
    lines = [
        re.sub(r'\s+', ' ', line).strip()
        for line in html.unescape(re.sub(r'<[^>]+>', '\n', text)).split('\n')
        if line.strip()
    ]
    for i, line in enumerate(lines):
        # "17. März 2027, 08:00-11:30"
        m = re.match(r'\d{1,2}\. \S+ \d{4}, (?P<time>.+)$', line)
        if m and i >= 3 and re.match(r'\d{4} ', lines[i - 1]):
            return f"{lines[i - 3]}, {lines[i - 2]}, {m['time']}"
    return ''


def row_for_entry(name, col_date, entry):
    try:
        waste_type = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    description = ''
    if waste_type == 'organic':
        description = 'Christbäume'
    elif waste_type == 'special':
        description = special_location(entry.get('id'))
    return {
        'region': 'wald-zh',
        'area': '',
        'zip': '8636',
        'col_date': col_date,
        'waste_type': waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'wald-zh.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'wald-zh.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV wald-zh.csv from {cache_config['calendar']}...")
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
    rows = cache.merge_with_cache(config, new_rows, source_types=source_types)

    log.info("Start writing wald-zh.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in wald-zh.py")
    sys.exit(1)
