#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the municipalities of the canton of Zug (ZEBA, Zweckverband der Zuger Einwohnergemeinden
für die Bewirtschaftung von Abfällen).

The Sammelkalender (https://www.zebazug.ch/entsorgen/daten/sammelkalender) is the app
https://www.zeba.sammelkalender.ch/ with a JSON API:
  - kunden_WANN_auswahl_form.php?optGem=GEM                   municipalities
  - kunden_WANN_auswahl_form.php?optGem=<id>&fuerSage=1        collection areas (Sammelgebiete) of a municipality
  - kunden_WANN_auswahl_form.php?optGem=<id>&fuerStr=1         addresses (street, house number) -> Sammelgebiet
  - kunden_sammlung_ausw_cont.php?nGem=&nSage=&jahr1=          one row per day of the year with the collections
  - ausnahmeMeldung_desktop.php?nSage=&nStr=                   exceptions per address

Addresses with an underground container (Unterflurcontainer, UFC) have no street collection of waste
(Kehricht), the app then shows the nearest UFC (`BezeichnungSammelstelle`). This concerns many addresses,
so the tour is the Sammelgebiet, with or without waste (`<sage id>` and `<sage id>-ufc`).

The areas are the streets. A street whose addresses belong to different tours is split by house numbers
(e.g. "Rathausstrasse 1-9 ungerade"). As for REAL (csv/real/real.py) the calendar is cached per tour
and the mapping area -> tour separately, see cache.expand_areas().

Output per region:
  - csv/<region>/<region>.csv        calendar per street
  - csv/<region>/<region>_tours.csv  calendar per tour (compared with the cache)
  - csv/<region>/<region>_areas.csv  mapping street -> tour
"""
import sys
import os
import re
import time
import logging
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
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

BASE_URL = 'https://www.zeba.sammelkalender.ch/'
# parallel requests to read the exceptions of each address (about 17'000 addresses)
WORKERS = 4

# region -> municipality of the Sammelkalender (GEMid) and main ZIP code
municipalities = {
    'baar': {'gemid': 33, 'zip': 6340},
    'cham': {'gemid': 34, 'zip': 6330},
    'huenenberg': {'gemid': 36, 'zip': 6331},
    'menzingen': {'gemid': 37, 'zip': 6313},
    'neuheim': {'gemid': 38, 'zip': 6345},
    'oberaegeri': {'gemid': 39, 'zip': 6315},
    'risch': {'gemid': 40, 'zip': 6343},
    'steinhausen': {'gemid': 41, 'zip': 6312},
    'unteraegeri': {'gemid': 43, 'zip': 6314},
    'walchwil': {'gemid': 44, 'zip': 6318},
    'zug': {'gemid': 49, 'zip': 6300},
}

# abbreviation of the Abfallart (ABARabk) -> waste type
# not included: OZ (Ökihof geschlossen), RC (Repair Café), RT (Rösslitram)
waste_type_map = {
    'KE': 'waste',
    'GR': 'organic',
    'PA': 'paper',
    'KA': 'cardboard',
    'EI': 'metal',
    'HD': 'chipping_service',
    'SG': 'bulky_goods',
    'OB': 'special',  # Ökimobil (mobile collection of special waste)
}

# e.g. "..£KE£Kehricht£#3290d1£DreieckUp£@..£OZ£Ökihof geschlossen£#a2816c£Kreuz45£"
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


def addresses(gemid, year):
    """Return the addresses [(STRid, street, house number, SAGEid)] of a municipality."""
    rows = api('kunden_WANN_auswahl_form.php', optGem=gemid, fuerStr=1, Jahr=year)
    return [
        (r['STRid'], r['STRname'].strip(), (r['STRhausnr'] or '').strip(), r['SAGEid'])
        for r in rows
        if r['STRid'] and r['STRname']
    ]


def has_ufc(sage, strid):
    """Return True if the address has an underground container (no street collection of waste)."""
    rows = api('ausnahmeMeldung_desktop.php', nSage=sage, nStr=strid)
    return any((r.get('BezeichnungSammelstelle') or '').strip() for r in rows)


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


def house_number_key(number):
    m = re.match(r'(\d+)(.*)', number)
    if m:
        return (int(m.group(1)), m.group(2).strip().lower())
    return (10**9, number.lower())


def runs(entries):
    """Group sorted (house number, tour) into runs of consecutive entries with the same tour."""
    result = []
    for number, tour in entries:
        if result and result[-1][2] == tour:
            result[-1][1] = number
        else:
            result.append([number, number, tour])
    return result


def run_label(first, last):
    return first if first == last else f"{first}-{last}"


def street_areas(street, entries):
    """
    Return [(area, tour)] of a street with the entries [(house number, tour)].

    A street with a single tour is one area. Otherwise the street is split into ranges of house numbers,
    either over all numbers or separately for odd and even numbers (whatever gives fewer areas).
    """
    if len({t for _, t in entries}) == 1:
        return [(street, entries[0][1])]

    without_number = [t for n, t in entries if not re.match(r'\d', n)]
    numbered = sorted(((n, t) for n, t in entries if re.match(r'\d', n)), key=lambda e: house_number_key(e[0]))

    plain = [(f"{street} {run_label(a, b)}", t) for a, b, t in runs(numbered)]
    by_parity = []
    for parity, label in ((1, 'ungerade'), (0, 'gerade')):
        side = [e for e in numbered if house_number_key(e[0])[0] % 2 == parity]
        by_parity.extend((f"{street} {run_label(a, b)} {label}", t) for a, b, t in runs(side))
    result = by_parity if len(by_parity) < len(plain) else plain

    if without_number:
        if len(set(without_number)) > 1:
            log.warning(f"{street}: addresses without house number in several tours {sorted(set(without_number))}")
        result.append((f"{street} (ohne Hausnummer)", without_number[0]))
    return result


def area_mapping(region, address_tours):
    """Return the rows (region, area, tour) for the addresses [(street, house number, tour)]."""
    streets = defaultdict(list)
    for street, number, tour in address_tours:
        streets[street].append((number, tour))
    rows = []
    for street, entries in streets.items():
        for area, tour in street_areas(street, entries):
            rows.append({'region': region, 'area': area, 'tour': tour})
    areas = [r['area'] for r in rows]
    duplicates = {a for a in areas if areas.count(a) > 1}
    if duplicates:
        raise ValueError(f"{region}: duplicate areas {sorted(duplicates)}")
    return rows


def generate_region_csv(region, muni):
    config_path = os.path.join(__location__, "..", "..", "config", "regions", f"{region}.yml")
    config = parse_config.load_config(config_path)
    region_dir = os.path.join(__location__, '..', region)
    os.makedirs(region_dir, exist_ok=True)
    csv_path = os.path.join(region_dir, f'{region}.csv')
    tours_path = os.path.join(region_dir, f'{region}_tours.csv')
    areas_path = os.path.join(region_dir, f'{region}_areas.csv')
    cache_config = config.get("cache") or {}

    if cache.use_cache(config, "calendar"):
        log.info(f"Load {region}.csv from {cache_config['calendar']} and {cache_config['areas']}...")
        tour_rows = cache.load_rows(cache_config["calendar"])
        area_rows = cache.load_rows(cache_config["areas"])
        csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))
        return

    # in refresh mode the end date is extended (e.g. to detect the calendar of the next year)
    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    years = range(start_date.year, end_date.year + 1)
    gemid = muni['gemid']

    # the addresses and Sammelgebiete of the last year with data (e.g. new streets)
    sages = {}
    for year in years:
        sages.update(sammelgebiete(gemid, year))
    address_list = addresses(gemid, max(years))
    log.info(f"{region}: {len(sages)} Sammelgebiete, read the exceptions of {len(address_list)} addresses")
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        ufc = list(pool.map(lambda a: has_ufc(a[3], a[0]), address_list))
    log.info(f"{region}: {sum(ufc)} addresses with underground container (no street collection of waste)")
    address_tours = [
        (street, number, f"{sage}-ufc" if is_ufc else str(sage))
        for (_, street, number, sage), is_ufc in zip(address_list, ufc)
    ]
    area_rows = area_mapping(region, address_tours)
    used_tours = {r['tour'] for r in area_rows}

    tour_rows = []
    for sage, name in sorted(sages.items()):
        for year in years:
            events = collections(gemid, sage, year)
            log.info(f"{region}: Sammelgebiet {sage} ({name}) {year}: {len(events)} entries")
            for col_date, abk in events:
                waste_type = waste_type_map.get(abk)
                if not waste_type or not (start <= col_date < end):
                    continue
                for tour in (str(sage), f"{sage}-ufc"):
                    if tour not in used_tours or (tour.endswith('-ufc') and waste_type == 'waste'):
                        continue
                    tour_rows.append({
                        'region': region,
                        'zip': muni['zip'],
                        'area': tour,
                        'station': '',
                        'waste_type': waste_type,
                        'col_date': col_date,
                        'description': '',
                    })

    unique = {}
    for row in tour_rows:
        unique.setdefault((row['area'], row['waste_type'], row['col_date']), row)
    tour_rows = sorted(unique.values(), key=lambda r: (r['col_date'], r['area'], r['waste_type']))
    log.info(f"{region}: {len(tour_rows)} entries between {start} and {end} (exclusive), {len(area_rows)} areas")

    csv_file.write_calendar_to_csv(tours_path, tour_rows)
    cache.write_areas(areas_path, area_rows)
    csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))


try:
    # optionally only some regions, e.g. `zeba.py zug baar`
    selected = sys.argv[1:] or list(municipalities)
    for region in selected:
        generate_region_csv(region, municipalities[region])
except Exception:
    log.exception("Error in zeba.py")
    sys.exit(1)
