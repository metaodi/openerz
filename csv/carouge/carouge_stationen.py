#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (points de récupération communaux) of Carouge from the open data of the canton of Geneva (SITG).

Layer GOL_DECHETTERIE of https://vector.sitg.ge.ch/arcgis/rest/services/GOL_DECHETTERIE/FeatureServer/0,
sites of the commune Carouge with TYPE_CENTRE = 'Communal' (Écopoints) or 'Esrec' (cantonal ESREC de la Praille, also
named in the calendar of the commune). Private sites, if any, are left out. Sites without any of the four types are skipped.
Fields: VERRE (glass), ALU / FER / FER_ALU (metal), TEXTILE, HUILE_MINERALE / HUILE_VEGETALE (oil), 1 or empty.
The zip code is missing, it is read from the official list of localities of swisstopo at the centroid of the
site (EPSG:2056).

Not run by generate_csvs.sh: run it manually to update csv/carouge/carouge_stationen.csv.

Usage:
  uv run csv/carouge/carouge_stationen.py
"""
import logging
import os
import sys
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

REGION = 'carouge'
SITG = 'https://vector.sitg.ge.ch/arcgis/rest/services/GOL_DECHETTERIE/FeatureServer/0/query'
PLZ = 'https://api3.geo.admin.ch/rest/services/api/MapServer/identify'
TYPES = ('Communal', 'Esrec')


def sites():
    query = urlencode({
        'where': "COMMUNE='Carouge'",
        'outFields': '*',
        'returnCentroid': 'true',
        'returnGeometry': 'false',
        'outSR': 2056,
        'f': 'json',
    })
    features = dl.jsondownload(f"{SITG}?{query}")['features']
    return [
        f for f in features
        if f['attributes'].get('TYPE_CENTRE') in TYPES
    ]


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
    return any(attributes.get(f) == 1 for f in fields)


ADDRESSES = {}


def capitalize(address):
    # SITG addresses are lower case after the first letter ("Allée des nénuphars 6")
    words = address.strip().split(' ')
    small = {'de', 'des', 'du', 'la', 'le', 'les', 'et', 'd', 'l'}
    text = ' '.join(
        w if (i > 0 and w.lower() in small) else '-'.join(p[:1].upper() + p[1:] for p in w.split('-'))
        for i, w in enumerate(words)
    )
    return ADDRESSES.get(text, text)


def station(feature):
    a = feature['attributes']
    types = {
        'oil': yes(a, 'HUILE_MINERALE', 'HUILE_VEGETALE'),
        'glass': yes(a, 'VERRE'),
        'metal': yes(a, 'ALU', 'FER', 'FER_ALU'),
        'textile': yes(a, 'TEXTILE'),
    }
    if not any(types.values()):
        return None
    address = capitalize(a['ADRESSE'])
    plz = zip_code(feature['centroid'])
    name = 'ESREC de la Praille' if a.get('TYPE_CENTRE') == 'Esrec' else f"Point de récupération {address}"
    return {
        'region': REGION,
        'zip': plz,
        'name': name,
        **types,
        'description': f"{address}, {plz} Carouge",
    }


def main():
    features = sites()
    log.info(f"{len(features)} sites")
    stations = [s for s in map(station, features) if s]
    rows = sorted(stations, key=lambda s: (s['name'].lower(), s['zip']))
    path = os.path.join(__location__, f'{REGION}_stationen.csv')
    csv_file.write_station_to_csv(path, rows)
    log.info(f"{REGION}: {len(rows)} stations")


try:
    main()
except Exception:
    log.exception("Error in carouge_stationen.py")
    sys.exit(1)
