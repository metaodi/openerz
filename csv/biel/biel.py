#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import logging
from zoneinfo import ZoneInfo
from icalendar import Calendar
import recurring_ical_events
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

# Biel/Bienne publiziert pro Abfuhrkreis einen öffentlichen Google-Kalender, verlinkt auf den Seiten
# "Abfuhrdaten Kreis 1-4" (https://www.biel-bienne.ch/de/abfall.html/34). Die Termine sind Serien (RRULE)
# pro Jahr, Feiertage sind als Ausnahmen (EXDATE) bereits gestrichen.
# biel-bienne.ch sperrt automatisierte Abrufe (403), deshalb stehen die Kalender-URLs hier fest.
calendars = {
    'Kreis 1': 'https://calendar.google.com/calendar/ical/cdgc6qq9sg613s0psn6hdskefk%40group.calendar.google.com/public/basic.ics',
    'Kreis 2': 'https://calendar.google.com/calendar/ical/jslasf0b2138v53u9inv1rq1k8%40group.calendar.google.com/public/basic.ics',
    'Kreis 3': 'https://calendar.google.com/calendar/ical/7stkr2thm8hmfds9ff0rvgmk4s%40group.calendar.google.com/public/basic.ics',
    'Kreis 4': 'https://calendar.google.com/calendar/ical/ls0ti64t9r0u24mjtnt7trdr70%40group.calendar.google.com/public/basic.ics',
}

# Titel zweisprachig "Deutsch / Français", zugeordnet wird der deutsche Teil.
# Kleinsperrgut wird mit dem Kehricht abgeholt; Glas hat keine Abfallart in OpenERZ und wird ausgelassen.
waste_type_map = {
    'Hauskehricht und Kleinsperrgut': ['waste'],
    'Grünabfälle': ['organic'],
    'Grünabfuhr': ['organic'],
    'Papier und Karton': ['paper', 'cardboard'],
    'Metall': ['metal'],
    'Haushalt-Kunststoff (Plastik)': ['plastic'],
    'Glas': [],
}

ZURICH = ZoneInfo('Europe/Zurich')


def rows_for_event(area, event):
    summary = str(event.get('SUMMARY', '')).split(' / ')[0].strip()
    try:
        waste_types = waste_type_map[summary]
    except KeyError:
        log.error(f"Could not map {summary}")
        raise
    col_date = event['DTSTART'].dt
    if hasattr(col_date, 'astimezone'):
        # Zeiten sind in UTC angegeben, das Datum gilt in Zürcher Zeit
        col_date = col_date.astimezone(ZURICH).date()
    return [
        {
            'region': 'biel',
            'area': area,
            'zip': '2500',
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': '',
        }
        for waste_type in waste_types
    ]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'biel.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'biel.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV biel.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    start_date, end_date = parse_config.date_range(config)
    unique_rows = {}
    for area, url in calendars.items():
        log.info(f"Download URL: {url}")
        cal = Calendar.from_ical(dl.download_content(url))
        for event in recurring_ical_events.of(cal).between(start_date, end_date):
            for row in rows_for_event(area, event):
                unique_rows.setdefault((row['area'], row['waste_type'], row['col_date']), row)

    log.info(f"Start writing biel.csv ({len(unique_rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in biel.py")
    sys.exit(1)
