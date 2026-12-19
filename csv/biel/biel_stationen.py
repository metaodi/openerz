#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points of Biel/Bienne from recycling-map.ch.

biel-bienne.ch blocks automated requests, the collection points (Quartiersammelstellen for glass, metal and
textiles, Werkhof) are taken from recycling-map.ch as in csv/zaku/zaku_stationen.py: the list of all collection
points (api/collection-points/data) has no municipality, it is read from the detail page of each candidate.

Not run by generate_csvs.sh: run it manually to update csv/biel/biel_stationen.csv.

Usage:
  uv run csv/biel/biel_stationen.py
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
ADDITIONAL = set()
# bounding box of Biel/Bienne
BBOX = {'lat': (47.10, 47.18), 'lng': (7.18, 7.33)}
WORKERS = 4

# community on recycling-map.ch -> region
regions = {
    'Biel/Bienne': 'biel',
}
# points in Biel have no community on recycling-map.ch, only the name of the place (Magglingen is part of Biel)
places = {
    'Biel / Bienne': 'biel',
    'Magglingen / Macolin': 'biel',
}

# materials (slug on recycling-map.ch) of the station types of OpenERZ
materials = {
    'oil': {'altoel'},
    'glass': {'glas'},
    'metal': {'aluminium', 'stahlblech', 'metalle'},
    'textile': {'textilien'},
}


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
            (p.get('cp_type') == MUNICIPAL or p['id'] in ADDITIONAL)
            and p.get('active')
            and BBOX['lat'][0] <= p['lat'] <= BBOX['lat'][1]
            and BBOX['lng'][0] <= p['lng'] <= BBOX['lng'][1]
            and slugs & all_slugs
        ):
            yield p


def station(point):
    city = point.get('city') or {}
    region = regions.get(city.get('community')) or places.get(city.get('name'))
    if not region:
        return None
    slugs = {m['slug'] for m in point.get('materials') or []}
    name = (point.get('name') or '').strip()
    street = (point.get('street') or '').strip()
    if point.get('name_add_street') and street and street not in name:
        name = f"{name} {street}"
    # the name of a city has the canton as suffix to distinguish places of the same name
    city_name = (city.get('name') or '').removesuffix(' BE')
    address = ', '.join(x for x in [street, f"{city.get('zip', '')} {city_name}".strip()] if x)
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
    log.exception("Error in biel_stationen.py")
    sys.exit(1)
