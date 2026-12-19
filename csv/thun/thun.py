#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the city of Thun.

Thun publishes the "Digitaler Abfallkalender" as one ICS file per street (section), linked on the publication
page of the waste page https://www.thun.ch/abfall ("ICS-Datei"). The files contain single dates (no RRULE),
including the dates moved because of holidays ("(vorgeholt)", "(nachgeholt)").
The ~350 streets share a few tours (household waste Di/Do/Fr/Di + Fr, paper and cardboard Kreis 1/2, some
streets with other days for cardboard or organic waste), so the calendar is cached per tour and waste type
(cache: calendar, `area` = tour) and the streets separately (cache: areas, mapping area -> tours).
A tour is a set of dates of one waste type, its name is built from the weekdays and the first date.

Output:
  - csv/thun/thun.csv        calendar (per street)
  - csv/thun/thun_tours.csv  calendar per tour (compared with the cache)
  - csv/thun/thun_areas.csv  mapping street -> tours
"""
import collections
import datetime
import html
import logging
import os
import re
import sys
import time

from icalendar import Calendar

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

REGION = 'thun'
ZIP = 3600
BASE_URL = 'https://www.thun.ch'
WASTE_PAGE = f'{BASE_URL}/abfall'
# pause between the requests of the ICS files (one per street)
DELAY = 0.7
# fail if the publication lists fewer streets (346 in December 2026)
MIN_STREETS = 300

# summary of the event (without "(vorgeholt)"/"(nachgeholt)") -> waste types
# Bulky goods with a Sperrgutmarke are collected with the household waste.
# The Bring- und Holtage (exchange of reusable items) are no collection and left out.
WASTE_TYPES = {
    'Kehricht und Sperrgut': ['waste', 'bulky_goods'],
    'Grünabfuhr': ['organic'],
    'Papierabfuhr': ['paper'],
    'Kartonabfuhr': ['cardboard'],
    'Altmetallsammlung': ['metal'],
    'Bring- und Holtage: Bringtag': [],
    'Bring- und Holtage: Holtag': [],
}
WEEKDAYS = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']
TOUR_LABEL = {
    'waste': 'Kehricht',
    'bulky_goods': 'Sperrgut',
    'organic': 'Grüngut',
    'paper': 'Papier',
    'cardboard': 'Karton',
    'metal': 'Metall',
}

LINK_RE = re.compile(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)
DOC_RE = re.compile(r'<a [^>]*href="(/_doc/\d+)"[^>]*>(.*?)</a>', re.S)
TITLE_SUFFIX_RE = re.compile(r'\s*-\s*Abfallkalender \d{4}$')
MOVED_RE = re.compile(r'\s*\((vorgeholt|nachgeholt)\)$')


def text(fragment):
    return html.unescape(re.sub(r'<[^>]+>|\s+', ' ', fragment)).strip()


def publication_url():
    """URL of the publication with the ICS files, linked on the waste page ("ICS-Datei")."""
    page = dl.download(WASTE_PAGE)
    for href, label in LINK_RE.findall(page):
        if 'ICS' in text(label):
            return href if href.startswith('http') else BASE_URL + href
    raise ValueError(f"No link to the ICS files on {WASTE_PAGE}")


def street_documents():
    """Return [(street, url)] of the ICS files of all streets."""
    url = publication_url()
    log.info(f"Read the streets from {url}")
    docs = {}
    for href, label in DOC_RE.findall(dl.download(url)):
        label = text(label)
        # only the titles "<street> - Abfallkalender <year>" (the page has other links, e.g. "Download")
        if TITLE_SUFFIX_RE.search(label):
            docs.setdefault(TITLE_SUFFIX_RE.sub('', label), BASE_URL + href)
    if len(docs) < MIN_STREETS:
        raise ValueError(f"Only {len(docs)} streets found on {url}, expected at least {MIN_STREETS}")
    return sorted(docs.items())


def street_events(url):
    """Return {waste_type: {date}} of the ICS file of a street."""
    cal = Calendar.from_ical(dl.download_content(url))
    events = collections.defaultdict(set)
    for event in cal.walk('VEVENT'):
        summary = MOVED_RE.sub('', str(event.get('SUMMARY', '')).strip())
        try:
            waste_types = WASTE_TYPES[summary]
        except KeyError:
            log.error(f"Could not map {summary} ({url})")
            raise
        col_date = event['DTSTART'].dt
        if isinstance(col_date, datetime.datetime):
            col_date = col_date.date()
        for waste_type in waste_types:
            events[waste_type].add(col_date)
    return events


def tour_name(waste_type, dates):
    """Name of a tour: waste type, weekdays (at least a quarter of the dates) and first date."""
    counts = collections.Counter(d.weekday() for d in dates)
    days = ' + '.join(WEEKDAYS[d] for d in sorted(counts) if counts[d] * 4 >= len(dates))
    return f"{TOUR_LABEL[waste_type]} {days} ab {min(dates).strftime('%d.%m.')}"


def build(streets, start, end):
    """Return the calendar rows per tour and the mapping street -> tour."""
    tours = {}
    area_rows = []
    for street, events in streets:
        for waste_type, dates in sorted(events.items()):
            dates = frozenset(d for d in dates if start <= d < end)
            if not dates:
                continue
            key = (waste_type, dates)
            if key not in tours:
                name = tour_name(waste_type, dates)
                if name in tours.values():
                    raise ValueError(f"Two tours with the name {name}")
                tours[key] = name
            area_rows.append({'region': REGION, 'area': street, 'tour': tours[key]})
    tour_rows = [
        {
            'region': REGION,
            'zip': ZIP,
            'area': name,
            'col_date': d.isoformat(),
            'waste_type': waste_type,
            'description': '',
        }
        for (waste_type, dates), name in tours.items()
        for d in dates
    ]
    tour_rows.sort(key=lambda r: (r['col_date'], r['area'], r['waste_type']))
    log.info(f"{len(tours)} tours for {len(streets)} streets")
    return tour_rows, area_rows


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
    streets = []
    for street, url in street_documents():
        streets.append((street, street_events(url)))
        time.sleep(DELAY)
    tour_rows, area_rows = build(streets, start_date.date(), end_date.date())

    csv_file.write_calendar_to_csv(tours_path, tour_rows)
    cache.write_areas(areas_path, area_rows)
    csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))


try:
    main()
except Exception:
    log.exception("Error in thun.py")
    sys.exit(1)
