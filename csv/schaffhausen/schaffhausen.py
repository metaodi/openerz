#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of the city of Schaffhausen from the Abfallkalender of the anthrazit app
(https://m.stadt-schaffhausen.ch/index.php?apid=917954978).

Each waste type has its own tours (Hauskehricht and Grünabfall: Tour 1-12, Papier: Tour 1-5,
Karton and Altmetall: one tour per weekday). The page of a tour lists its dates and its streets
(some streets are split by house numbers, e.g. "Alpenstrasse 1-115").

The street is the `area`. Like the REAL regions (csv/real/real.py) the calendar is cached per tour
(cache: calendar, `area` = tour id, e.g. `waste-6`) and the streets separately (cache: areas).
Unlike REAL, a street belongs to several tours: one per waste type.

The dates are read from the HTML page and not from the iCalendar of the tour: the iCalendar
also contains cancelled dates (e.g. Easter Monday), only the page marks them ("findet ... nicht statt").
The page only lists future dates, older dates are kept from the cache.

The Kartonsammlung Altstadt (every Thursday, on holidays the day before) has no dates in the app,
they are generated as tour `cardboard-altstadt` for the streets of Hauskehricht Tour 6 (Altstadt).
The holidays are taken from the exceptions of the tours.

Output:
  - csv/schaffhausen/schaffhausen.csv        calendar per street
  - csv/schaffhausen/schaffhausen_tours.csv  calendar per tour (compared with the cache)
  - csv/schaffhausen/schaffhausen_areas.csv  mapping street -> tours
"""
import sys
import os
import re
import html
import logging
import time
from datetime import date, timedelta

import requests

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

REGION = 'schaffhausen'
ZIP = '8200'
BASE_URL = 'https://m.stadt-schaffhausen.ch'
HOME = '917954978'
# the server answers too many requests with 429
DELAY = 2

# page of the waste type -> waste type (the tours are the sub pages)
categories = {
    '173769616': 'waste',       # Hauskehricht
    '1133998044': 'organic',    # Grünabfall
    '2140428229': 'paper',      # Papier
    '425274297': 'cardboard',   # Kartonsammlung Quartiere
    '1780443521': 'metal',      # Altmetall
}
# Kartonsammlung Altstadt: every Thursday at the collection points of the Altstadt (Hauskehricht Tour 6),
# on holidays the day before. The page has no dates, they are generated from this rule.
ALTSTADT_CARDBOARD_PAGE = '772863702'
ALTSTADT_CARDBOARD_TOUR = 'cardboard-altstadt'
ALTSTADT_TOUR = 'waste-6'
ALTSTADT_DESCRIPTION = 'Sammelpunkte Altstadt, 06.00 bis 09.30 Uhr'
# pages for the whole city (without tours)
city_pages = {
    '1517432886': 'special',    # Giftsammlung
}

# holidays without collections, from the exceptions of the tours ("findet ... am 06.05.2027 nicht statt")
holidays = set()

MONTHS = {
    'Jan': 1, 'Feb': 2, 'Mär': 3, 'Apr': 4, 'Mai': 5, 'Jun': 6,
    'Jul': 7, 'Aug': 8, 'Sep': 9, 'Okt': 10, 'Nov': 11, 'Dez': 12,
}
WEEKDAYS = {
    'Montag': 'mo', 'Dienstag': 'di', 'Mittwoch': 'mi', 'Donnerstag': 'do', 'Freitag': 'fr',
}


def page(apid, parent, attempts=5):
    url = f"{BASE_URL}/index.php?apid={apid}&apparentid={parent}"
    for attempt in range(1, attempts + 1):
        try:
            text = dl.download(url)
            time.sleep(DELAY)
            return text
        except requests.exceptions.RequestException as e:
            if attempt == attempts:
                raise
            # the server blocks for a while after too many requests (429)
            log.warning(f"Download of {url} failed ({e}), retry in {30 * attempt}s")
            time.sleep(30 * attempt)


def clean(text):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', text))).strip()


def tour_links(text, parent):
    """Return the tours [(apid, title)] of the page of a waste type."""
    links = re.findall(rf"href='/index\.php\?apid=(\d+)&amp;apparentid={parent}'[^>]*>(.*?)</a>", text, re.S)
    return [(apid, clean(re.search(r"<div class='title'>(.*?)</div>", label, re.S).group(1))) for apid, label in links]


def tour_id(waste_type, title):
    """Short id of a tour, e.g. `waste-6` (Hauskehricht Tour 6 Dienstag + Freitag) or `metal-mo` (Altmetall Tour Montag)."""
    m = re.search(r'Tour (\d+)\b', title)
    if m:
        return f"{waste_type}-{m.group(1)}"
    m = re.search(r'Tour (\w+)', title)
    if m and m.group(1) in WEEKDAYS:
        return f"{waste_type}-{WEEKDAYS[m.group(1)]}"
    raise ValueError(f"Unknown tour {title}")


def parse_date(text):
    m = re.match(r'(\d{1,2})\. (\w+) (\d{4})', text)
    if not m:
        raise ValueError(f"Unknown date {text}")
    return date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))


def dates(text, title):
    """
    Return the dates of a page. Dates with an exception "findet ... nicht statt" are cancelled
    (the page lists the replacement date as an entry of its own).
    """
    result = []
    for row in re.split(r"<div class='theRow ", text):
        m = re.search(r"<span class='theDate'>(.*?)</span>", row, re.S)
        if not m:
            continue
        col_date = parse_date(clean(m.group(1)))
        note = re.search(r"class='smaller lite exceptionNoteText'>(.*?)</div>", row, re.S)
        if note:
            note = clean(note.group(1))
            log.info(f"{title} {col_date}: {note}")
            day = re.escape(col_date.strftime('%d.%m.%Y'))
            # some replacement dates are wrongly described as cancelled, e.g. "findet ... am 27.03.2027
            # nicht statt. Sie wird am Samstag 27.03.2027 nachgeholt.": keep dates that are replacements
            cancelled = re.search(rf'am {day} nicht statt', note)
            replacement = re.search(rf'{day} nachgeholt', note)
            if cancelled and not replacement:
                holidays.add(col_date)
                continue
        result.append(col_date)
    return result


def area_name(entry):
    """
    Name of a street of a tour, e.g. "Alpenstrasse 1-115" for "Alpenstrasse 1 - 115 Bürgerstrasse bis Kesselstrasse".
    Hints where to put the waste ("Bereitstellen: ...") and descriptions of the section are dropped.
    """
    entry = re.sub(r'\s*Bereitstellen:.*', '', entry)
    # name and details are separated by two spaces
    entry = html.unescape(re.sub(r'^(&nbsp;|\s)+', '', entry)).strip()
    # house numbers, e.g. "Bachstieg 1 - 8 Unten ," or "Fulachstrasse  4 - 82 ab Emmersbergstrasse bis Ebnatweg"
    numbers = re.match(r'(\D+?)\s*(\d+)\s*-\s*(\d+)\b', entry)
    if numbers:
        return f"{numbers.group(1).strip()} {numbers.group(2)}-{numbers.group(3)}"
    # otherwise name and details are separated by two spaces
    name = entry.partition('  ')[0].strip()
    # e.g. "Im Freien55"
    return re.sub(r'(?<=[a-zäöü])(\d)', r' \1', name)


def streets(text):
    start = text.find("<div id='streets'")
    if start < 0:
        return []
    return [area_name(e) for e in re.findall(r"fa-road ' ></span></span>(.*?)</div>", text[start:], re.S)]


def altstadt_cardboard(text, start, end):
    """
    Dates of the Kartonsammlung Altstadt between start and end (inclusive): every Thursday,
    on holidays the day before ("Fällt der Donnerstag auf einen Feiertag, findet die Sammlung bereits am Vortag statt").
    """
    text = clean(text)
    if 'Jeden Donnerstag' not in text or 'am Vortag' not in text:
        raise ValueError(f"Rule of the Kartonsammlung Altstadt changed: {text[:500]}")
    result = []
    day = start + timedelta(days=(3 - start.weekday()) % 7)
    while day <= end:
        if day in holidays:
            log.info(f"Kartonsammlung Altstadt: {day} is a holiday, collection on {day - timedelta(days=1)}")
            result.append(day - timedelta(days=1))
        else:
            result.append(day)
        day += timedelta(days=7)
    return result


def row(area, waste_type, col_date, description=''):
    return {
        'region': REGION,
        'zip': ZIP,
        'area': area,
        'station': '',
        'waste_type': waste_type,
        'col_date': col_date.isoformat(),
        'description': description,
    }


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{REGION}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, f'{REGION}.csv')
    tours_path = os.path.join(__location__, f'{REGION}_tours.csv')
    areas_path = os.path.join(__location__, f'{REGION}_areas.csv')
    cache_config = config.get("cache") or {}

    if cache.use_cache(config, "calendar"):
        log.info(f"Load {REGION}.csv from {cache_config['calendar']} and {cache_config['areas']}...")
        tour_rows = cache.load_rows(cache_config["calendar"])
        area_rows = cache.load_rows(cache_config["areas"])
        csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))
        sys.exit(0)

    tour_rows = []
    area_rows = []
    for category, waste_type in categories.items():
        links = tour_links(page(category, HOME), category)
        if not links:
            raise ValueError(f"No tours found for {waste_type} ({category})")
        type_areas = set()
        for apid, title in links:
            tour = tour_id(waste_type, title)
            text = page(apid, category)
            tour_dates = dates(text, title)
            tour_streets = streets(text)
            log.info(f"{title} ({tour}): {len(tour_dates)} dates, {len(tour_streets)} streets")
            if not tour_streets:
                raise ValueError(f"No streets found for {title}")
            duplicates = type_areas & set(tour_streets)
            if duplicates or len(set(tour_streets)) != len(tour_streets):
                raise ValueError(f"{title}: streets in several tours {sorted(duplicates)}")
            type_areas.update(tour_streets)
            tour_rows.extend(row(tour, waste_type, d) for d in tour_dates)
            area_rows.extend({'region': REGION, 'area': a, 'tour': tour} for a in tour_streets)
        log.info(f"{waste_type}: {len(links)} tours, {len(type_areas)} streets")

    # every street needs a tour of each waste type
    tours_per_area = {}
    for r in area_rows:
        tours_per_area.setdefault(r['area'], []).append(r['tour'])
    incomplete = sorted(a for a, t in tours_per_area.items() if len(t) != len(categories))
    if incomplete:
        raise ValueError(f"Streets without a tour of every waste type: {incomplete}")

    # the holidays are only known as far as the dates of the tours go
    altstadt_dates = sorted(date.fromisoformat(r['col_date']) for r in tour_rows if r['area'] == ALTSTADT_TOUR)
    cardboard_dates = altstadt_cardboard(page(ALTSTADT_CARDBOARD_PAGE, HOME), altstadt_dates[0], altstadt_dates[-1])
    log.info(f"Kartonsammlung Altstadt: {len(cardboard_dates)} dates")
    tour_rows.extend(row(ALTSTADT_CARDBOARD_TOUR, 'cardboard', d, ALTSTADT_DESCRIPTION) for d in cardboard_dates)
    area_rows.extend(
        {'region': REGION, 'area': r['area'], 'tour': ALTSTADT_CARDBOARD_TOUR}
        for r in list(area_rows) if r['tour'] == ALTSTADT_TOUR
    )

    for apid, waste_type in city_pages.items():
        text = page(apid, HOME)
        tour_rows.extend(row('', waste_type, d) for d in dates(text, waste_type))

    # the pages only list future dates, keep older ones from the cache
    tour_rows = cache.merge_with_cache(config, tour_rows)
    tour_rows = sorted(tour_rows, key=lambda r: (r['col_date'], r['area'], r['waste_type']))
    log.info(f"{len(tour_rows)} entries, {len(tours_per_area)} streets")

    csv_file.write_calendar_to_csv(tours_path, tour_rows)
    cache.write_areas(areas_path, area_rows)
    csv_file.write_calendar_to_csv(csv_path, cache.expand_areas(tour_rows, area_rows))

except Exception:
    log.exception(f"Error in {REGION}.py")
    sys.exit(1)
