#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import html
import logging
from datetime import date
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

# Neftenbach publiziert die Grüngut-Bringsammlungen (Samstag, ab April auch Mittwoch) und die Sonderabfallmobile
# (auch die der Nachbargemeinden) als Tabelle (JSON im Attribut `data-entities`) auf der Seite "Abfallsammlungen".
# Die Tabelle enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Kehricht/Sperrgut (jeden Freitag) sind als Regel in der Config.
base_url = 'https://www.neftenbach.ch'
calendar_url = f'{base_url}/abfalldaten'

# Grüngut und Sonderabfall kommen nur aus der Tabelle, Kehricht und Sperrgut nur aus der Regel in der Config
source_types = ('organic', 'special')


def special_location(entry_id):
    """
    Read place and time of a special waste collection from the detail page of the event,
    e.g. "Hauptsammelstelle Teggenberg (beim Forstgebäude), Teggenbergstrasse 11, 08:00-11:30 Uhr".
    The page lists the place, the street, the zip code and town, then the date with the time.
    """
    try:
        page = dl.download(f'{base_url}/abfalldaten/{entry_id}')
    except Exception:
        log.warning(f"Could not load details of event {entry_id}")
        return ''
    text = re.sub(r'<script.*?</script>|<style.*?</style>', '', page, flags=re.S)
    lines = [line.strip() for line in html.unescape(re.sub(r'<[^>]+>', '\n', text)).split('\n') if line.strip()]
    for i, line in enumerate(lines):
        # "19. März 2027, 08:00- 11:30 Uhr"
        m = re.match(r'\d{1,2}\. \S+ \d{4}, (?P<time>.+)$', line)
        if m and i >= 3 and re.match(r'\d{4} ', lines[i - 1]):
            time = re.sub(r'\s+', ' ', m['time']).replace('- ', '-')
            return f"{lines[i - 3]}, {lines[i - 2]}, {time}"
    return ''


def organic_description(iso_date):
    # Samstag: Hünikon, Aesch, Tössallmend und Hauptsammelstelle; Mittwoch (ab April): nur Hauptsammelstelle
    if date.fromisoformat(iso_date).weekday() == 2:
        return 'Bringsammlung Hauptsammelstelle Teggenberg (Mittwoch ab 17.00 Uhr)'
    return 'Bringsammlung Hünikon, Aesch, Tössallmend und Hauptsammelstelle Teggenberg'


def rows_for_entry(name, col_date, entry):
    description = ''
    if name == 'Grüngutsammlung':
        waste_type = 'organic'
        description = organic_description(col_date)
    elif name == 'Sonderabfallmobil Neftenbach':
        waste_type = 'special'
        description = special_location(entry['id'])
    elif name.startswith('Sonderabfallmobil '):
        # Sonderabfallmobil in den Nachbargemeinden
        return []
    else:
        log.error(f"Could not map {name}")
        raise ValueError(f"Could not map {name}")
    return [
        {
            'region': 'neftenbach',
            'area': '',
            'zip': '8413',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': description,
        }
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'neftenbach.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'neftenbach.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV neftenbach.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, entry in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date, entry)
    ]

    # the table only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows, source_types=source_types)

    log.info("Start writing neftenbach.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in neftenbach.py")
    sys.exit(1)
