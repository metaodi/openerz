#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the city of Bern (Entsorgung + Recycling Stadt Bern).

The calendar is offered by https://bernentsorgung.glue.ch/erb/web/ (not by bern.ch, which blocks scripts):
  - searchAddress?query=<text>  lists max. 20 addresses [{key, street, number, zone, ...}] (prefix search)
  - ical?key=<key>              ICS of one address with weekly / 2-weekly rules (RRULE) and holidays (EXDATE)

The city is divided into zones (e.g. B4_2), the collection days depend on the zone.
Like in Luzern the street is the `area`: the calendar is cached per zone (cache: calendar, `area` = zone)
and the streets separately (cache: areas, mapping area -> zone), the calendar per street is generated from both,
see cache.expand_areas(). A street that belongs to several zones is split by house numbers
(e.g. "Bahnhofplatz 1-5").

Output:
  - csv/bern/bern.csv        calendar per street
  - csv/bern/bern_tours.csv  calendar per zone (compared with the cache)
  - csv/bern/bern_areas.csv  mapping area (street) -> zone

All addresses are found by enumerating the prefixes of the search (about 3000 requests, the server
returns at most 20 addresses per request).
"""
import os
import re
import sys
import logging
import tempfile
import string
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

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

REGION = 'bern'
BASE_URL = 'https://bernentsorgung.glue.ch/erb/web'
# the server returns at most this many addresses per request
MAX_RESULTS = 20
# prefixes up to this length are extended by all characters when searching for streets
FULL_PREFIX = 3
# parallel requests (be polite to the server)
WORKERS = 8
LETTERS = list(string.ascii_lowercase) + list('äöüéèà') + [' ', '-', '.', "'"]
NUMBERS = list(string.digits) + list(string.ascii_lowercase)

# Bern has many ZIP codes and the zone does not depend on them: the calendar has no zip (like Basel)
ZIP = ''

waste_type_map = {
    'Hauskehricht': 'waste',
    'Altpapiersammlung': 'paper',
    'Gruenabfuhr': 'organic',
}


# one session for all searches (connection reuse, there are many requests)
http = requests.Session()
http.mount('https://', HTTPAdapter(
    pool_maxsize=WORKERS,
    max_retries=Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504]),
))
http.headers.update({'user-agent': 'Mozilla Firefox Mozilla/5.0; metaodi openerz at github'})


def search(query):
    r = http.get(f"{BASE_URL}/searchAddress", params={'query': query}, timeout=30)
    r.raise_for_status()
    return r.json()


def walk(prefix):
    """Return (addresses, longer prefixes to query) of a search for the prefix."""
    addresses = search(prefix)
    if len(addresses) < MAX_RESULTS:
        return addresses, []
    streets = {a['street'] for a in addresses}
    if len(streets) > 1:
        # several streets share the prefix
        return addresses, [prefix + c for c in LETTERS]
    # a single street with many house numbers
    if prefix.endswith(' ') or prefix[-1:].isdigit():
        suffixes = string.digits if prefix.endswith(' ') else string.digits + 'abcd'
        return addresses, [prefix + c for c in suffixes]
    return addresses, [f"{next(iter(streets))} "]


def enumerate_prefixes(prefixes, pool):
    """Query the prefixes and the longer ones as long as a search returns the maximum number of addresses."""
    found = {}
    level = sorted(set(prefixes))
    while level:
        next_level = set()
        for addresses, longer in pool.map(walk, level):
            for a in addresses:
                found[a['key']] = a
            next_level.update(longer)
        log.info(f"{len(level)} queries, {len(found)} addresses")
        level = sorted(next_level)
    return found


def street_names(pool):
    """
    Find the names of all streets by extending the prefixes as long as several streets match.

    The search returns only 20 addresses, so some streets stay hidden behind the limit. Short prefixes
    (up to FULL_PREFIX letters) are therefore extended by all characters, longer ones only by the next
    character of the street names found so far.
    """
    streets = set()
    level = [c for c in string.ascii_uppercase + 'ÄÖÜ']
    while level:
        next_level = set()
        results = list(zip(level, pool.map(search, level)))
        for prefix, addresses in results:
            streets.update(a['street'] for a in addresses)
        for prefix, addresses in results:
            if len(addresses) < MAX_RESULTS or len({a['street'] for a in addresses}) == 1:
                continue
            if len(prefix) < FULL_PREFIX:
                next_level.update(prefix + c for c in LETTERS)
            else:
                next_level.update(
                    s[:len(prefix) + 1] for s in streets
                    if s.lower().startswith(prefix.lower()) and len(s) > len(prefix)
                )
        log.info(f"{len(level)} queries, {len(streets)} streets")
        level = sorted(next_level)
    return sorted(streets)


def all_addresses():
    """Return all addresses {key, street, number, zone} of Bern: first the streets, then their house numbers."""
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        streets = street_names(pool)
        found = enumerate_prefixes([f"{s} " for s in streets], pool)
    return list(found.values())


def ical_url(key):
    return f"{BASE_URL}/ical?{urlencode({'key': key})}"


def zone_events(key, start_date, end_date):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'calendar.ics')
        dl.download_file(ical_url(key), path)
        # the calendar contains rules (RRULE) and holidays (EXDATE), parse_ics expands them
        return parse_ics.parse_file(path, start_date, end_date)


def house_number(number):
    """Return the numeric part of a house number ("37a" -> 37), None if there is none."""
    m = re.match(r'\d+', number)
    return int(m.group()) if m else None


def runs_of(numbers, zone_of, zone):
    """Return the runs [(first, last)] of consecutive house numbers (in the list `numbers`) that are in the zone."""
    runs = []
    run = None
    for n in numbers:
        if zone_of[n] == zone:
            run = [n, n] if run is None else [run[0], n]
        elif run is not None:
            runs.append(tuple(run))
            run = None
    if run is not None:
        runs.append(tuple(run))
    return runs


def format_runs(runs, suffix=''):
    return [str(lo) if lo == hi else f"{lo}-{hi}{suffix}" for lo, hi in runs]


def describe_numbers(zone_of, zone):
    """
    Describe the house numbers of a zone, e.g. "93, 95, 101-105" or "164-176 gerade".

    Either as runs of all numbers or (if the zones alternate on the same street)
    as runs of the even and odd numbers; the shorter description wins.
    """
    numbers = sorted(zone_of)
    plain = format_runs(runs_of(numbers, zone_of, zone))
    even = format_runs(runs_of([n for n in numbers if n % 2 == 0], zone_of, zone), ' gerade')
    odd = format_runs(runs_of([n for n in numbers if n % 2 == 1], zone_of, zone), ' ungerade')
    by_parity = sorted(even + odd, key=lambda i: int(re.match(r'\d+', i).group()))
    return ', '.join(by_parity if len(by_parity) < len(plain) else plain)


def street_areas(addresses):
    """
    Return the mapping [(area, zone)] of the streets.

    A street in a single zone is the area. A street in several zones is split by house numbers: the zone with
    the most addresses is "<street> (übrige Nummern)", the others list their house numbers
    (e.g. "Freiburgstrasse 164-176 gerade").
    """
    by_street = defaultdict(list)
    for a in addresses:
        by_street[a['street'].strip()].append(a)

    mapping = []
    for street, items in sorted(by_street.items()):
        zones = {a['zone'] for a in items}
        if len(zones) == 1:
            mapping.append((street, zones.pop()))
            continue

        # zone of each house number (an address like 37a has the zone of the number 37)
        zone_of = {}
        for a in items:
            n = house_number(a['number'])
            if n is None:
                log.warning(f"{street} {a['number']}: no house number")
                continue
            if zone_of.setdefault(n, a['zone']) != a['zone']:
                log.warning(f"{street} {n}: several zones ({zone_of[n]}, {a['zone']}), use the first")
        main = max(zones, key=lambda z: sum(1 for a in items if a['zone'] == z))
        mapping.append((f"{street} (übrige Nummern)", main))
        for zone in sorted(zones - {main}):
            mapping.append((f"{street} {describe_numbers(zone_of, zone)}", zone))
    return mapping


def bulky_goods_rows(tour_rows):
    """
    Return bulky goods rows for the zones without household waste.

    Addresses marked with ■ or ■ ○ in the street directory of the Entsorgungskalender (zones like B4_1 or B4_3)
    bring their household waste to a collection point, the ICS of these zones has no "Hauskehricht".
    According to the legend of the calendar, small combustible bulky goods (brennbares Kleinsperrgut) are
    still collected on the days of the district (first letter of the zone: A Mo/Do, B Di/Fr, C Mo/Di/Do/Fr),
    i.e. on the household waste dates of the other zones of the district.
    """
    waste_dates = {}
    for row in tour_rows:
        if row['waste_type'] == 'waste':
            waste_dates.setdefault(row['area'], set()).add(row['col_date'])
    zones = {row['area'] for row in tour_rows}

    rows = []
    for zone in sorted(zones - set(waste_dates)):
        district = zone[0]
        candidates = [dates for z, dates in waste_dates.items() if z[0] == district]
        if not candidates:
            log.warning(f"Zone {zone}: no household waste dates in district {district}, no bulky goods")
            continue
        if any(dates != candidates[0] for dates in candidates):
            log.warning(f"Zone {zone}: household waste dates differ within district {district}, use all of them")
        dates = sorted(set().union(*candidates))
        log.info(f"Zone {zone}: {len(dates)} bulky goods dates (district {district})")
        for col_date in dates:
            rows.append({
                'region': REGION,
                'zip': ZIP,
                'area': zone,
                'station': '',
                'waste_type': 'bulky_goods',
                'col_date': col_date,
                'description': 'brennbares Kleinsperrgut',
            })
    return rows


def generate_region_csv():
    config_path = os.path.join(__location__, "..", "..", "config", "regions", f"{REGION}.yml")
    config = parse_config.load_config(config_path)
    region_dir = os.path.join(__location__, '..', REGION)
    os.makedirs(region_dir, exist_ok=True)
    csv_path = os.path.join(region_dir, f'{REGION}.csv')
    tours_path = os.path.join(region_dir, f'{REGION}_tours.csv')
    areas_path = os.path.join(region_dir, f'{REGION}_areas.csv')
    cache_config = config.get("cache") or {}

    if cache.use_cache(config, "calendar"):
        log.info(f"Load {REGION}.csv from {cache_config['calendar']} and {cache_config['areas']}...")
        tour_rows = cache.load_rows(cache_config["calendar"])
        area_rows = cache.load_rows(cache_config["areas"])
        csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))
        return

    # in refresh mode the end date is extended (e.g. to detect the calendar of the next year)
    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()

    addresses = all_addresses()
    log.info(f"{len(addresses)} addresses")
    mapping = street_areas(addresses)
    area_rows = [{'region': REGION, 'area': area, 'tour': zone} for area, zone in mapping]

    # all addresses of a zone have the same calendar (checked when the script was written)
    key_of = {}
    for a in sorted(addresses, key=lambda a: a['key']):
        key_of.setdefault(a['zone'], a['key'])

    tour_rows = []
    for zone, key in sorted(key_of.items()):
        events = zone_events(key, start_date, end_date)
        log.info(f"Zone {zone}: {len(events)} events")
        for event in events:
            col_date = event['start_date'].date().isoformat()
            if not (start <= col_date < end):
                continue
            tour_rows.append({
                'region': REGION,
                'zip': ZIP,
                'area': zone,
                'station': '',
                'waste_type': waste_type_map[event['summary']],
                'col_date': col_date,
                'description': '',
            })

    tour_rows += bulky_goods_rows(tour_rows)

    unique = {}
    for row in tour_rows:
        unique.setdefault((row['area'], row['waste_type'], row['col_date']), row)
    tour_rows = sorted(unique.values(), key=lambda r: (r['col_date'], r['area'], r['waste_type']))
    log.info(f"{REGION}: {len(tour_rows)} entries between {start} and {end} (exclusive)")

    csv_file.write_calendar_to_csv(tours_path, tour_rows)
    cache.write_areas(areas_path, area_rows)
    csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))


try:
    generate_region_csv()
except Exception:
    log.exception("Error in bern.py")
    sys.exit(1)
