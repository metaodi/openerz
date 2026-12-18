#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import io
import sys
import json
import logging
import zipfile
from datetime import timedelta
from openerzpy import csv_file
from openerzpy import download as dl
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
# Sammelstellen: Geodatensatz https://data.stadt-zuerich.ch/dataset/geo_sammelstelle
# (Ersatz für die eingestellten CSVs entsorgungskalender_sammelstellen_<Jahr>.csv).
# Attribute (Ebene POI_SAMMELSTELLE_VIEW, siehe geocat.ch da0108f9-d3b8-48cb-9e22-a85fb7dd17d6):
# NAME (Standort, z.B. "Idaplatz 4 WST 33 UFC"), ADRESSE (nächste Hausadresse), PLZ, GLAS/METALL/OEL/TEXTILIEN ("X" oder leer).
station_urls = [
    "https://www.ogd.stadt-zuerich.ch/wfs/geoportal/Sammelstelle"
    "?service=WFS&version=1.1.0&request=GetFeature&outputFormat=GeoJSON&typename=poi_sammelstelle_view",
    "https://www.stadt-zuerich.ch/geodaten/download/Sammelstelle?format=10009",
]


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
def load_geojson(content):
    """
    Parse the GeoJSON of the stations. The download may be packed as ZIP.
    """
    if content[:2] == b'PK':
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            names = [n for n in z.namelist() if n.lower().endswith(('.json', '.geojson'))]
            if not names:
                raise Exception(f"No JSON file in ZIP: {z.namelist()}")
            content = z.read(names[0])
    return json.loads(content.decode('utf-8-sig'))


def download_stations():
    errors = []
    for url in station_urls:
        log.info(f"Get stations from {url}")
        try:
            data = load_geojson(dl.download_content(url))
            features = data.get('features') or []
            if features:
                return features
            errors.append(f"{url}: no features")
        except Exception as e:
            log.warning(f"Could not load stations from {url}: {e}")
            errors.append(f"{url}: {e}")
    raise Exception(f"No station data found: {errors}")


def is_set(value):
    return str(value or '').strip().lower() in ('x', '1', 'true', 'ja')


def clean(value):
    return ' '.join(str(value or '').split())


def station_rows(features):
    output_rows = []
    for feature in features:
        # attribute names are upper case in the metadata, the export may use lower case
        props = {k.upper(): v for k, v in (feature.get('properties') or {}).items()}
        # NAME is the location as used so far (e.g. "Bertastrasse vis à vis 59 WST 36 UFC"),
        # ADRESSE only the nearest building address
        name = clean(props.get('NAME')) or clean(props.get('ADRESSE'))
        if not name or name == '.':
            continue
        new_row = {
            'region': 'zurich',
            'zip': int(float(props['PLZ'])),
            'name': name,
            'oil': is_set(props.get('OEL')),
            'glass': is_set(props.get('GLAS')),
            'metal': is_set(props.get('METALL')),
            'textile': is_set(props.get('TEXTILIEN')),
            'description': '',
        }
        if not any(new_row[t] for t in ('oil', 'glass', 'metal', 'textile')):
            continue
        output_rows.append(new_row)
    output_rows.sort(key=lambda r: (r['zip'], r['name']))
    return output_rows


def station_csv():
    csv_path = os.path.join(__location__, 'zurich_stationen.csv')
    try:
        output_rows = station_rows(download_stations())
    except Exception as e:
        # the geodata servers of the city are not always reachable (e.g. from GitHub Actions):
        # keep the cached stations, so that the calendar is still refreshed
        if not (cache_config or {}).get("station"):
            raise
        log.warning(f"Stations could not be loaded, using cache {cache_config['station']}: {e}")
        cache.copy_file_from_cache(cache_config["station"], csv_path)
        return
    log.info("Start writing zurich_stationen.csv")
    csv_file.write_station_to_csv(csv_path, output_rows)


try:
    if not calendar_loaded:
        calendar_csv()
    if not station_loaded:
        station_csv()
except Exception:
    log.exception("Error in zurich.py")
    sys.exit(1)
