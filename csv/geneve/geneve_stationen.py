#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (Écopoints) of the Ville de Genève from the GIS of the city.

Layer 117 VVP_ECOPOINT_PT of https://sitv.geneve.ch/arcgis/rest/services/vdg/VDG_APPL_DATA/MapServer (active
points with DIFFUSION = Public, the same 153 points as in the public layer vvp/VVP_VDG_VVP_ECOPOINT_PT_WEB).
The fields VERRE, VERRE_BLANC and VERRE_COLORE (glass), ALU (metal) and TEXTILE are "Oui"/"Non", there is no
field for oil. The zip code is missing, it is read from the official list of localities of swisstopo at the
coordinates of the point (EPSG:2056).

Not run by generate_csvs.sh: run it manually to update csv/geneve/geneve_stationen.csv.

Usage:
  uv run csv/geneve/geneve_stationen.py
"""
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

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

REGION = 'geneve'
ECOPOINTS = 'https://sitv.geneve.ch/arcgis/rest/services/vdg/VDG_APPL_DATA/MapServer/117/query'
PLZ = 'https://api3.geo.admin.ch/rest/services/api/MapServer/identify'
WORKERS = 4


def ecopoints():
    query = urlencode({
        'where': "STATUT='Actif' AND DIFFUSION='Public'",
        'outFields': '*',
        'returnGeometry': 'true',
        'outSR': 2056,
        'f': 'json',
    })
    return dl.jsondownload(f"{ECOPOINTS}?{query}")['features']


def zip_code(geometry):
    x, y = geometry['x'], geometry['y']
    query = urlencode({
        'geometryType': 'esriGeometryPoint',
        'geometry': f"{x:.0f},{y:.0f}",
        'sr': 2056,
        'layers': 'all:ch.swisstopo-vd.ortschaftenverzeichnis_plz',
        'tolerance': 0,
        'mapExtent': '0,0,100,100',
        'imageDisplay': '100,100,96',
        'returnGeometry': 'false',
    })
    results = dl.jsondownload(f"{PLZ}?{query}")['results']
    if not results:
        raise ValueError(f"No zip code at {x:.0f},{y:.0f}")
    return int(results[0]['attributes']['plz'])


def yes(attributes, *fields):
    return any(attributes.get(f) == 'Oui' for f in fields)


def station(feature):
    a = feature['attributes']
    types = {
        'oil': False,
        'glass': yes(a, 'VERRE', 'VERRE_BLANC', 'VERRE_COLORE'),
        'metal': yes(a, 'ALU'),
        'textile': yes(a, 'TEXTILE'),
    }
    if not any(types.values()):
        return None
    address = (a.get('ADRESSE') or '').strip()
    if not address:
        log.warning(f"Écopoint {a.get('ID_ECOPOINT')} without address skipped")
        return None
    plz = zip_code(feature['geometry'])
    return {
        'region': REGION,
        'zip': plz,
        'name': f"Écopoint {address}",
        **types,
        'description': f"{address}, {plz} Genève",
    }


def main():
    features = ecopoints()
    log.info(f"{len(features)} Écopoints")
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        stations = [s for s in pool.map(station, features) if s]
    rows = sorted(stations, key=lambda s: (s['name'].lower(), s['zip']))
    path = os.path.join(__location__, f'{REGION}_stationen.csv')
    csv_file.write_station_to_csv(path, rows)
    log.info(f"{REGION}: {len(rows)} stations")


try:
    main()
except Exception:
    log.exception("Error in geneve_stationen.py")
    sys.exit(1)
