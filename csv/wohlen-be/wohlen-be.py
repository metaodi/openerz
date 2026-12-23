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

# Wohlen bei Bern publiziert den Abfallkalender als HTML-Liste (Weblication-Modul "Abfallkalender") mit
# Einzelterminen pro Abfallart und Zone, inkl. der Verschiebungen an Feiertagen. Die Liste enthält nur Termine ab heute,
# ältere Termine werden aus dem Cache übernommen. Anders als bei Münsingen steht das Datum in einem
# <span class='kalenderwoche'>, deshalb hat das Skript einen eigenen Parser.
calendar_url = 'https://www.wohlen-be.ch/de/abfallwirtschaft/abfallkalender/'

entry_re = re.compile(
    r"<li class='\s*indexLI'>.*?<span class='kalenderwoche'>(?P<date>\d{2}\.\d{2}\.\d{4})</span><br\s*/?>"
    r"<b><a[^>]*>(?P<name>[^<]+)</a></b>\s*-\s*(?P<zone>[^<]*?)\s*<div",
    re.S,
)

# Die Zonen der Liste gelten je Abfallart für verschiedene Ortsteile (Tabelle «Zonen Erläuterung» auf der Seite).
# Als Gebiet wird deshalb der Ortsteil verwendet.
HK, HOFEN, VD, WOHLEN, MT = 'Hinterkappelen', 'Hofen', 'Vorderdettigen', 'Wohlen', 'Mühletal'
MZ, IB, WR = 'Murzelen', 'Innerberg', 'Wölflisried'
WEST = ['Illiswil', 'Möriswil', 'Oberdettigen', 'Salvisberg', 'Säriswil', 'Steinisweg', 'Uettligen', 'Wickacker']

# Zone 9 sind nur einzelne Adressen mit Grüngutabfuhr am Donnerstag, Zone 10 ist die übrige Gemeinde (Montag)
ZONE_9 = 'Grüngut Zone 9'
ZONE_9_ADDRESSES = ('Aussermühletal 20, Eymattweg 10/26, Mühlebergstrasse 102/104/106/141, Oberdettigenstrasse 50, '
                    'Vorderdettigen 2/4 und Wickackerrain 5')

zones = {
    'Zone 01': [HK],
    'Zone 02': [HOFEN],
    'Zone 03': [VD],
    'Zone 04': WEST + [IB, MZ, WOHLEN, MT],
    'Zone 05': [HK, HOFEN, VD, WOHLEN],
    'Zone 06': WEST + [IB, MZ, MT, WR],
    'Zone 07': [HK, MZ, IB, WR],
    'Zone 08': WEST + [HOFEN, VD, WOHLEN, MT],
    'Zone 09': [ZONE_9],
    'Zone 10': [''],
    'Zone 12': [WR],
}

# Abfallart der Liste -> (Abfallarten, Beschreibung). Papier und Karton werden am selben Tag gesammelt.
types = {
    'Hauskehricht': (['waste'], ''),
    'Sperrgut': (['bulky_goods'], 'Brennbares Sperrgut (zwei Gebührenmarken pro Stück)'),
    'Grüngut (biologische Abfälle)': (['organic'], ''),
    'Weihnachtsbaum': (['organic'], 'Weihnachtsbäume'),
    'Papier & Karton': (['paper', 'cardboard'], ''),
    'Metalle': (['metal'], ''),
}

# PLZ der Gemeindeverwaltung in Wohlen
default_zip = '3033'


def parse_entries(page):
    entries = []
    for m in entry_re.finditer(page):
        d, mo, y = m['date'].split('.')
        entries.append({
            'col_date': f"{y}-{mo}-{d}",
            'name': html.unescape(m['name']).strip(),
            'zone': html.unescape(m['zone']).strip(),
        })
    total = page.count("indexLI'>")
    if len(entries) != total:
        raise ValueError(f"Could only parse {len(entries)} of {total} entries")
    return entries


def rows_for_entries(entries):
    rows = []
    for e in entries:
        try:
            waste_types, description = types[e['name']]
            areas = zones[e['zone']]
        except KeyError:
            log.error(f"Could not map {e['name']!r} / {e['zone']!r}")
            raise
        if e['name'] == 'Grüngut (biologische Abfälle)':
            if e['zone'] == 'Zone 09':
                description = f'Nur {ZONE_9_ADDRESSES}'
            else:
                description = 'Nicht für die Adressen der Grüngut Zone 9'
        for waste_type in waste_types:
            for area in areas:
                rows.append({
                    'region': 'wohlen-be',
                    'area': area,
                    'zip': default_zip,
                    'col_date': e['col_date'],
                    'waste_type': waste_type,
                    'description': description,
                })
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'wohlen-be.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'wohlen-be.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV wohlen-be.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    entries = parse_entries(page)
    if not entries:
        raise ValueError("No entries found on the page")
    new_rows = rows_for_entries(entries)

    # the list only contains entries from today on, older entries are taken from the cache
    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing wohlen-be.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in wohlen-be.py")
    sys.exit(1)
