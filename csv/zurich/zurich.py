#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import csv
import sys
import logging
from datetime import timedelta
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

config_path = os.path.join(__location__, "..", "..", "config", "regions", "zurich.yml")
config = parse_config.load_config(config_path)

# check if the cache is available, if so skip all steps and use cached file instead
calendar_loaded = False
station_loaded = False
cache_config = config.get("cache")
if cache.use_cache(config, "calendar"):
    log.info(f"Load CSV zurich.csv from {cache_config['calendar']}...")
    calendar_path = os.path.join(__location__, 'zurich.csv')
    cache.copy_file_from_cache(cache_config["calendar"], calendar_path) 
    calendar_loaded = True

if cache.use_cache(config, "station"):
    log.info(f"Load CSV zurich_stationen.csv from {cache_config['station']}...")
    station_path = os.path.join(__location__, 'zurich_stationen.csv')
    cache.copy_file_from_cache(cache_config["station"], station_path) 
    station_loaded = True

# The data is published as one CSV per year and waste type.
# The years are taken from start_date/end_date of the config. In refresh mode (OPENERZ_REFRESH=1)
# date_range() extends the end date, so that the data of the next year is included if already published.
start_date, end_date = parse_config.date_range(config)
config_end_year = int(str(config['end_date'])[:4])
years = list(range(start_date.year, (end_date - timedelta(days=1)).year + 1))
required_years = [y for y in years if y <= config_end_year]

base_url = "https://data.stadt-zuerich.ch/dataset"
waste_sources = [
    {
        "waste_type": 'organic',
        "url": base_url + "/entsorgungskalender_bioabfall/download/entsorgungskalender_bioabfall_{year}.csv",
    },
    {
        "waste_type": 'mobile',
        "url": base_url + "/entsorgungskalender_mobiler_recyclinghof/download/mobiler_recyclinghof_{year}.csv",
    },
    {
        "waste_type": 'cardboard',
        "url": base_url + "/entsorgungskalender_karton/download/entsorgungskalender_karton_{year}.csv",
    },
    {
        "waste_type": 'waste',
        "url": base_url + "/entsorgungskalender_kehricht/download/entsorgungskalender_kehricht_{year}.csv",
    },
    {
        "waste_type": 'paper',
        "url": base_url + "/entsorgungskalender_papier/download/entsorgungskalender_papier_{year}.csv",
    },
    {
        "waste_type": 'special',
        "url": base_url + "/entsorgungskalender_sonderabfall/download/entsorgungskalender_sonderabfall_{year}.csv",
    },
]
station_url = base_url + "/entsorgungskalender_sammelstellen/download/entsorgungskalender_sammelstellen_{year}.csv"


def read_year_csv(url_template, year, optional=False):
    """
    Read the CSV of a year. Returns None if the CSV of an optional year
    (not part of the config, only checked in refresh mode, or optional=True)
    is not available yet.
    """
    url = url_template.format(year=year)
    log.info(f"Get CSV from {url}")
    try:
        return list(csv_file.read_csv_from_url(url, encoding='utf-8-sig'))
    except Exception as e:
        if year in required_years and not optional:
            raise
        log.warning(f"Data for {year} not available yet ({url}): {e}")
        return None


# Abfuhrtermine
def calendar_csv():
    output_rows = []
    for year in years:
        for source in waste_sources:
            waste_type = source['waste_type']
            rows = read_year_csv(source['url'], year)
            if rows is None:
                continue
            for row in rows:
                out = {
                    'region': 'zurich',
                    'area': int(row['PLZ']),
                    'zip': int(row['PLZ']),
                    'col_date': row['Abholdatum'],
                    'waste_type': waste_type,
                    'station': row.get('Station', ''),
                    'description': '',
                }
                output_rows.append(out)

    log.info("Start writing zurich.csv")
    csv_path = os.path.join(__location__, 'zurich.csv')
    csv_file.write_calendar_to_csv(csv_path, output_rows)


# Recyclingstationen
def station_csv():
    # use the station list of the most recent year that is available.
    # The stations hardly change, so a missing list of a required year is not an error
    # (the city often publishes it later than the calendar data).
    rows = None
    for year in sorted(years, reverse=True):
        rows = read_year_csv(station_url, year, optional=True)
        if rows is not None:
            break
    if rows is None:
        raise Exception(f"No station CSV found for {years}")

    output_rows = []
    for row in rows:
        if not row["Station"] or row["Station"] == '.':
            continue
        new_row = {
            'region': 'zurich',
            'zip': int(row['PLZ']),
            'name': row['Station'],
            'oil': (row['Oel'] == 'x'),
            'metal': (row['Metall'] == 'x'),
            'glass': (row['Glas'] == 'x'),
            'textile': (row['Textilien'] == 'x'),
            'description': '',
        }
        output_rows.append(new_row)

    log.info("Start writing zurich_stationen.csv")
    csv_path = os.path.join(__location__, 'zurich_stationen.csv')
    csv_file.write_station_to_csv(csv_path, output_rows)


try:
    if not calendar_loaded:
        calendar_csv()
    if not station_loaded:
        station_csv()
except Exception:
    log.exception("Error in zurich.py")
    sys.exit(1)
