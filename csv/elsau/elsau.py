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

# Elsau publiziert die Sammeltermine (Altpapier und Karton, Häckseldienst, Sonderabfall und die Ersatzdaten
# der Kehrichtsammlung an Feiertagen) als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Abfallkalender".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht/Sperrgut (Freitag, an Feiertagen am nächsten Werktag) und Grüngut sind als Regeln in der Config.
base_url = 'https://www.elsau.ch'
calendar_url = f'{base_url}/abfalldaten'

# Papier und Karton werden am selben Tag (getrennt gebündelt) gesammelt
waste_type_map = {
    'Altpapier- und Kartonsammlung': ['paper', 'cardboard'],
    'Häckseldienst': ['chipping_service'],
    'Sonderabfall': ['special'],
}

# Die Ersatzdaten der Kehrichtsammlung ("Kehrichtsammlung Weihnachten", "… Neujahr", "… Ostern")
# erzeugt die Regel in der Config (holiday_replacement: next day)
ignored_re = re.compile(r'^Kehrichtsammlung\b')


def special_location(entry_id):
    """
    Read place and time of a special waste collection from the detail page of the event,
    e.g. "Auwiesenstrasse 11, 08:00-11:30".
    The page lists the street, the zip code and town, then the date with the time.
    """
    try:
        page = dl.download(f'{base_url}/_rte/anlass/{entry_id}')
    except Exception:
        log.warning(f"Could not load details of event {entry_id}")
        return ''
    text = re.sub(r'<script.*?</script>|<style.*?</style>', '', page, flags=re.S)
    lines = [line.strip() for line in html.unescape(re.sub(r'<[^>]+>', '\n', text)).split('\n') if line.strip()]
    for i, line in enumerate(lines):
        # "12. März 2027, 08:00-11:30"
        m = re.match(r'\d{1,2}\. \S+ \d{4}, (?P<time>.+)$', line)
        if m and i >= 2 and re.match(r'\d{4} ', lines[i - 1]):
            return f"{lines[i - 2]}, {m['time']}"
    return ''


def rows_for_entry(name, col_date, entry):
    description = ''
    try:
        waste_types = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    if 'special' in waste_types:
        description = special_location(entry['id'])
    return [
        {
            'region': 'elsau',
            'area': '',
            'zip': '8352',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'elsau.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'elsau.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV elsau.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
        if not ignored_re.match(name)
        for row in rows_for_entry(name, col_date, entry)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing elsau.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in elsau.py")
    sys.exit(1)
