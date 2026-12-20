#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (Déchèterie, Ecopoints) of La Chaux-de-Fonds.

MEMODéchets lists the points on the page "Points de collectes" of a zone
(https://www.memodechets.ch/MemoDechets/PointsDeCollectes/La-Chaux-de-Fonds-Zone-I, the list is the same for all
zones): type, name, accepted materials (alt text of the icons) and coordinates (Leaflet markers in the page).
The page has no address and no zip code. Both come from swisstopo (identify at the coordinates): the zip code from the
Amtliches Ortschaftenverzeichnis, the address of the nearest building (GWR, about 20 m) as "near ...".

Only points with oil, glass, metal (Aluminium et boîtes de conserve, Ferraille) or textiles are included.
The déchèterie Intercommunale du Crêt-du-Locle is in Le Locle (zip code 2400), but serves La Chaux-de-Fonds.

Not run by generate_csvs.sh: run it manually to update csv/la-chaux-de-fonds/la-chaux-de-fonds_stationen.csv.

Usage:
  uv run csv/la-chaux-de-fonds/la-chaux-de-fonds_stationen.py
"""
import html
import logging
import os
import re
import sys
import time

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

REGION = 'la-chaux-de-fonds'
POINTS_URL = 'https://www.memodechets.ch/MemoDechets/PointsDeCollectes/La-Chaux-de-Fonds-Zone-I'
IDENTIFY_URL = (
    'https://api3.geo.admin.ch/rest/services/api/MapServer/identify'
    '?geometry={lng},{lat}&geometryType=esriGeometryPoint&sr=4326'
    '&layers=all:{layer}&tolerance={tolerance}'
    '&mapExtent={west},{south},{east},{north}&imageDisplay=100,100,96&returnGeometry=false'
)
PAUSE = 0.3

OIL = {'Huiles minérales et végétales'}
GLASS = {'Verre'}
METAL = {'Aluminium et boîtes de conserve', 'Ferraille (objets métalliques)'}
TEXTILE = {'Textiles et chaussures'}


def clean(text):
    return re.sub(r'\s+', ' ', html.unescape(text)).strip()


def parse_points(page):
    coords = {
        int(m['id']): (float(m['lat']), float(m['lng']))
        for m in re.finditer(
            r'CustomMarker\(\[(?P<lat>[\d.]+),\s*(?P<lng>[\d.]+)\],\s*\{\s*id:\s*(?P<id>\d+)', page
        )
    }
    points = []
    blocks = re.split(r'<li class="pointCollect" data-point-id="', page)[1:]
    for block in blocks:
        point_id = int(re.match(r'\d+', block).group())
        m = re.search(r'<span class="font-green">(?P<kind>.*?)</span>(?P<name>.*?)</a>', block, re.S)
        kind, name = clean(m['kind']), clean(m['name'])
        kinds = {clean(a) for a in re.findall(r'<img class="pictos" alt="([^"]*)"', block)}
        if point_id not in coords:
            raise ValueError(f"No coordinates for point {point_id} ({name})")
        points.append({'id': point_id, 'kind': kind, 'name': name, 'kinds': kinds, 'coords': coords[point_id]})
    return points


def identify(layer, lat, lng, tolerance=0):
    # the tolerance is in pixels of the map extent: a small extent (about 220 m wide) makes 10 px about 20 m
    d = 0.001
    url = IDENTIFY_URL.format(
        lat=lat, lng=lng, layer=layer, tolerance=tolerance, west=lng - d, east=lng + d, south=lat - d, north=lat + d
    )
    data = dl.jsondownload(url)
    time.sleep(PAUSE)
    return data.get('results') or []


def station(point):
    kinds = point['kinds']
    types = {
        'oil': bool(kinds & OIL),
        'glass': bool(kinds & GLASS),
        'metal': bool(kinds & METAL),
        'textile': bool(kinds & TEXTILE),
    }
    if not any(types.values()):
        return None
    lat, lng = point['coords']
    plz = identify('ch.swisstopo-vd.ortschaftenverzeichnis_plz', lat, lng)
    zip_code = int(plz[0]['attributes']['plz']) if plz else ''
    buildings = identify('ch.bfs.gebaeude_wohnungs_register', lat, lng, tolerance=10)
    address = ''
    if buildings:
        a = buildings[0]['attributes']
        address = f"{a['strname_deinr']}, {a['ggdename']}"
    materials = sorted(k for k in kinds if k in OIL | GLASS | METAL | TEXTILE)
    description = f"{point['kind']}"
    if address:
        description += f", bei {address}"
    description += f" ({', '.join(materials)})"
    return {
        'region': REGION,
        'zip': zip_code,
        'name': f"{point['kind']} {point['name']}",
        **types,
        'description': description,
    }


def main():
    page = dl.download(POINTS_URL)
    points = parse_points(page)
    log.info(f"{len(points)} points")
    rows = [s for s in (station(p) for p in points) if s]
    rows.sort(key=lambda s: (s['name'].lower(), s['description']))
    path = os.path.join(__location__, f'{REGION}_stationen.csv')
    csv_file.write_station_to_csv(path, rows)
    log.info(f"{REGION}: {len(rows)} stations")


try:
    main()
except Exception:
    log.exception("Error in la-chaux-de-fonds_stationen.py")
    sys.exit(1)
