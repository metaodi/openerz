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

# Rickenbach ZH publiziert alle Sammeltermine im Abfallkalender auf der Website (CMS Weblication).
# Die Liste enthält nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
# Jeder Eintrag hat die Form
# <span class="listEntryDate">14.12.2026</span><br/><h3>Kehricht</h3>
# (je nach Aufruf mit einfachen oder doppelten Anführungszeichen).
calendar_url = 'https://www.rickenbach-zh.ch/de/abfallwirtschaft/abfallkalender/'

# Sperrgut wird mit dem Kehricht abgeholt, Papier und Karton am selben Tag (getrennt gebündelt)
waste_type_map = {
    'Kehricht': ['waste', 'bulky_goods'],
    'Grüngut': ['organic'],
    'Papier und Karton': ['paper', 'cardboard'],
    'Häcksel': ['chipping_service'],
    'Sonderabfälle': ['special'],
}

entry_re = re.compile(
    r'class=["\']listEntryDate["\']>\s*(\d{2})\.(\d{2})\.(\d{4})\s*</span>\s*(?:<br\s*/?>)?\s*<h3>([^<]*)</h3>'
)


def parse_entries(page):
    entries = [
        (f"{y}-{m}-{d}", re.sub(r'\s+', ' ', html.unescape(name)).strip())
        for d, m, y, name in entry_re.findall(page)
    ]
    if not entries:
        raise ValueError(f"No entries (listEntryDate) found on {calendar_url}")
    return entries


def rows_for_entry(col_date, name):
    try:
        waste_types = waste_type_map[name]
    except KeyError:
        log.error(f"Could not map {name}")
        raise
    return [
        {
            'region': 'rickenbach-zh',
            'area': '',
            'zip': '8545',
            'col_date': col_date,
            'waste_type': waste_type,
            'description': '',
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'rickenbach-zh.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'rickenbach-zh.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV rickenbach-zh.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for col_date, name in parse_entries(page)
        for row in rows_for_entry(col_date, name)
    ]

    # the list only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info("Start writing rickenbach-zh.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in rickenbach-zh.py")
    sys.exit(1)
