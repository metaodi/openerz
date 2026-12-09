#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points of the A-Region municipalities (Appenzell, St. Gallen) from recycling-map.ch.

The map of the A-Region app (https://www.a-region.ch) has no collection points, the calendar regions
of csv/a-region/a-region.py use the municipal collection points of https://recycling-map.ch instead.
The list of all collection points (api/collection-points/data) has no municipality, it is read from
the detail page of each candidate (municipal collection points in eastern Switzerland with oil, glass,
metal or textiles).

Not run by generate_csvs.sh: run it manually to update csv/<region>/<region>_stationen.csv.

Usage:
  uv run csv/a-region/a-region_stationen.py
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
# bounding box of the A-Region (Waldkirch in the west, Thal and Lutzenberg in the east)
BBOX = {'lat': (47.2, 47.6), 'lng': (9.0, 9.8)}
WORKERS = 4

# community on recycling-map.ch -> region
regions = {
    'Andwil (SG)': 'andwil',
    'Appenzell': 'appenzell',
    'Gonten': 'appenzell',
    'Schlatt-Haslen': 'appenzell',
    'Schwende-Rüte': 'appenzell',
    'Berg (SG)': 'berg-sg',
    'Bühler': 'buehler',
    'Eggersriet': 'eggersriet',
    'Gais': 'gais',
    'Gaiserwald': 'gaiserwald',
    'Goldach': 'goldach',
    'Grub (AR)': 'grub-ar',
    'Häggenschwil': 'haeggenschwil',
    'Heiden': 'heiden',
    'Herisau': 'herisau',
    'Horn': 'horn',
    'Hundwil': 'hundwil',
    'Lutzenberg': 'lutzenberg',
    'Mörschwil': 'moerschwil',
    'Muolen': 'muolen',
    'Rehetobel': 'rehetobel',
    'Rorschach': 'rorschach',
    'Rorschacherberg': 'rorschacherberg',
    'Schönengrund': 'schoenengrund',
    'Schwellbrunn': 'schwellbrunn',
    'Speicher': 'speicher',
    'Stein (AR)': 'stein-ar',
    'Teufen (AR)': 'teufen',
    'Thal': 'thal',
    'Trogen': 'trogen',
    'Tübach': 'tuebach',
    'Untereggen': 'untereggen',
    'Urnäsch': 'urnaesch',
    'Wald (AR)': 'wald-ar',
    'Waldkirch': 'waldkirch',
    'Waldstatt': 'waldstatt',
    'Wittenbach': 'wittenbach',
    'Wolfhalden': 'wolfhalden',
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
    log.exception("Error in a-region_stationen.py")
    sys.exit(1)
