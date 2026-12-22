#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the municipalities of REAL (Recycling Entsorgung Abwasser Luzern).

The Abfallkalender (https://real-luzern.ch/abfall/abfallkalender/) offers one calendar per tour.
Most municipalities have a single tour, larger ones (e.g. Luzern, Kriens) choose the tour by street
(some streets are split by house numbers, e.g. "Haldenstrasse 4-34 gerade").

For these regions the street is the `area`. To keep the cache small, the calendar is cached per tour
(cache: calendar, `area` = tour id) and the streets separately (cache: areas, mapping area -> tour).
The calendar per street (csv/<region>/<region>.csv) is generated from both, see cache.expand_areas().

Output per region:
  - csv/<region>/<region>.csv        calendar (per street for regions with areas)
  - csv/<region>/<region>_tours.csv  calendar per tour (only regions with areas, compared with the cache)
  - csv/<region>/<region>_areas.csv  mapping area -> tour (only regions with areas)
"""
import sys
import os
import re
import html
import logging
import tempfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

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

BASE_URL = 'https://real-luzern.ch/abfall/abfallkalender/'
CATEGORIES = ['Kehricht', 'Grüngut', 'Karton', 'Papier', 'Altmetall']
# parallel requests to read the tour of each street (Luzern has more than 500 streets)
WORKERS = 4

# region -> municipalities of the Abfallkalender (gemid, area or None for the whole region)
municipalities = {
    'adligenswil': {'zip': 6043, 'gemids': [(1, None)]},
    'buchrain': {'zip': 6033, 'gemids': [(2, None)]},
    'dierikon': {'zip': 6036, 'gemids': [(3, None)]},
    'dietwil': {'zip': 6042, 'gemids': [(4, None)]},
    'ebikon': {'zip': 6030, 'gemids': [(5, None)]},
    'emmen': {'zip': 6020, 'gemids': [(6, None)]},
    'gisikon': {'zip': 6038, 'gemids': [(7, None)]},
    'horw': {'zip': 6048, 'gemids': [(10, None)]},
    'inwil': {'zip': 6034, 'gemids': [(11, None)]},
    'kriens': {'zip': 6010, 'gemids': [(12, None)]},
    'luzern': {'zip': 6003, 'gemids': [(13, None)]},
    'malters': {'zip': 6102, 'gemids': [(14, None)]},
    'meggen': {'zip': 6045, 'gemids': [(15, None)]},
    'meierskappel': {'zip': 6344, 'gemids': [(16, None)]},
    # Honau belongs to Root since 2025, but still has its own tour
    'root': {'zip': 6037, 'zips': {9: 6038}, 'gemids': [(17, 'Root'), (9, 'Honau')]},
    'rothenburg': {'zip': 6023, 'gemids': [(18, None)]},
    'schwarzenberg': {'zip': 6103, 'gemids': [(19, None)]},
    'udligenswil': {'zip': 6044, 'gemids': [(20, None)]},
    'vitznau': {'zip': 6354, 'gemids': [(21, None)]},
    # Greppen belongs to Weggis since 2027, but still has its own tour
    'weggis': {'zip': 6353, 'zips': {8: 6404}, 'gemids': [(22, 'Weggis'), (8, 'Greppen')]},
}

waste_type_map = {
    'Kehrichtsammlung': 'waste',
    'Grüngutsammlung': 'organic',
    'Kartonsammlung': 'cardboard',
    'Papiersammlung': 'paper',
    'Alteisen/Metallsammlung': 'metal',
}

TOUR_RE = re.compile(r'data-tourid="(\d+)" data-gemeinde="([^"]*)" data-categories="([^"]*)"')


def page(gemid, strid=None):
    params = {'gemid': gemid}
    if strid:
        params['strid'] = strid
    return dl.download(f"{BASE_URL}?{urlencode(params)}")


def streets(text):
    """Return the options (strid, name) of the street select, empty if the municipality has a single tour."""
    m = re.search(r'id="strid">(.*?)</select>', text, re.S)
    if not m:
        return []
    return [
        (strid, html.unescape(name).strip())
        for strid, name in re.findall(r'<option value="(\d+)">([^<]*)', m.group(1))
    ]


def tour(text):
    """Return (tour id, name of the municipality) of a calendar page."""
    m = TOUR_RE.search(text)
    if not m:
        return None, None
    return m.group(1), html.unescape(m.group(2))


def street_tour(gemid, strid, name):
    tour_id, gemeinde = tour(page(gemid, strid))
    if not tour_id:
        log.warning(f"gemid {gemid}: no tour for street {name} ({strid})")
    return name, tour_id, gemeinde


def tours_of(gemid, area):
    """
    Return the tours of a municipality: {tour id: name of the municipality}
    and the mapping [(area, tour id)] (empty if the municipality has a single tour without area).
    """
    text = page(gemid)
    options = streets(text)
    if not options:
        tour_id, gemeinde = tour(text)
        if not tour_id:
            raise ValueError(f"gemid {gemid}: neither streets nor tour found")
        return {tour_id: gemeinde}, ([(area, tour_id)] if area else [])

    log.info(f"gemid {gemid}: read the tours of {len(options)} streets")
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(lambda o: street_tour(gemid, *o), options))
    tours = {t: g for _, t, g in results if t}
    mapping = [(name, t) for name, t, _ in results if t]
    names = [name for name, _ in mapping]
    duplicates = {n for n in names if names.count(n) > 1}
    if duplicates:
        raise ValueError(f"gemid {gemid}: duplicate streets {sorted(duplicates)}")
    log.info(f"gemid {gemid}: {len(mapping)} streets in {len(tours)} tours")
    return tours, mapping


def calendar_url(tour_id, gemeinde, year):
    params = {
        'abfk_calendar_download': 1,
        'calendar[tourId]': tour_id,
        'calendar[gemeinde]': gemeinde,
        'calendar[year]': year,
        'calendar[format]': 'ics',
    }
    params.update({f'calendar[{c}]': c for c in CATEGORIES})
    return f"{BASE_URL}?{urlencode(params)}"


def tour_events(tour_id, gemeinde, years):
    events = []
    for year in years:
        url = calendar_url(tour_id, gemeinde, year)
        log.info(f"Download tour {tour_id} ({gemeinde}) {year}: {url}")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'calendar.ics')
            dl.download_file(url, path)
            year_events = parse_ics.parse_file(path)
        # years without data return an empty calendar
        log.info(f"Tour {tour_id} {year}: {len(year_events)} events")
        events.extend(year_events)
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
    years = range(start_date.year, end_date.year + 1)

    tour_rows = []
    area_rows = []
    for gemid, area in muni['gemids']:
        zip_code = muni.get('zips', {}).get(gemid, muni['zip'])
        tours, mapping = tours_of(gemid, area)
        area_rows.extend({'region': region, 'area': a, 'tour': t} for a, t in mapping)
        for tour_id, gemeinde in tours.items():
            for event in tour_events(tour_id, gemeinde, years):
                col_date = event['start_date'].date().isoformat()
                if not (start <= col_date < end):
                    continue
                tour_rows.append({
                    'region': region,
                    'zip': zip_code,
                    # regions with a single tour have no area
                    'area': tour_id if mapping else '',
                    'station': '',
                    'waste_type': waste_type_map[event['summary']],
                    'col_date': col_date,
                    'description': '',
                })

    unique = {}
    for row in tour_rows:
        unique.setdefault((row['area'], row['waste_type'], row['col_date']), row)
    tour_rows = sorted(unique.values(), key=lambda r: (r['col_date'], r['area'], r['waste_type']))
    log.info(f"{region}: {len(tour_rows)} entries between {start} and {end} (exclusive)")

    if area_rows:
        csv_file.write_calendar_to_csv(tours_path, tour_rows)
        cache.write_areas(areas_path, area_rows)
        csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))
    else:
        csv_file.write_calendar_to_csv(csv_path, tour_rows)


try:
    # optionally only some regions, e.g. `real.py luzern kriens`
    selected = sys.argv[1:] or list(municipalities)
    for region in selected:
        generate_region_csv(region, municipalities[region])
except Exception:
    log.exception("Error in real.py")
    sys.exit(1)
