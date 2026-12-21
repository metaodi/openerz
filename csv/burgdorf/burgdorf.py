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

# Burgdorf publiziert den Abfallkalender als HTML-Liste (Weblication-Modul "Abfallkalender") mit Einzelterminen
# pro Abfallart und Route (Kreis A/B). Die Liste enthält nur Termine ab heute, ältere Termine werden aus dem
# Cache übernommen. Es gibt keinen ICS-Feed für die ganze Liste (nur pro Termin).
# Welche Strasse zu welchem Kreis gehört, steht nur im Routenplan (Grafik).
calendar_url = 'https://www.burgdorf.ch/de/abfallwirtschaft/abfallkalender/?navid=985535985535'

# Kleinsperrgut wird mit dem Kehricht abgeholt.
waste_type_map = {
    'Hauskehricht und Kleinsperrgut': 'waste',
    'Grüngut': 'organic',
    'Karton': 'cardboard',
    'Papier': 'paper',
    'Häckseldienst': 'chipping_service',
}

entry_re = re.compile(
    r"indexLI'>.*?(?P<date>\d{2}\.\d{2}\.\d{4})<br/><b>(?P<name>[^<]+)</b>\s*-\s*Route (?P<area>[^<]+?)<",
    re.S,
)


def parse_entries(page):
    rows = []
    for m in entry_re.finditer(page):
        name = html.unescape(m['name']).strip()
        try:
            waste_type = waste_type_map[name]
        except KeyError:
            log.error(f"Could not map {name}")
            raise
        d, mo, y = m['date'].split('.')
        rows.append({
            'region': 'burgdorf',
            'area': html.unescape(m['area']).strip(),
            'zip': '3400',
            'col_date': f"{y}-{mo}-{d}",
            'waste_type': waste_type,
            'description': '',
        })
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'burgdorf.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'burgdorf.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV burgdorf.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = parse_entries(page)
    if not new_rows:
        raise ValueError("No entries found on the page")

    # the list only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing burgdorf.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in burgdorf.py")
    sys.exit(1)
