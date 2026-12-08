#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import csv
import datetime
import logging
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

# Der Werkhof Riehen entsorgt auch für Bettingen, Bettingen gehört zur Abfallzone 2 von Riehen.
# Riehen publiziert pro Jahr und Zone ein ICS (https://www.riehen.ch/abfallwirtschaft/abfallkalender/).
# Die Abfuhren sind wiederkehrende Termine (RRULE), verschobene Termine (z.B. an Feiertagen)
# stehen als Ausnahmen (RECURRENCE-ID) teilweise ohne SUMMARY in der Datei.
ICS_URL = 'https://www.riehen.ch/verwaltung/dokumente/dokumente/abfallkalender/Abfallkalender-{year}-Zone-{zone}.ics'

# region: (zip, {zone: area})
municipalities = {
    'riehen': ('4125', {1: '1', 2: '2'}),
    'bettingen': ('4126', {2: ''}),
}

# Sperrgut wird zusammen mit dem Hauskehricht abgeholt, Papier und Karton zusammen.
waste_type_map = {
    'Schwarzkehricht': ['waste', 'bulky_goods'],
    'Altpapier': ['paper', 'cardboard'],
    'Grünabfuhr': ['organic'],
    'Altmetall': ['metal'],
}

other_categories = [
    'Recyclingpark',
    'Mobiler',
    'keine',
]


def waste_types(summary):
    first = summary.split()[0] if summary else ''
    if first in waste_type_map:
        return waste_type_map[first]
    if first in other_categories:
        return []
    raise ValueError(f"Unknown category: {summary!r}")


def fill_summaries(cal):
    """Moved occurrences (RECURRENCE-ID) sometimes have no SUMMARY, use the one of the recurring event."""
    summaries = {}
    for event in cal.walk('VEVENT'):
        if 'RECURRENCE-ID' not in event and 'SUMMARY' in event:
            summaries[str(event['UID'])] = event['SUMMARY']
    for event in cal.walk('VEVENT'):
        if 'SUMMARY' not in event:
            uid = str(event.get('UID'))
            if uid not in summaries:
                raise ValueError(f"Event without SUMMARY and recurring event: {uid}")
            event.add('SUMMARY', summaries[uid])


def zone_rows(year, zone):
    url = ICS_URL.format(year=year, zone=zone)
    log.info(f"Download URL: {url}")
    cal = Calendar.from_ical(dl.download_content(url))
    fill_summaries(cal)
    events = recurring_ical_events.of(cal).between(datetime.date(year, 1, 1), datetime.date(year + 1, 1, 1))
    rows = []
    for event in events:
        col_date = event['DTSTART'].dt
        col_date = col_date.date() if isinstance(col_date, datetime.datetime) else col_date
        for waste_type in waste_types(str(event['SUMMARY']).strip()):
            rows.append({'col_date': col_date.isoformat(), 'waste_type': waste_type})
    if not rows:
        raise ValueError(f"No events found in {url}")
    return rows


def cached_rows(config, year):
    cache_file = (config.get("cache") or {}).get("calendar")
    cache_path = os.path.join(__location__, '..', '..', cache_file)
    if not os.path.exists(cache_path):
        return []
    with open(cache_path, encoding='utf-8') as f:
        return [r for r in csv.DictReader(f) if r['col_date'].startswith(f"{year}-")]


def load_config(muni):
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{muni}.yml')
    return parse_config.load_config(config_path)


try:
    configs = {muni: load_config(muni) for muni in municipalities}
    csv_paths = {muni: os.path.join(__location__, '..', muni, f'{muni}.csv') for muni in municipalities}

    # check if the cache is available, if so skip all steps and use cached file instead
    if all(cache.use_cache(config, "calendar") for config in configs.values()):
        for muni, config in configs.items():
            log.info(f"Load CSV {muni}.csv from {config['cache']['calendar']}...")
            cache.copy_file_from_cache(config['cache']['calendar'], csv_paths[muni])
        sys.exit(0)

    # Riehen and Bettingen have the same date range
    start_date, end_date = parse_config.date_range(configs['riehen'])
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    years = range(start_date.year, (end_date - datetime.timedelta(days=1)).year + 1)

    output_rows = {muni: [] for muni in municipalities}
    for year in years:
        try:
            zones = {zone: zone_rows(year, zone) for zone in (1, 2)}
        except Exception:
            if year > int(str(configs['riehen']['end_date'])[:4]):
                # in refresh mode the end date is extended, the next calendar may not be published yet
                log.info(f"Calendar {year} not available yet")
                continue
            # older calendars are removed from the website, keep their entries from the cache
            log.warning(f"Could not load calendar {year}, use cache instead", exc_info=True)
            for muni, config in configs.items():
                rows = cached_rows(config, year)
                if not rows:
                    raise ValueError(f"No calendar {year} found for {muni} (neither source nor cache)")
                output_rows[muni].extend(rows)
            continue

        for muni, (zip_code, areas) in municipalities.items():
            for zone, area in areas.items():
                for row in zones[zone]:
                    output_rows[muni].append({
                        'region': muni,
                        'area': area,
                        'zip': zip_code,
                        'col_date': row['col_date'],
                        'waste_type': row['waste_type'],
                        'description': '',
                    })

    for muni, rows in output_rows.items():
        unique_rows = {}
        for row in rows:
            if start <= row['col_date'] < end:
                unique_rows.setdefault((row['area'], row['waste_type'], row['col_date']), row)
        rows = sorted(unique_rows.values(), key=lambda r: (r['col_date'], r['area'], r['waste_type']))
        log.info(f"Start writing {muni}.csv ({len(rows)} entries between {start} and {end} (exclusive))")
        csv_file.write_calendar_to_csv(csv_paths[muni], rows)

except Exception:
    log.exception("Error in riehen.py")
    sys.exit(1)
