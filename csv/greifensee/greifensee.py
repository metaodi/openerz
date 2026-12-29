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

# Greifensee publiziert die datierten Sammlungen (Papier, Karton, Häckseldienst, Christbäume, Schuhe und Lederwaren,
# Sonderabfall) als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Die wöchentlichen Abfuhren (Kehricht, Sperrgut, Grüngut) sind als Regeln in der Config.
base_url = 'https://www.greifensee.ch'
calendar_url = f'{base_url}/abfalldaten'

waste_type_map = {
    'Papier-Sammlung': 'paper',
    'Karton-Sammlung': 'cardboard',
    'Häckseldienst': 'chipping_service',
    # Christbäume gehören laut Gemeinde zur Abfallart Grüngut
    'Christbaumabfuhr': 'organic',
    'Sonderabfallaktion': 'special',
    'Schuh- und Lederwaren-Sammlung': 'textile',
}


def special_location(entry_id):
    """
    Read the place of a special waste collection from the detail page of the event.
    """
    try:
        page = dl.download(f'{base_url}/_rte/anlass/{entry_id}')
    except Exception:
        log.warning(f"Could not load details of event {entry_id}")
        return ''
    m = re.search(r'class="icms-link-ortsplan">(.*?)<br', page, re.S)
    return html.unescape(m[1]).strip() if m else ''


def textile_description(entry):
    """
    The shoe collection lasts several days, e.g. "11.02.2027 - 16.02.2027": the date of the event is the first day.
    """
    description = 'Schuhe und Lederwaren'
    dates = re.findall(r'(\d{2}\.\d{2}\.)\d{4}', entry['_anlassDate'])
    if len(dates) > 1:
        description += f', {dates[0]} bis {dates[1]}'
    return description


def row_for_entry(name, col_date, entry):
    try:
        current_waste_type = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    description = ''
    if name == 'Christbaumabfuhr':
        description = 'Christbäume'
    elif current_waste_type == 'textile':
        description = textile_description(entry)
    elif current_waste_type == 'special':
        description = special_location(entry['id'])
    return {
        'region': 'greifensee',
        'area': '',
        'zip': '8606',
        'col_date': col_date,
        'waste_type': current_waste_type,
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'greifensee.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'greifensee.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV greifensee.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row_for_entry(name, col_date, entry)
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    # organic waste comes from the table (Christmas trees) and from a rule in the config
    rows = cache.merge_with_cache(config, new_rows, source_types=set(waste_type_map.values()))

    log.info("Start writing greifensee.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in greifensee.py")
    sys.exit(1)
