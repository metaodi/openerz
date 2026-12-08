#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
from zoneinfo import ZoneInfo
import logging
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

# Hochfelden publiziert pro Jahr ICS-Dateien (gesamt und pro Abfallart) auf der Seite "Abfallkalender",
# z.B. /files/content/aktuelles/2027/Entsorgungskalender/Agenda_2027_Gesamt.ics.
# Die Links auf die Gesamt-Kalender werden von der Seite gelesen, da sich die URL jedes Jahr ändert.

# Die Abfuhrtermine von Pfäffikon ZH publizieren die Gemeindewerke (GWP) auf https://www.gwpzh.ch/kalender
# als öffentliche Google-Kalender, einen pro Abfallart bzw. Sammelkreis
# (Kehricht/Sperrgut Sammelkreis 1 und 2+3, Grüngut Sammelkreis 1, 2 und 3, Altpapier, Karton, Sonderabfall).
# Die Kalender-IDs werden von der Seite gelesen, das ICS liegt unter ICS_URL.
# Die Kalender enthalten auch vergangene Jahre, verwendet wird der Zeitraum der Config.
calendar_page_url = 'https://www.gwpzh.ch/kalender'
ICS_URL = 'https://calendar.google.com/calendar/ical/{id}%40group.calendar.google.com/public/basic.ics'
TZ = ZoneInfo('Europe/Zurich')

# (Präfix der SUMMARY, Abfallarten, Abfuhr pro Sammelkreis)
waste_type_map = [
    ('Kehricht/Sperrgut', ['waste', 'bulky_goods'], True),
    ('Grüngut', ['organic'], True),
    ('Altpapier', ['paper'], False),
    ('Karton', ['cardboard'], False),
    ('Sonderabfall', ['special'], False),  # auch "Sonderabfallmobil"
    ('Häckseldienst', ['chipping_service'], False),
    ('Kompostabgabe', [], False),
    ('Bring- und Holtag', [], False),
]


def calendar_ids(page):
    ids = sorted(set(re.findall(r'src=([a-z0-9]+)@group\.calendar\.google\.com', page)))
    if not ids:
        raise ValueError(f"No Google calendar found on {calendar_page_url}")
    return ids


def map_summary(summary):
    for prefix, waste_types, per_area in waste_type_map:
        if summary.startswith(prefix):
            return waste_types, per_area
    log.error(f"Could not map {summary}")
    raise KeyError(summary)


def calendar_areas(cal):
    """Return the Sammelkreise of a calendar from its name, e.g. "Kehricht/Sperrgut: Sammelkreis 2 + 3" -> ['2', '3']."""
    name = str(cal.get('X-WR-CALNAME', ''))
    m = re.search(r'Sammelkreis\s*([0-9+ ]+)', name)
    if not m:
        return []
    return [a.strip() for a in m.group(1).split('+') if a.strip()]


def event_date(event):
    col_date = event['DTSTART'].dt
    if hasattr(col_date, 'astimezone'):
        # times are given in UTC
        col_date = col_date.astimezone(TZ).date()
    return col_date.isoformat()


def rows_for_event(event, calendar_areas):
    summary = str(event.get('SUMMARY', '')).strip()
    waste_types, per_area = map_summary(summary)
    areas = ['']
    if per_area:
        # older events are only called "Grüngut", the Sammelkreis is taken from the calendar name
        if not calendar_areas:
            raise ValueError(f"No Sammelkreis for {summary}")
        areas = calendar_areas
    description = ''
    # Das Sonderabfallmobil steht an einem bestimmten Ort (z.B. Hochstrasse 190)
    if 'special' in waste_types:
        description = str(event.get('LOCATION', '')).split(',')[0].strip()
    return [
        {
            'region': 'pfaeffikon',
            'area': area,
            'zip': '8330',
            'col_date': event_date(event),
            'waste_type': waste_type,
            'description': description,
        }
        for waste_type in waste_types
        for area in areas
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'pfaeffikon.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'pfaeffikon.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV pfaeffikon.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_page_url}")
    page = dl.download(calendar_page_url)

    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    unique_rows = {}
    for cal_id in calendar_ids(page):
        url = ICS_URL.format(id=cal_id)
        log.info(f"Download URL: {url}")
        cal = Calendar.from_ical(dl.download_content(url))
        areas = calendar_areas(cal)
        for event in cal.walk('VEVENT'):
            # the calendars go back to 2019, older events are skipped before mapping their summary
            if not start <= event_date(event) < end:
                continue
            for row in rows_for_event(event, areas):
                unique_rows.setdefault((row['area'], row['waste_type'], row['col_date']), row)

    log.info(f"Start writing pfaeffikon.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in pfaeffikon.py")
    sys.exit(1)
