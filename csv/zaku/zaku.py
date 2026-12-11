#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the municipalities of the canton of Uri (ZAKU, Zentrale Organisation für
Abfallbewirtschaftung im Kanton Uri).

The Sammelkalender https://zaku.sammelkalender.ch/ is the same app as the one of ZEBA (csv/zeba/zeba.py)
with a JSON API:
  - kunden_WANN_auswahl_form.php?optGem=GEM                   municipalities
  - kunden_WANN_auswahl_form.php?optGem=<id>&fuerSage=1        collection areas (Sammelgebiete) of a municipality
  - kunden_sammlung_ausw_cont.php?nGem=&nSage=&jahr1=          one row per day of the year with the collections

There are no addresses, the area is the Sammelgebiet. Municipalities with a single Sammelgebiet have no area.
The Christbaum-Abfuhr is organic waste with a description.

Output: csv/<region>/<region>.csv per municipality
"""
import sys
import os
import re
import time
import logging
from urllib.parse import urlencode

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

BASE_URL = 'https://zaku.sammelkalender.ch/'

# region -> municipality of the Sammelkalender (GEMid) and main ZIP code
municipalities = {
    'altdorf-ur': {'gemid': 1, 'zip': 6460},
    'andermatt': {'gemid': 2, 'zip': 6490},
    'attinghausen': {'gemid': 3, 'zip': 6468},
    'buerglen-ur': {'gemid': 4, 'zip': 6463},
    'erstfeld': {'gemid': 5, 'zip': 6472},
    'flueelen': {'gemid': 6, 'zip': 6454},
    'goeschenen': {'gemid': 7, 'zip': 6487},
    'gurtnellen': {'gemid': 8, 'zip': 6482},
    'hospental': {'gemid': 9, 'zip': 6493},
    'isenthal': {'gemid': 10, 'zip': 6461},
    'realp': {'gemid': 11, 'zip': 6491},
    'schattdorf': {'gemid': 12, 'zip': 6467},
    'seedorf-ur': {'gemid': 13, 'zip': 6462},
    'seelisberg': {'gemid': 14, 'zip': 6377},
    'silenen': {'gemid': 15, 'zip': 6473},
    'sisikon': {'gemid': 16, 'zip': 6452},
    'spiringen': {'gemid': 17, 'zip': 6464},
    'unterschaechen': {'gemid': 18, 'zip': 6465},
    'wassen': {'gemid': 19, 'zip': 6484},
}

# Sammelgebiete with another ZIP code than the municipality
area_zips = {
    'Amsteg': 6474,
    'Amsteg-Kohlplatz': 6474,
    'Bauen/Isleten': 6466,
    'Bristen': 6475,
    'Meiental': 6485,
    'Urnerboden': 8751,
}

# abbreviation of the Abfallart (ABARabk) -> waste type
waste_type_map = {
    'KE': 'waste',
    'GR': 'organic',
    'CB': 'organic',
    'PA': 'paper',
    'KA': 'cardboard',
    'EI': 'metal',
}
CHRISTMAS_TREE = 'Christbaumsammlung'

# e.g. "..£KE£Kehricht£#3290d1£DreieckUp£@..£GR£Grüngut£#64a12d£Kreis£"
ABAR_RE = re.compile(r'\.\.£([^£]*)£')


def api(script, **params):
    url = f"{BASE_URL}{script}?{urlencode(params)}"
    for attempt in range(1, 5):
        try:
            return dl.jsondownload(url)
        except Exception as e:
            if attempt == 4:
                raise
            log.warning(f"Attempt {attempt} failed for {url}: {e}")
            time.sleep(5 * attempt)


def sammelgebiete(gemid, year):
    rows = api('kunden_WANN_auswahl_form.php', optGem=gemid, fuerSage=1, Jahr=year)
    return {r['SAGEid']: r['SAGEname'].strip() for r in rows}


def collections(gemid, sage, year):
    """Return [(date, abbreviation of the Abfallart)] of a Sammelgebiet."""
    rows = api(
        'kunden_sammlung_ausw_cont.php',
        nGem=gemid, nAbar='null', nSage=sage, nStr='undefined', sDatum='', delsel='', jahr1=year
    )
    result = []
    for r in rows:
        # the year of the response is the requested one, otherwise there is no data for this year
        if not str(r.get('DATUM', '')).startswith(str(year)):
            continue
        result.extend((r['DATUM'], abk) for abk in ABAR_RE.findall(r.get('SA_onlyAbar') or ''))
    return result


def area_rows(region, zip_code, area, events):
    """Return the calendar rows of a Sammelgebiet with the events [(date, abbreviation)]."""
    rows = {}
    for col_date, abk in events:
        waste_type = waste_type_map.get(abk)
        if not waste_type:
            log.warning(f"{region}: unknown Abfallart {abk} on {col_date}")
            continue
        row = rows.setdefault((waste_type, col_date), {
            'region': region,
            'zip': zip_code,
            'area': area,
            'station': '',
            'waste_type': waste_type,
            'col_date': col_date,
            'description': '',
        })
        # the Christbaum-Abfuhr can be on a day of the organic waste collection
        if abk == 'CB':
            row['description'] = CHRISTMAS_TREE
    return list(rows.values())


def generate_region_csv(region, muni):
    config_path = os.path.join(__location__, "..", "..", "config", "regions", f"{region}.yml")
    config = parse_config.load_config(config_path)
    region_dir = os.path.join(__location__, '..', region)
    os.makedirs(region_dir, exist_ok=True)
    csv_path = os.path.join(region_dir, f'{region}.csv')
    cache_config = config.get("cache") or {}

    if cache.use_cache(config, "calendar"):
        log.info(f"Load {region}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        return

    # in refresh mode the end date is extended (e.g. to detect the calendar of the next year)
    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    years = range(start_date.year, end_date.year + 1)
    gemid = muni['gemid']

    sages = {}
    for year in years:
        sages.update(sammelgebiete(gemid, year))

    rows = []
    for sage, name in sorted(sages.items()):
        events = []
        for year in years:
            events.extend(collections(gemid, sage, year))
        events = [e for e in events if start <= e[0] < end]
        log.info(f"{region}: Sammelgebiet {sage} ({name}): {len(events)} entries")
        area = name if len(sages) > 1 else ''
        rows.extend(area_rows(region, area_zips.get(name, muni['zip']), area, events))

    if not rows:
        raise ValueError(f"{region}: no entries between {start} and {end}")
    rows.sort(key=lambda r: (r['col_date'], r['area'], r['waste_type']))
    log.info(f"{region}: {len(rows)} entries between {start} and {end} (exclusive)")
    csv_file.write_calendar_to_csv(csv_path, rows)


try:
    # optionally only some regions, e.g. `zaku.py silenen wassen`
    selected = sys.argv[1:] or list(municipalities)
    for region in selected:
        generate_region_csv(region, municipalities[region])
except Exception:
    log.exception("Error in zaku.py")
    sys.exit(1)
