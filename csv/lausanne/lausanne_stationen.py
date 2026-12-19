#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (Écopoints) of Lausanne.

The app of the city (https://www.lausanne.ch/calendrier-des-dechets) lists the fixed Écopoints with name, accepted
materials (`kinds`) and coordinates (`fix-recycling-point`, no zip code, no glass). The zip code comes from the
Amtliches Ortschaftenverzeichnis of swisstopo (identify at the coordinates).

Not included: the six déchèteries (fix-recycling-center, the app lists only the opening hours, not the materials;
Malley is in Renens) and the mobile déchèteries.

Not run by generate_csvs.sh: run it manually to update csv/lausanne/lausanne_stationen.csv.

Usage:
  uv run csv/lausanne/lausanne_stationen.py
"""
import logging
import os
import re
import sys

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

CONFIG_URL = 'https://www.lausanne.ch/apps/ramassage/webview/mobile/ramassage-web.php'
IDENTIFY_URL = (
    'https://api3.geo.admin.ch/rest/services/api/MapServer/identify'
    '?geometry={lng},{lat}&geometryType=esriGeometryPoint&sr=4326'
    '&layers=all:ch.swisstopo-vd.ortschaftenverzeichnis_plz&tolerance=0'
    '&mapExtent=6,46,7,47&imageDisplay=100,100,96&returnGeometry=false'
)
REGION = 'lausanne'


def clean(text):
    # the names are used as published (partly in capital letters)
    return re.sub(r'\s+', ' ', text).strip()


def zip_code(lat, lng):
    data = dl.jsondownload(IDENTIFY_URL.format(lat=lat, lng=lng))
    results = data.get('results') or []
    return int(results[0]['attributes']['plz']) if results else ''


def station(point):
    kinds = {k.strip() for k in point['kinds'].split(',')}
    types = {
        'oil': 'huiles' in kinds,
        'glass': False,
        'metal': bool(kinds & {'alu', 'fer blanc'}),
        'textile': 'textiles' in kinds,
    }
    if not any(types.values()):
        return None
    name = clean(point['name'])
    return {
        'region': REGION,
        'zip': zip_code(point['latitude'], point['longitude']),
        'name': f"Écopoint {name}",
        **types,
        'description': f"Écopoint, Lausanne ({', '.join(sorted(kinds))})",
    }


def main():
    conf = dl.jsondownload(CONFIG_URL)
    points = conf['fix-recycling-point']
    log.info(f"{len(points)} Écopoints")
    rows = [s for s in (station(p) for p in points) if s]
    rows.sort(key=lambda s: (s['name'].lower(), s['description']))
    path = os.path.join(__location__, f'{REGION}_stationen.csv')
    csv_file.write_station_to_csv(path, rows)
    log.info(f"{REGION}: {len(rows)} stations")


try:
    main()
except Exception:
    log.exception("Error in lausanne_stationen.py")
    sys.exit(1)
