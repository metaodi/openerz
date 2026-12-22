#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (points de récupération communaux) of several communes of the canton of Geneva from the open data
of the canton (SITG), one script for all of them.

Layer GOL_DECHETTERIE of https://vector.sitg.ge.ch/arcgis/rest/services/GOL_DECHETTERIE/FeatureServer/0,
sites of the commune with TYPE_CENTRE = 'Communal' or 'Esrec'. Private sites are left out, sites without any of the
four types (e.g. containers for waste and organic waste only) are skipped.
Fields: VERRE (glass), ALU / FER / FER_ALU (metal), TEXTILE, HUILE_MINERALE / HUILE_VEGETALE (oil), 1 or empty.
The field COMMUNE is lower case after the first letter ("Chêne-bougeries"). The zip code is missing, it is read
from the official list of localities of swisstopo at the centroid of the site (EPSG:2056).

Not run by generate_csvs.sh: run it manually to update csv/<region>/<region>_stationen.csv.
Onex and Carouge have their own scripts (same logic), the city of Geneva is csv/geneve/geneve_stationen.py.

Usage:
  uv run csv/ge-communes/ge_communes_stationen.py
"""
import logging
import os
import re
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

SITG = 'https://vector.sitg.ge.ch/arcgis/rest/services/GOL_DECHETTERIE/FeatureServer/0/query'
PLZ = 'https://api3.geo.admin.ch/rest/services/api/MapServer/identify'
TYPES = ('Communal', 'Esrec')

# region -> (value of COMMUNE in SITG, name of the commune)
COMMUNES = {
    'chene-bougeries': ('Chêne-bougeries', 'Chêne-Bougeries'),
    'plan-les-ouates': ('Plan-les-ouates', 'Plan-les-Ouates'),
    'versoix': ('Versoix', 'Versoix'),
    'le-grand-saconnex': ('Grand-saconnex', 'Le Grand-Saconnex'),
}

# corrections of single addresses (after capitalize)
ADDRESSES = {
    'Chemin de-la-Montagne 136a': 'Chemin de la Montagne 136a',
    'Route de Suisse face au n°97 - Parking Place Bordier': 'Route de Suisse, face au n°97 (parking place Bordier)',
}

SMALL = {'de', 'des', 'du', 'la', 'le', 'les', 'et', 'd', 'l', 'au', 'face'}


def sites(commune):
    query = urlencode({
        'where': f"COMMUNE='{commune}'",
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


def capitalize_word(word, first):
    # "saconnex-d'arve" -> "Saconnex-d'Arve", small words stay lower case except at the start
    parts = re.split(r"([-'/])", word)
    out = []
    for i, p in enumerate(parts):
        if p.lower() in SMALL and not (first and i == 0):
            out.append(p.lower())
        else:
            out.append(p[:1].upper() + p[1:])
    return ''.join(out)


def capitalize(address):
    # SITG addresses are lower case after the first letter ("Allée des nénuphars 6")
    address = re.sub(r'\s+', ' ', address.strip())
    address = re.sub(r'^Rte ', 'Route ', address)
    address = re.sub(r'/rte ', '/route ', address)
    address = re.sub(r'/(\w)', lambda m: '/' + m.group(1).upper(), address)
    words = address.split(' ')
    text = ' '.join(
        w if re.match(r'^(n°\d+|\d.*|-)$', w) else capitalize_word(w, i == 0)
        for i, w in enumerate(words)
    )
    return ADDRESSES.get(text, text)


def station(region, city, feature):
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
    name = 'ESREC' if a.get('TYPE_CENTRE') == 'Esrec' else f"Point de récupération {address}"
    return {
        'region': region,
        'zip': plz,
        'name': name,
        **types,
        'description': f"{address}, {plz} {city}",
    }


def main():
    for region, (commune, city) in COMMUNES.items():
        features = sites(commune)
        log.info(f"{region}: {len(features)} sites")
        stations = [s for s in (station(region, city, f) for f in features) if s]
        rows = sorted(stations, key=lambda s: (s['name'].lower(), s['zip']))
        path = os.path.join(__location__, '..', region, f'{region}_stationen.csv')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        csv_file.write_station_to_csv(path, rows)
        log.info(f"{region}: {len(rows)} stations")


try:
    main()
except Exception:
    log.exception("Error in ge_communes_stationen.py")
    sys.exit(1)
