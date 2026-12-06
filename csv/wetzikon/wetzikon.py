#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import logging
import csv
import time
from datetime import datetime, date, timedelta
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

source = [
    {  # Abfall Kreis 1
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=6570551&calhome=7215088',
        'area': '1',
        'waste_type': 'waste',
    },
    {  # Biogene Abfälle Kreis 1 
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=1343615&calhome=7215088',
        'area': '1',
        'waste_type': 'organic',
    },
    {  # Karton Kreis 1
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=3337955&calhome=7215088',
        'area': '1',
        'waste_type': 'cardboard',
    },
    {  # Häckseldienst Kreis 1
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=13387214&calhome=7215088',
        'area': '1',
        'waste_type': 'chipping_service',
    },
    {  # Grubengut Kreis 1
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=1993665&calhome=7215088',
        'area': '1',
        'waste_type': 'incombustibles',
    },
    {  # Metall Kreis 1
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=2292131&calhome=7215088',
        'area': '1',
        'waste_type': 'metal',
    },
     {  # Papier Kreis 1
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=7772360&calhome=7215088',
        'area': '1',
        'waste_type': 'paper',
    },
     {  # Sonderabfall Kreis 1
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=13299769&calhome=7215088',
        'area': '1',
        'waste_type': 'special',
    },
    {  # Abfall Kreis 2
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=11066413&calhome=7215088',
        'area': '2',
        'waste_type': 'waste',
    },
    {  # Biogene Abfälle Kreis 2 
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=14256533&calhome=7215088',
        'area': '2',
        'waste_type': 'organic',
    },
    {  # Karton Kreis 2
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=3196426&calhome=7215088',
        'area': '2',
        'waste_type': 'cardboard',
    },
    {  # Häckseldienst Kreis 2
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=11850817&calhome=7215088',
        'area': '2',
        'waste_type': 'chipping_service',
    },
    {  # Grubengut Kreis 2
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=10531990&calhome=7215088',
        'area': '2',
        'waste_type': 'incombustibles',
    },
    {  # Metall Kreis 2
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=1240817&calhome=7215088',
        'area': '2',
        'waste_type': 'metal',
    },
     {  # Papier Kreis 2
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=815845&calhome=7215088',
        'area': '2',
        'waste_type': 'paper',
    },
    {  # Sonderabfall Kreis 2
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=3311361&calhome=7215088',
        'area': '2',
        'waste_type': 'special',
    },
    {  # Abfall Kreis 3
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=8637784&calhome=7215088',
        'area': '3',
        'waste_type': 'waste',
    },
    {  # Biogene Abfälle Kreis 3 
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=9413633&calhome=7215088',
        'area': '3',
        'waste_type': 'organic',
    },
    {  # Karton Kreis 3
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=8165260&calhome=7215088',
        'area': '3',
        'waste_type': 'cardboard',
    },
    {  # Häckseldienst Kreis 3
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=12460691&calhome=7215088',
        'area': '3',
        'waste_type': 'chipping_service',
    },
    {  # Grubengut Kreis 3
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=793300&calhome=7215088',
        'area': '3',
        'waste_type': 'incombustibles',
    },
    {  # Metall Kreis 3
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=12639558&calhome=7215088',
        'area': '3',
        'waste_type': 'metal',
    },
     {  # Papier Kreis 3
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=1518902&calhome=7215088',
        'area': '3',
        'waste_type': 'paper',
    },
     {  # Sonderabfall Kreis 3
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=6292302&calhome=7215088',
        'area': '3',
        'waste_type': 'special',
    },
    {  # Abfall Kreis 4
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=10360829&calhome=7215088',
        'area': '4',
        'waste_type': 'waste',
    },
    {  # Biogene Abfälle Kreis 4 
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=5862926&calhome=7215088',
        'area': '4',
        'waste_type': 'organic',
    },
    {  # Karton Kreis 4
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=2013902&calhome=7215088',
        'area': '4',
        'waste_type': 'cardboard',
    },
    {  # Häckseldienst Kreis 4
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=6503446&calhome=7215088',
        'area': '4',
        'waste_type': 'chipping_service',
    },
    {  # Grubengut Kreis 4
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=13669829&calhome=7215088',
        'area': '4',
        'waste_type': 'incombustibles',
    },
    {  # Metall Kreis 4
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=2677237&calhome=7215088',
        'area': '4',
        'waste_type': 'metal',
    },
     {  # Papier Kreis 4
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=16272043&calhome=7215088',
        'area': '4',
        'waste_type': 'paper',
    },
    {  # Sonderabfall Kreis 4
        'url': 'https://m.wetzikon.ch/appl/ical.php?apid=10819498&calhome=7215088',
        'area': '4',
        'waste_type': 'special',
    },
]

ignore_entries = []

try:
    # iCal Download URL
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'wetzikon.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'wetzikon.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV wetzikon.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path) 
        sys.exit(0)

    # the ICS feeds only contain entries from today on, past collections are removed.
    # Keep all entries before today from the previous cache file and add the feeds from today on.
    cutoff = date.today().isoformat()
    output_rows = []
    cache_loaded = False
    if cache_config and cache_config.get("calendar"):
        cache_path = os.path.join(__location__, '..', '..', cache_config["calendar"])
        if os.path.exists(cache_path):
            with open(cache_path, encoding='utf-8') as f:
                old_rows = [r for r in csv.DictReader(f) if r['col_date'] < cutoff]
            log.info(f"Keep {len(old_rows)} entries before {cutoff} from {cache_config['calendar']}")
            output_rows.extend(old_rows)
            cache_loaded = True
        else:
            log.warning(f"Cache file {cache_path} not found, entries before {cutoff} will be missing")

    start_date, end_date = parse_config.date_range(config)
    for data in source:
        zone = data['area']
        wt_config = data['waste_type']
        # iCal Download URL
        cal_path = os.path.join(__location__, f'wetzikon_calendar_{zone}_{wt_config}.ics')

        print(f"Download URL: {data['url']}")
        dl.download_file(data['url'], cal_path)

        events = parse_ics.parse_file(cal_path, start_date, end_date)
        for event in events:
            log.debug(event)
            if 'summary' not in event or not event['summary']:
                continue

            if event['summary'] in ignore_entries:
                continue

            col_date = event['start_date'].date().isoformat()
            if cache_loaded and col_date < cutoff:
                # older entries are taken from the cache
                continue

            try:
                out = {
                    'region': 'wetzikon',
                    'area': zone,
                    'zip': '8620',
                    'col_date': col_date,
                    'waste_type': wt_config,
                    'description': '',
                }
                output_rows.append(out)
            except KeyError:
                print(f"ERROR: could not map {event['summary']}", file=sys.stderr)
                raise
        time.sleep(20)

    # only keep entries within start_date/end_date of the config (in refresh mode the end date is extended)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    unique_rows = {}
    for row in output_rows:
        if start <= row['col_date'] < end:
            unique_rows.setdefault((row['area'], row['waste_type'], row['col_date']), row)
    log.info(f"Keep {len(unique_rows)} of {len(output_rows)} entries between {start} and {end} (exclusive)")

    log.info("Start writing wetzikon.csv")
    csv_file.write_calendar_to_csv(csv_path, list(unique_rows.values()))

except Exception:
    log.exception("Error in wetzikon.py")
    sys.exit(1)
