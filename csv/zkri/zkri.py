#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the municipalities of the ZKRI (Zweckverband Kehrichtentsorgung Region Innerschwyz).

The Sammelkalender (https://daten.zkri.ch/web/Sammelkalender/sammelkalender.html) is a PHP app with a JSON API
without login (base https://daten.zkri.ch/web/Sammelkalender/):
  - kunden_WANN_auswahl_form.php?optGem=<gem>&fuerSage=1&Jahr=<year>       Sammelgebiete (SAGE) of a municipality
  - kunden_WANN_auswahl_form.php?optGem=<gem>&optSage=<sage>               waste types of a Sammelgebiet
  - kunden_WANN_auswahl_form.php?optGem=<gem>&fuerStr=1&Jahr=<year>        streets with their Sammelgebiet
  - kunden_sammlung_ausw_cont.php?nGem=<gem>&nAbar=<type>&nSage=<sage>&sDatum=&delsel=no&jahr1=<year>
    every day of the year, the collection days have `AbarOne` set (public holidays only have `SPETAname`).
Replacement dates for public holidays are already part of the calendar.

Municipalities with several Sammelgebiete:
  - with streets (Schwyz, Ingenbohl, Küssnacht): the street is the `area`. The calendar is cached per Sammelgebiet
    (cache: calendar, `area` = Sammelgebiet) and the streets separately (cache: areas, street -> Sammelgebiet),
    see cache.expand_areas().
  - without streets (Arth): the Sammelgebiet is the `area`.

Output per region:
  - csv/<region>/<region>.csv        calendar
  - csv/<region>/<region>_tours.csv  calendar per Sammelgebiet (only regions with streets, compared with the cache)
  - csv/<region>/<region>_areas.csv  mapping street -> Sammelgebiet (only regions with streets)

Usage: zkri.py [region ...]   (default: all regions)
"""
import sys
import os
import time
import logging
from datetime import timedelta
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

BASE_URL = 'https://daten.zkri.ch/web/Sammelkalender/'
# pause between two requests (about 120 requests for all regions and one year)
PAUSE = 0.5

# region -> GEMid of the Sammelkalender, zip, streets: the Sammelgebiet is chosen by street
municipalities = {
    'arth': {'gem': 33, 'zip': '6415'},
    'gersau': {'gem': 34, 'zip': '6442'},
    'ingenbohl': {'gem': 36, 'zip': '6440', 'streets': True},
    'kuessnacht': {'gem': 37, 'zip': '6403', 'streets': True},
    'lauerz': {'gem': 38, 'zip': '6424'},
    'morschach': {'gem': 39, 'zip': '6443'},
    'muotathal': {'gem': 40, 'zip': '6436'},
    'rothenthurm': {'gem': 41, 'zip': '6418'},
    'sattel': {'gem': 42, 'zip': '6417'},
    'schwyz': {'gem': 43, 'zip': '6430', 'streets': True},
    'steinen': {'gem': 44, 'zip': '6422'},
    'steinerberg': {'gem': 45, 'zip': '6416'},
}

# ABARid -> waste type
waste_type_map = {
    77: 'waste',  # Kehricht
    2: 'organic',  # Grüngut
    1: 'paper',  # Papier
    3: 'cardboard',  # Karton
    83: 'chipping_service',  # Häckseldienst
    78: 'metal',  # Alteisen/Metall
    80: 'special',  # Chemikalien/Gifte
}

# no collections: Ökihof geschlossen (82), Repair Café (84)
ignored_types = {82, 84}


def api(script, **params):
    url = f"{BASE_URL}{script}?{urlencode(params)}"
    log.info(f"Download {url}")
    for attempt in range(5):
        try:
            data = dl.jsondownload(url)
            time.sleep(PAUSE)
            return data
        except Exception as e:
            log.warning(f"Request failed ({e}), retry {attempt + 1}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Could not download {url}")


def sammelgebiete(gem, year):
    """Return the Sammelgebiete of a municipality: [(SAGEid, name)]."""
    data = api('kunden_WANN_auswahl_form.php', optGem=gem, fuerSage=1, Jahr=year)
    return [(s['SAGEid'], s['SAGEname'].strip()) for s in data]


def streets_of(gem, year, sage_names):
    """Return the streets of a municipality: [(street, Sammelgebiet name)], plus Sammelgebiete without streets."""
    data = api('kunden_WANN_auswahl_form.php', optGem=gem, fuerStr=1, Jahr=year)
    mapping = {}
    for s in data:
        if not s['STRname']:
            continue
        # the Sammelgebiet of every street must exist
        mapping.setdefault(s['STRname'].strip(), set()).add(sage_names[s['SAGEid']])
    areas = []
    for street, tours in mapping.items():
        if len(tours) > 1:
            raise ValueError(f"gem {gem}: street {street} in several Sammelgebiete {sorted(tours)}")
        areas.append((street, tours.pop()))
    with_streets = {tour for _, tour in areas}
    # Sammelgebiete without streets (Schwyz: Handgruobi) can be chosen by name
    areas.extend((name, name) for name in sage_names.values() if name not in with_streets)
    return areas


def sage_events(gem, sage, year):
    """Return [(waste type, date)] of a Sammelgebiet."""
    types = api('kunden_WANN_auswahl_form.php', optGem=gem, optSage=sage)
    events = []
    for abar in types:
        abar_id = abar['ABARid']
        if abar_id in ignored_types:
            continue
        if abar_id not in waste_type_map:
            raise ValueError(f"gem {gem} Sammelgebiet {sage}: unknown waste type {abar_id} {abar['ABARname']!r}")
        days = api(
            'kunden_sammlung_ausw_cont.php',
            nGem=gem, nAbar=abar_id, nSage=sage, sDatum='', delsel='no', jahr1=year,
        )
        for day in days:
            # public holidays are listed as well (SPETAname), only the collection days have AbarOne
            if day.get('AbarOne'):
                events.append((waste_type_map[abar_id], day['DATUM']))
    return events


def generate_region_csv(region, muni):
    config_path = os.path.join(__location__, "..", "..", "config", "regions", f"{region}.yml")
    config = parse_config.load_config(config_path)
    region_dir = os.path.join(__location__, '..', region)
    os.makedirs(region_dir, exist_ok=True)
    csv_path = os.path.join(region_dir, f'{region}.csv')
    tours_path = os.path.join(region_dir, f'{region}_tours.csv')
    areas_path = os.path.join(region_dir, f'{region}_areas.csv')
    cache_config = config.get("cache") or {}
    with_streets = muni.get('streets', False)

    if cache.use_cache(config, "calendar"):
        if cache_config.get("areas"):
            log.info(f"Load {region}.csv from {cache_config['calendar']} and {cache_config['areas']}...")
            tour_rows = cache.load_rows(cache_config["calendar"])
            area_rows = cache.load_rows(cache_config["areas"])
            csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))
        else:
            log.info(f"Load {region}.csv from {cache_config['calendar']}...")
            cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        return

    # in refresh mode the end date is extended (e.g. to detect the calendar of the next year)
    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    # the end date is exclusive
    years = range(start_date.year, (end_date - timedelta(days=1)).year + 1)

    gem = muni['gem']
    rows = []
    area_rows = []
    for year in years:
        sagen = sammelgebiete(gem, year)
        if not sagen:
            log.warning(f"{region} {year}: no Sammelgebiete, the calendar is not published")
            continue
        sage_names = dict(sagen)
        if with_streets:
            streets = streets_of(gem, year, sage_names)
            if year == start_date.year:
                area_rows = [{'region': region, 'area': street, 'tour': tour} for street, tour in streets]
        for sage, name in sagen:
            # a single Sammelgebiet is valid for the whole municipality
            area = name if len(sagen) > 1 else ''
            for waste_type, col_date in sage_events(gem, sage, year):
                if not (start <= col_date < end):
                    continue
                rows.append({
                    'region': region,
                    'zip': muni['zip'],
                    'area': area,
                    'station': '',
                    'waste_type': waste_type,
                    'col_date': col_date,
                    'description': '',
                })

    unique = {}
    for row in rows:
        unique.setdefault((row['area'], row['waste_type'], row['col_date']), row)
    rows = sorted(unique.values(), key=lambda r: (r['col_date'], r['area'], r['waste_type']))
    log.info(f"{region}: {len(rows)} entries between {start} and {end} (exclusive)")

    if with_streets:
        csv_file.write_calendar_to_csv(tours_path, rows)
        cache.write_areas(areas_path, area_rows)
        csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(rows, area_rows))
    else:
        csv_file.write_calendar_to_csv(csv_path, rows)


try:
    # optionally only some regions, e.g. `zkri.py schwyz arth`
    selected = sys.argv[1:] or list(municipalities)
    for region in selected:
        generate_region_csv(region, municipalities[region])
except Exception:
    log.exception("Error in zkri.py")
    sys.exit(1)
