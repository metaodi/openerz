#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the city of Chur (Werkbetrieb).

Cardboard, paper and organic waste are collected on three tours, the tour depends on the street
(some streets are split by house numbers, e.g. "Gürtelstrasse 4 - 14").
- The mapping street -> tour comes from the "Abfuhrplan nach Strasse" of the i-web website
  (one page per street section with its next collections, matched with the dated list of all tours).
- The dates come from the PDF "Abfuhrplan" (page 15), the website only lists the next collections.
  They have to be updated every year (DATES).
Household waste goes into underground containers (Molok), there are no collection dates.
Praden and Tschiertschen have no collections (only collection points).

The calendar is cached per tour (cache: calendar, `area` = tour) and the streets separately
(cache: areas, mapping area -> tour).

Output:
  - csv/chur/chur.csv        calendar (per street)
  - csv/chur/chur_tours.csv  calendar per tour (compared with the cache)
  - csv/chur/chur_areas.csv  mapping street -> tour
"""
import os
import re
import sys
import html
import logging
from concurrent.futures import ThreadPoolExecutor

from openerzpy import download as dl
from openerzpy import parse_iweb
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

REGION = 'chur'
ZIP = 7000
BASE_URL = 'https://www.chur.ch'
# parallel requests to read the tour of each of the ~530 street sections
WORKERS = 4
# fail if the website lists collections for fewer street sections (493 in December 2026)
MIN_STREETS = 450

# Abfuhrplan 2027 (https://www.chur.ch/_doc/7415059), page 15: "day.month" per tour
YEAR = 2027
DATES = {
    'Tour 1': {  # incl. Haldenstein and Maladers
        'cardboard': '12.1 26.1 9.2 23.2 9.3 23.3 6.4 20.4 4.5 18.5 1.6 15.6 29.6 13.7 27.7 10.8 24.8 '
                     '7.9 21.9 5.10 19.10 2.11 16.11 30.11 14.12 28.12',
        'paper': '5.1 2.2 2.3 30.3 27.4 25.5 22.6 20.7 17.8 14.9 12.10 9.11 7.12',
        'organic': '20.1 17.2 16.3 13.4 11.5 8.6 6.7 3.8 31.8 28.9 26.10 23.11 22.12',
    },
    'Tour 2': {
        'cardboard': '15.1 29.1 12.2 26.2 12.3 22.3 9.4 23.4 7.5 21.5 4.6 18.6 2.7 16.7 30.7 13.8 27.8 '
                     '10.9 24.9 8.10 22.10 5.11 19.11 3.12 17.12 27.12',
        'paper': '8.1 5.2 5.3 2.4 30.4 28.5 25.6 23.7 20.8 17.9 15.10 12.11 10.12',
        'organic': '20.1 17.2 19.3 16.4 14.5 11.6 9.7 6.8 3.9 1.10 29.10 26.11 22.12',
    },
    'Tour 3': {
        'cardboard': '13.1 27.1 10.2 24.2 10.3 24.3 7.4 21.4 5.5 19.5 2.6 16.6 30.6 14.7 28.7 11.8 25.8 '
                     '8.9 22.9 6.10 20.10 3.11 17.11 1.12 15.12 29.12',
        'paper': '6.1 3.2 3.3 31.3 28.4 26.5 23.6 21.7 18.8 15.9 13.10 10.11 8.12',
        'organic': '20.1 17.2 17.3 14.4 12.5 9.6 7.7 4.8 1.9 29.9 27.10 24.11 22.12',
    },
}
# special tour for Christmas trees, all tours
CHRISTMAS_TREES = '6.1'
CHRISTMAS_TREES_DESCRIPTION = 'Spezialtour Weihnachtsbäume'

# street sections of the PDF 2027 that the website lacks or lists with another tour
STREET_FIXES = {
    'Churerhofplatz': 'Tour 1',
    'Reichsgasse 1 - 21': 'Tour 2',
    # Walserweg in Haldenstein, which belongs completely to tour 1
    'Walserweg, 7023': 'Tour 1',
    'Waffenplatz Magazin': 'Tour 3',
}

STREET_SELECT_RE = re.compile(r'id="strassenabschnittId".*?</select>', re.S)
OPTION_RE = re.compile(r'<option value="(\d+)">([^<]*)')
EVENT_TABLE_RE = re.compile(r'id="abfuhrplan".*?</table>', re.S)
EVENT_RE = re.compile(r'<td>([^<]*)</td>\s*<td data-order="(\d{4}-\d{2}-\d{2})')


def to_iso(day_month):
    day, month = day_month.split('.')
    return f"{YEAR}-{int(month):02d}-{int(day):02d}"


def tour_events():
    """Return the calendar entries per tour of the PDF."""
    rows = []
    for tour, types in DATES.items():
        entries = [(waste_type, d, '') for waste_type, dates in types.items() for d in dates.split()]
        entries.append(('organic', CHRISTMAS_TREES, CHRISTMAS_TREES_DESCRIPTION))
        for waste_type, day_month, description in entries:
            rows.append({
                'region': REGION,
                'zip': ZIP,
                'area': tour,
                'station': '',
                'waste_type': waste_type,
                'col_date': to_iso(day_month),
                'description': description,
            })
    return rows


def tours_by_collection():
    """Return {(name, date): tour} of the upcoming collections of all tours."""
    page = dl.download(f"{BASE_URL}/abfallsammlungentour")
    tours = {}
    for name, date, entry in parse_iweb.parse_abfallsammlung(page):
        tour = entry['abfallkreisNameList']
        if not re.fullmatch(r'Tour [123]', tour):
            continue
        if tours.setdefault((name, date), tour) != tour:
            # a collection on the same day in several tours can't be used to identify the tour
            tours[(name, date)] = None
    return tours


def street_tour(street_id, name, tours):
    url = f"{BASE_URL}/abfallstrassenabschnitte?strassenabschnitt%5BstrassenabschnittId%5D={street_id}"
    page = dl.download(url)
    table = EVENT_TABLE_RE.search(page)
    events = EVENT_RE.findall(table.group(0)) if table else []
    found = {tours.get(e) for e in events} - {None}
    if len(found) > 1:
        raise ValueError(f"Street {name} ({street_id}) matches several tours: {sorted(found)}")
    return name, found.pop() if found else None


def street_mapping():
    """Return the mapping [(street, tour)] of the website."""
    page = dl.download(f"{BASE_URL}/abfallstrassenabschnitte")
    select = STREET_SELECT_RE.search(page)
    if not select:
        raise ValueError("Street select not found")
    streets = [(i, html.unescape(n).strip()) for i, n in OPTION_RE.findall(select.group(0))]
    tours = tours_by_collection()
    log.info(f"Read the tours of {len(streets)} street sections")
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(lambda s: street_tour(*s, tours), streets))
    mapping = {name: tour for name, tour in results if tour}
    if len(mapping) < MIN_STREETS:
        raise ValueError(f"Only {len(mapping)} of {len(streets)} street sections have a tour")
    # e.g. Praden and Tschiertschen have no collections
    log.info(f"Without tour: {', '.join(name for name, tour in results if not tour)}")
    mapping.update(STREET_FIXES)
    return list(mapping.items())


def main():
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{REGION}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, f'{REGION}.csv')
    tours_path = os.path.join(__location__, f'{REGION}_tours.csv')
    areas_path = os.path.join(__location__, f'{REGION}_areas.csv')

    if cache.use_cache(config, "calendar"):
        cache_config = config['cache']
        log.info(f"Load {REGION}.csv from {cache_config['calendar']} and {cache_config['areas']}...")
        tour_rows = cache.load_rows(cache_config["calendar"])
        area_rows = cache.load_rows(cache_config["areas"])
        csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))
        return

    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    tour_rows = sorted(
        (r for r in tour_events() if start <= r['col_date'] < end),
        key=lambda r: (r['col_date'], r['area'], r['waste_type']),
    )
    area_rows = [{'region': REGION, 'area': a, 'tour': t} for a, t in street_mapping()]

    csv_file.write_calendar_to_csv(tours_path, tour_rows)
    cache.write_areas(areas_path, area_rows)
    csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))


try:
    main()
except Exception:
    log.exception("Error in chur.py")
    sys.exit(1)
