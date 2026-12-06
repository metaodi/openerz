#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import logging
from datetime import datetime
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

# one ICS per zone and year (2027: links "ICS-File Kreis X" on https://www.uster.ch/entsorgung/3849)
source = {
    '1': {
        'urls': [
            'https://www.uster.ch/_rtr/publikation_595463',  # 2026
            'https://www.uster.ch/_rte/publikation/648397',  # 2027
        ],
    },
    '2': {
        'urls': [
            'https://www.uster.ch/_rtr/publikation_595469',  # 2026
            'https://www.uster.ch/_rte/publikation/648400',  # 2027
        ],
    },
    '3': {
        'urls': [
            'https://www.uster.ch/_rtr/publikation_595475',  # 2026
            'https://www.uster.ch/_rte/publikation/648403',  # 2027
        ],
    },
    '4': {
        'urls': [
            'https://www.uster.ch/_doc/6422570',  # 2026
            'https://www.uster.ch/_rte/publikation/648406',  # 2027
        ],
    },
}

# Häcksel dates 2027 are missing in the ICS files, taken from the PDF calendars
# "Entsorgungskalender 2027 Kreis X" on https://www.uster.ch/entsorgung/3849
extra_events = {
    'chipping_service': {
        '1': ['2027-02-16', '2027-05-04', '2027-09-07', '2027-11-02'],
        '2': ['2027-02-23', '2027-05-11', '2027-09-14', '2027-11-09'],
        '3': ['2027-03-02', '2027-05-18', '2027-09-21', '2027-11-16'],
        '4': ['2027-02-16', '2027-05-04', '2027-09-07', '2027-11-02'],
    },
}

waste_type_map = {
    'Kleidersammlung': 'textile',
    'Textilsammlung': 'textile',
    'Textilien': 'textile',
    'Kehricht': 'waste',
    'Grüngut': 'organic',
    'Metallsammlung': 'metal',
    'Metall': 'metal',
    'Papiersammlung': 'paper',
    'Papier': 'paper',
    'Kartonsammlung': 'cardboard',
    'Karton': 'cardboard',
    'Sonderabfallsammlung': 'special',
    'Sonderabfall': 'special',
    'Häcksel': 'chipping_service',
}

def waste_type(in_type):
    try:
        return waste_type_map[in_type]
    except KeyError:
        # try to match the first word
        m = re.match(r'(?P<first>[\w]*)(?P<rest>.*)?', in_type)
        if not m:
            raise
        return waste_type_map[m['first']]


try:
    # iCal Download URL
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'uster.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, f'uster.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV uster.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path) 
        sys.exit(0)

    output_rows = []
    start_date, end_date = parse_config.date_range(config)
    for zone, data in source.items():
        for i, url in enumerate(data['urls']):
            log.info(f"Download URL: {url}")
            cal_path = os.path.join(__location__, f'uster_calendar_{zone}_{i}.ics')
            dl.download_file(url, cal_path)

            events = parse_ics.parse_file(cal_path, start_date, end_date)
            for event in events:
                if 'summary' not in event or not event['summary']:
                    continue
                out = {
                    'region': 'uster',
                    'area': zone,
                    'zip': '8610',
                    'col_date': event['start_date'].date().isoformat(),
                    'waste_type': waste_type(event.get('summary', '')),
                    'description': '',
                }
                output_rows.append(out)

    for extra_type, zones in extra_events.items():
        for zone, dates in zones.items():
            for date in dates:
                if not (start_date.date().isoformat() <= date < end_date.date().isoformat()):
                    continue
                output_rows.append({
                    'region': 'uster',
                    'area': zone,
                    'zip': '8610',
                    'col_date': date,
                    'waste_type': extra_type,
                    'description': '',
                })

    log.info("Start writing uster.csv")
    csv_file.write_calendar_to_csv(csv_path, output_rows)

except Exception:
    log.exception("Error in uster.py")
    sys.exit(1)
