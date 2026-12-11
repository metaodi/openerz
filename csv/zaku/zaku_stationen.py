#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points of the municipalities of the canton of Uri (ZAKU) from recycling-map.ch.

ZAKU runs the Sammelstelle Eielen (Attinghausen) and about 50 unattended collection points in the
municipalities (https://www.zaku.ch/bringen/gemeinde-sammelstellen), the page links to recycling-map.ch.
The list of all collection points of recycling-map.ch (api/collection-points/data) has no municipality,
it is read from the detail page of each candidate, as in csv/zeba/zeba_stationen.py.

Not run by generate_csvs.sh: run it manually to update csv/<region>/<region>_stationen.csv.

Usage:
  uv run csv/zaku/zaku_stationen.py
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
# collection points of cp_type 2 which are listed in the leaflets (Infoblatt) of ZAKU
ADDITIONAL = {
    631370,  # Baldini Transport + Recycling, Altdorf
    631376,  # Zimmermann Umweltlogistik AG, Altdorf
    636668,  # Ziegler Recycling AG, Erstfeld
    644312,  # Schanz, Seedorf
    636945,  # Bei Altersheim (textiles), Flüelen
    648790,  # Lidl (textiles), Flüelen
    644007,  # Landi (textiles), Schattdorf
}
# bounding box of the canton of Uri
BBOX = {'lat': (46.52, 47.02), 'lng': (8.38, 8.95)}
WORKERS = 4

# community on recycling-map.ch -> region
regions = {
    'Altdorf (UR)': 'altdorf-ur',
    'Andermatt': 'andermatt',
    'Attinghausen': 'attinghausen',
    'Bürglen (UR)': 'buerglen-ur',
    'Erstfeld': 'erstfeld',
    'Flüelen': 'flueelen',
    'Göschenen': 'goeschenen',
    'Gurtnellen': 'gurtnellen',
    'Hospental': 'hospental',
    'Isenthal': 'isenthal',
    'Realp': 'realp',
    'Schattdorf': 'schattdorf',
    'Seedorf (UR)': 'seedorf-ur',
    'Seelisberg': 'seelisberg',
    'Silenen': 'silenen',
    'Sisikon': 'sisikon',
    'Spiringen': 'spiringen',
    'Unterschächen': 'unterschaechen',
    'Wassen': 'wassen',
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
    region = regions.get(city.get('community'))
    if not region:
        return None
    slugs = {m['slug'] for m in point.get('materials') or []}
    name = (point.get('name') or '').strip()
    street = (point.get('street') or '').strip()
    if point.get('name_add_street') and street and street not in name:
        name = f"{name} {street}"
    # the name of a city has the canton as suffix to distinguish places of the same name
    city_name = (city.get('name') or '').removesuffix(' UR')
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
    log.exception("Error in zaku_stationen.py")
    sys.exit(1)
