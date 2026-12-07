#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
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

# Schlieren publiziert die Sammeltage in der Gemeinde-App (https://m.schlieren.ch, Kategorie "Sammeltage",
# apid=1450857). Jede Kategorie hat ein ICS unter /appl/ical.php?apid=<id>.
# Die Feeds enthalten nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
ICS_URL = 'https://m.schlieren.ch/appl/ical.php?apid={apid}'

# apid: (area, waste types)
# Sperrgut wird zusammen mit dem Hauskehricht abgeholt.
sources = {
    1389938: ('West', ['waste', 'bulky_goods']),  # Hauskehricht West
    5589326: ('Ost', ['waste', 'bulky_goods']),  # Hauskehricht Ost
    5834427: ('West', ['organic']),  # Bioabfälle West
    16251435: ('Ost', ['organic']),  # Bioabfälle Ost
    887459: ('West', ['cardboard']),  # Karton West
    8043885: ('Ost', ['cardboard']),  # Karton Ost
    15455943: ('', ['paper']),  # Papiersammlung
    1609765: ('', ['special']),  # Sonderabfall
}


def rows_for_feed(apid, area, waste_types):
    url = ICS_URL.format(apid=apid)
    log.info(f"Download URL: {url}")
    # only VEVENTs are used, the VTIMEZONE contains DTSTARTs as well
    cal = Calendar.from_ical(dl.download_content(url))
    rows = []
    for event in cal.walk('VEVENT'):
        col_date = event['DTSTART'].dt
        col_date = col_date.date() if hasattr(col_date, 'date') else col_date
        for waste_type in waste_types:
            rows.append({
                'region': 'schlieren',
                'area': area,
                'zip': '8952',
                'col_date': col_date.isoformat(),
                'waste_type': waste_type,
                'description': '',
            })
    if not rows:
        raise ValueError(f"No events found in {url}")
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'schlieren.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'schlieren.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV schlieren.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    new_rows = []
    for apid, (area, waste_types) in sources.items():
        new_rows.extend(rows_for_feed(apid, area, waste_types))

    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing schlieren.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in schlieren.py")
    sys.exit(1)
