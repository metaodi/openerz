#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points of Mendrisio from recycling-map.ch.

The calendar of the city (Calendario ecologico) refers to recycling-map.ch for the collection points in the
quartieri, mendrisio.ch blocks automated requests. As in csv/biel/biel_stationen.py the list of all collection
points (api/collection-points/data) has no municipality, it is read from the detail page of each candidate
(one request after the other, with a pause).

Not run by generate_csvs.sh: run it manually to update csv/mendrisio/mendrisio_stationen.csv.

Usage:
  uv run csv/mendrisio/mendrisio_stationen.py
"""
import html
import json
import logging
import os
import re
import sys
import time

from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy.stations import RECYCLING_MAP_MATERIALS


__location__ = os.path.realpath(
    os.path.join(
        os.getcwd(),
        os.path.dirname(__file__)
    )
)

log = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)

BASE_URL = 'https://recycling-map.ch'
# municipal collection points (shops, e.g. for PET or batteries, have cp_type 2)
MUNICIPAL = 1
# bounding box of Mendrisio (with parts of the neighbouring municipalities)
BBOX = {'lat': (45.83, 45.92), 'lng': (8.92, 9.03)}
# seconds between two requests
PAUSE = 1.5

# community on recycling-map.ch -> region
regions = {
    'Mendrisio': 'mendrisio',
}

materials = RECYCLING_MAP_MATERIALS


def detail(point_id):
    text = dl.download(f"{BASE_URL}/de/sammelstellen/{point_id}")
    m = re.search(r'data-page="([^"]*)"', text)
    if not m:
        raise ValueError(f"No data in detail page of {point_id}")
    return json.loads(html.unescape(m.group(1)))['props']['collecting_point']


def candidates():
    points = dl.jsondownload(f"{BASE_URL}/api/collection-points/data")
    log.info(f"{len(points)} collection points on recycling-map.ch")
    all_slugs = set().union(*materials.values())
    for p in points:
        slugs = {m['slug'] for m in p.get('materials') or []}
        if (
            p.get('cp_type') == MUNICIPAL
            and p.get('active')
            and BBOX['lat'][0] <= p['lat'] <= BBOX['lat'][1]
            and BBOX['lng'][0] <= p['lng'] <= BBOX['lng'][1]
            and slugs & all_slugs
        ):
            yield p


def station(point):
    city = point.get('city') or {}
    region = regions.get(city.get('community'))
    if not region:
        return None
    slugs = {m['slug'] for m in point.get('materials') or []}
    name = (point.get('name') or '').strip()
    street = (point.get('street') or '').strip()
    address = ', '.join(x for x in [street, f"{city.get('zip', '')} {city.get('name', '')}".strip()] if x)
    types = {t: bool(slugs & s) for t, s in materials.items()}
    return {
        'region': region,
        'zip': int(city['zip']) if city.get('zip') else '',
        'name': name,
        **types,
        'description': address,
    }


def main():
    points = list(candidates())
    log.info(f"Read the municipality of {len(points)} candidates")
    details = []
    for p in points:
        time.sleep(PAUSE)
        details.append(detail(p['id']))

    stations = {}
    for point in details:
        s = station(point)
        if s:
            stations.setdefault(s['region'], []).append(s)

    for region in sorted(set(regions.values())):
        rows = sorted(stations.get(region, []), key=lambda s: (s['name'].lower(), s['description']))
        if not rows:
            log.warning(f"{region}: no stations")
            continue
        path = os.path.join(__location__, '..', region, f'{region}_stationen.csv')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        csv_file.write_station_to_csv(path, rows)
        log.info(f"{region}: {len(rows)} stations")


try:
    main()
except Exception:
    log.exception("Error in mendrisio_stationen.py")
    sys.exit(1)
