#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (Ökihöfe, Wertstoffsammelstellen) of the REAL municipalities from recycling-map.ch.

REAL (https://real-luzern.ch/abfall/sammelstellen/) refers to the recycling map for its about 100
collection points. The list of all collection points (api/collection-points/data) has no municipality,
it is read from the detail page of each candidate (municipal collection points near Luzern).

Not run by generate_csvs.sh: run it manually to update csv/<region>/<region>_stationen.csv.

Usage:
  uv run csv/real/real_stationen.py
"""
import html
import json
import logging
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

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
# bounding box of the REAL municipalities (Schwarzenberg/Malters in the west, Vitznau in the east)
BBOX = {'lat': (46.97, 47.20), 'lng': (8.10, 8.53)}
WORKERS = 4

# community on recycling-map.ch -> region
regions = {
    'Adligenswil': 'adligenswil',
    'Buchrain': 'buchrain',
    'Dierikon': 'dierikon',
    'Dietwil': 'dietwil',
    'Ebikon': 'ebikon',
    'Emmen': 'emmen',
    'Gisikon': 'gisikon',
    'Greppen': 'weggis',
    'Honau': 'root',
    'Horw': 'horw',
    'Inwil': 'inwil',
    'Kriens': 'kriens',
    'Luzern': 'luzern',
    'Malters': 'malters',
    'Meggen': 'meggen',
    'Meierskappel': 'meierskappel',
    'Root': 'root',
    'Rothenburg': 'rothenburg',
    'Schwarzenberg': 'schwarzenberg',
    'Udligenswil': 'udligenswil',
    'Vitznau': 'vitznau',
    'Weggis': 'weggis',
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
    # some places have no community, e.g. "Luzern Littau" or "Luzern Reussbühl"
    community = city.get('community') or (city.get('name') or '').split(' ')[0]
    region = regions.get(community)
    if not region:
        return None
    slugs = {m['slug'] for m in point.get('materials') or []}
    name = (point.get('name') or '').strip()
    street = (point.get('street') or '').strip()
    if point.get('name_add_street') and street and street not in name:
        name = f"{name} {street}"
    address = ', '.join(x for x in [street, f"{city.get('zip', '')} {city.get('name', '')}".strip()] if x)
    types = {t: bool(slugs & s) for t, s in materials.items()}
    if re.match(r'(Ökihof|Recyclingcenter)\b', name):
        # according to the Merkblatt Ökihöfe REAL all Ökihöfe and the Recyclingcenter take
        # oil, glass, metal and textiles (recycling-map.ch misses oil for some of them)
        # the other types are only known if they are listed there
        types = {
            t: True if t in ('oil', 'glass', 'metal', 'textile') or listed else ''
            for t, listed in types.items()
        }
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
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        details = list(pool.map(lambda p: detail(p['id']), points))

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
    log.exception("Error in real_stationen.py")
    sys.exit(1)
