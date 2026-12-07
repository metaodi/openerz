#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import csv
import re
import logging
from datetime import date
from openerzpy import download as dl
from openerzpy import parse_ics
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


municipalities = {
    'adliswil': {
        'zip': '8134',
    },
    'horgen': {
        'zip': '8810',
    },
    'kilchberg': {
        'zip': '8802',
    },
    'langnau': {
        'zip': '8135',
    },
    'richterswil': {
        'zip': '8805',
    },
    'rueschlikon': {
        'zip': '8803',
    },
    'waedenswil': {
        'zip': '8820',
    },
    'oberrieden': {
        'zip': '8942',
    },
    'thalwil': {
        'zip': '8800',
    },
    # not in the district of Horgen, but uses the same platform
    'unterengstringen': {
        'zip': '8103',
    },
}

waste_type_map = {
    'Kehricht': 'waste',
    'Grüngut': 'organic',
    'Metall': 'metal',
    'Papier': 'paper',
    'Karton': 'cardboard',
    'Sonderabfallmobil': 'special',
    'Grubengut': 'incombustibles',
    'Häckseldienst': 'chipping_service',
}

other_categories = [
    'Repair',
    'Repair Café',
    'Repair-Café',
    'Herbst-Flohmarkt',
    'Frühlings-Flohmarkt',
    'Büchermarkt',
    'Kinderkleiderbörse Frühling/Sommer',
    'Kinderkleiderbörse Herbst/Winter',
    'Spielsachenbörse',
    'Velobörse',
    'Velorbörse',
    'Bring- und Holtag',
    'Wertstoffsammelstelle',
    'Wertstoffsammelstelle (verlängert)',
    'Abfälle Räbenchilbi',
    'Christbäume',
    'Häckseldienst Anmeldeschluss',
    'Hauptsammelstelle geöffnet',
]


def waste_type(in_type):
    try:
        return waste_type_map[in_type]
    except KeyError:
        # try to match the first word
        m = re.match(r'(?P<first>[\w]*)(?P<rest>.*)?', in_type)
        if not m:
            raise
        return waste_type_map[m['first']]


def generate_muni_csv(muni, config):
    # iCal Download URL
    url = f"https://{muni}.entsorglos.swiss/calendar.ics"
    cal_path = os.path.join(__location__, f'{muni}_calendar.ics')

    muni_config_path = os.path.join(__location__, "..", "..", "config", "regions", f"{muni}.yml")
    muni_config = parse_config.load_config(muni_config_path)
    csv_path = os.path.join(__location__, '..', muni, f'{muni}.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = muni_config.get("cache")
    if cache.use_cache(muni_config, "calendar"):
        log.info(f"Load CSV {muni}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path) 
        return

    log.info(f"Download URL: {url}")
    dl.download_file(url, cal_path)

    events = parse_ics.parse_file(cal_path)

    # entsorglos.swiss only publishes a rolling window (today until today + 1 year),
    # past recurring collections are removed from the feed.
    # Keep all entries before today from the previous cache file and add the feed from today on.
    cutoff = date.today().isoformat()
    output_rows = []
    cache_loaded = False
    if cache_config and cache_config.get("calendar"):
        cache_path = os.path.join(__location__, '..', '..', cache_config["calendar"])
        if os.path.exists(cache_path):
            with open(cache_path, encoding='utf-8') as f:
                old_rows = [r for r in csv.DictReader(f) if r['col_date'] < cutoff]
            log.info(f"Keep {len(old_rows)} entries before {cutoff} from {cache_config['calendar']}")
            output_rows.extend(old_rows)
            cache_loaded = True
        else:
            log.warning(f"Cache file {cache_path} not found, entries before {cutoff} will be missing")

    for event in events:
        m = re.match(r'(?P<art>.*?)( (Zone|Tour) (?P<zone>\w+?)(?P<rest>.*))?$', event['summary'])
        if m['art'] in other_categories:
            continue
        col_date = event['start_date'].date().isoformat()
        if cache_loaded and col_date < cutoff:
            # older entries are taken from the cache
            continue
        area = ''
        if m['zone']:
            area = m['zone']
        out = {
            'region': muni,
            'area': area,
            'zip': config['zip'],
            'col_date': col_date,
            'waste_type': waste_type(m['art']),
            'description': '',
        }
        output_rows.append(out)

    # only keep entries within start_date/end_date of the config (in refresh mode the end date is extended)
    start_date, end_date = parse_config.date_range(muni_config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    in_range = [r for r in output_rows if start <= r['col_date'] < end]
    log.info(f"Keep {len(in_range)} of {len(output_rows)} entries between {start} and {end} (exclusive)")

    # the feed sometimes contains the same collection twice
    unique_rows = {}
    for row in in_range:
        key = (row['area'], row['waste_type'], row['col_date'])
        unique_rows.setdefault(key, row)
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

try:
    for muni, config in municipalities.items():
        generate_muni_csv(muni, config)
except Exception:
    log.exception("Error in zimmerberg.py")
    sys.exit(1)
