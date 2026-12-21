#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (Ecopoints, Déchèterie) of the municipalities on info-tri.ch.

Montreux: the map https://info-tri.ch/ville/decheteries/viewer/index.php?code=6669fae657db4 (page "Points de collecte")
loads its markers with a POST to ajax/get_markers.php (a PHP session from the map page is needed). The category
"Ecopoints" lists the points; the accepted materials are only shown as small icons (base64 PNG) in the description of
the marker: glass (bottle and glass), textiles (T-shirt and boot), aluminium / tin cans (red frame, tin).
The icons are recognised by their MD5 hash. Ecopoints of Veytaux (own municipality) are left out; the mobile
déchèteries and the fixed déchèterie des Foges have no list of materials on the map and are not included.
The map has no zip code: the zip code is derived from the locality in the address.

Vevey: the map lists the 32 collection points without materials. They come from the table "Points de collecte" in the
guide des déchets 2027 (https://www.vevey.ch/sites/default/files/2026-12/Guide-des-dechets_2027.pdf, columns glass,
Alu - Fer blanc, textiles). Points without glass, tin and textiles (collection of household waste and paper only) are
not included. The déchèterie communale (avenue Reller) accepts all four materials.

La Tour-de-Peilz: the map (https://info-tri.ch/ville/decheteries/viewer/index.php?code=669b82ffeda0b) lists 46 Ecopoints
without materials; the materials come from the table "Localisation des écopoints" in the guide des déchets
(https://info-tri.ch/la-tour-de-peilz/upl/pdf/info-tri-2026.pdf, columns glass, textiles et chaussures). Only the Ecopoints
with glass or textiles are included (no tin / aluminium collection at the Ecopoints). The déchèterie de La Faraz
(avenue de la Perrausaz) accepts glass, tin, aluminium, textiles and oil (list "Déchets acceptés à la déchèterie").

Not run by generate_csvs.sh: run it manually to update csv/<region>/<region>_stationen.csv.

Usage:
  uv run csv/infotri/infotri_stationen.py [montreux|vevey|la-tour-de-peilz ...]   (default: all)
"""
import base64
import hashlib
import http.cookiejar
import json
import logging
import os
import re
import sys
import urllib.parse
import urllib.request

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

VIEWER = 'https://info-tri.ch/ville/decheteries/viewer'
MONTREUX_MAP = {'code': '6669fae657db4', 'id_map': '1'}
ECOPOINT_CATEGORY = '8'

# MD5 (first 6 characters) of the icon in the description of a marker
ICONS = {
    '85c61f': 'glass',
    '853c7f': 'textile',
    'a247cf': 'metal',
    # 4718b6 household waste, dcc0eb paper, fd1076 organic waste: not relevant
}

# Locality of the address -> zip code
MONTREUX_ZIPS = {
    'Montreux': '1820', 'Territet': '1820', 'Clarens': '1815', 'Baugy': '1815', 'Tavel': '1815',
    'Chailly': '1816', 'Brent': '1817', 'Chernex': '1822', 'Glion': '1823', 'Caux': '1824',
    'Les Avants': '1833', 'Vallon de Villard': '1832',
}

# Addresses without locality on the map
LOCALITY_OVERRIDES = {'Avenue des Bosquets-de-Julie 27': 'Clarens'}

# (name, glass, metal (Alu - Fer blanc), textile) of the table of the guide des déchets 2027
VEVEY_POINTS = [
    ('Avenue Louis-Ruchonnet', True, True, False),
    ('Avenue Nestlé', True, True, False),
    ('Avenue Gustave-Coindet', True, True, False),
    ('Jardin Doret', True, True, False),
    ('Bois d’Amour', True, True, False),
    ('Rue des Communaux', True, True, False),
    ('Parc du Panorama', True, True, True),
    ('Rue des Pêcheurs', True, True, False),
    ('Angle Pléiades / Prairie', True, True, False),
    ('Angle Rolliez / Ile-Heureuse', True, True, False),
    ('Angle ch. des Pinsons / Bd d’Arcangier', True, True, False),
    ('Angle ch. des Pinsons / Route de Blonay', True, True, False),
    ('Angle ch. du Levant / Route de Blonay', True, True, False),
    ('Boulevard Paderewski', True, True, False),
    ('Boulevard Saint-Martin', True, True, False),
    ('Angle bd Henri-Plumhof / Route de St-Légier', True, True, False),
    ('Chemin de Palud', True, True, False),
    ('Avenue du Major-Davel', True, True, False),
    ('Angle ch. du Point-du-Jour / Ch. des Cyprès', True, True, True),
    ('Rue des Deux-Gares', True, True, True),
    ('Boulevard de Charmontey', True, True, False),
    ('Chemin de Mémise', True, True, False),
    ('Avenue de Pra', True, True, False),
    ('Avenue de Gilamont - Village', True, True, True),
    ('Avenue de Gilamont - Ancienne Corderie', True, True, False),
    ('Rue des Moulins', True, True, False),
    ('Place Robin', True, True, True),
]


def montreux_rows():
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [('User-Agent', 'openerz.metaodi.ch (data import)')]
    opener.open(f"{VIEWER}/index.php?code={MONTREUX_MAP['code']}", timeout=60).read()
    data = urllib.parse.urlencode({'language': 'fr_FR', 'id_map': MONTREUX_MAP['id_map'], 'order_by': ''}).encode()
    request = urllib.request.Request(f"{VIEWER}/ajax/get_markers.php", data=data,
                                     headers={'X-Requested-With': 'XMLHttpRequest'})
    markers = json.loads(opener.open(request, timeout=60).read().decode('utf-8'))['markers']
    rows = []
    for m in markers:
        if m.get('id_categories') != ECOPOINT_CATEGORY:
            continue
        address = m.get('address') or ''
        if 'Veytaux' in address:
            continue
        materials = set()
        for img in re.findall(r'src="data:image/png;base64,([^"]+)"', m.get('description') or ''):
            key = hashlib.md5(img.encode()).hexdigest()[:6]
            if key in ICONS:
                materials.add(ICONS[key])
        if not materials:
            continue
        locality = LOCALITY_OVERRIDES.get(address) or next((loc for loc in MONTREUX_ZIPS if re.search(rf'\b{loc}\b', address)), None)
        if locality is None:
            log.warning(f"Unknown locality in {address!r}, point skipped")
            continue
        street = (m.get('street') or '').strip()
        rows.append({
            'region': 'montreux',
            'zip': MONTREUX_ZIPS[locality],
            'name': f"Ecopoint {m['name'].strip()}",
            'oil': False,
            'glass': 'glass' in materials,
            'metal': 'metal' in materials,
            'textile': 'textile' in materials,
            'description': f"Ecopoint, {address.replace(', Suisse', '').replace(' ,', ',').strip()}"
                           + ('' if locality in address else f", {locality}"),
        })
    return sorted(rows, key=lambda r: (r['zip'], r['name']))


def vevey_rows():
    rows = [{
        'region': 'vevey',
        'zip': '1800',
        'name': f"Point de collecte {name}",
        'oil': False,
        'glass': glass,
        'metal': metal,
        'textile': textile,
        'description': 'Point de collecte (Verre, Alu - Fer blanc' + (', Textiles' if textile else '') + ')',
    } for name, glass, metal, textile in VEVEY_POINTS]
    rows.append({
        'region': 'vevey',
        'zip': '1800',
        'name': "Déchèterie communale de l'avenue Reller",
        'oil': True,
        'glass': True,
        'metal': True,
        'textile': True,
        'description': 'Déchèterie, avenue Reller (Huiles, Verre, Alu - Fer blanc, Textiles)',
    })
    return rows


# (name, address, glass, textile) of the table "Localisation des écopoints" of the guide des déchets 2026
LTDP_POINTS = [
    ('Avenue de Jaman (derrière la gare CFF)', 'Avenue de Jaman', True, True),
    ('Avenue des Alpes 102', 'Avenue des Alpes 102', False, True),
    ('Avenue des Baumes 19', 'Avenue des Baumes 19', True, True),
    ('Avenue du Lac (face au chemin du Paradis)', 'Avenue du Lac', True, True),
    ('Carrefour avenue des Mousquetaires - avenue de Sully', 'Avenue des Mousquetaires', True, False),
    ('Chemin des Vignes (dépôt de la voirie)', 'Chemin des Vignes', True, True),
    ('Le Port', 'Le Port', True, False),
    ('Place de La Poteylaz', 'Place de La Poteylaz', True, False),
    ('Place des Terreaux', 'Place des Terreaux', True, True),
    ('Plage de la Maladaire', 'Plage de la Maladaire', True, False),
    ('Route de Blonay 94-96', 'Route de Blonay 94', True, True),
    ('Rue des Remparts 4', 'Rue des Remparts 4', True, False),
]


def la_tour_de_peilz_rows():
    rows = [{
        'region': 'la-tour-de-peilz',
        'zip': '1814',
        'name': f"Ecopoint {name}",
        'oil': False,
        'glass': glass,
        'metal': False,
        'textile': textile,
        'description': f"Ecopoint, {address}, La Tour-de-Peilz ("
                       + ', '.join(m for m, ok in (('Verre', glass), ('Textiles et chaussures', textile)) if ok) + ')',
    } for name, address, glass, textile in LTDP_POINTS]
    rows.append({
        'region': 'la-tour-de-peilz',
        'zip': '1814',
        'name': 'Déchèterie de La Faraz',
        'oil': True,
        'glass': True,
        'metal': True,
        'textile': True,
        'description': 'Déchèterie, avenue de la Perrausaz, La Tour-de-Peilz (Huiles, Verre, Alu - Fer blanc, Textiles)',
    })
    return rows


GENERATORS = {'montreux': montreux_rows, 'vevey': vevey_rows, 'la-tour-de-peilz': la_tour_de_peilz_rows}

if __name__ == '__main__':
    regions = sys.argv[1:] or list(GENERATORS)
    for region in regions:
        rows = GENERATORS[region]()
        path = os.path.join(__location__, '..', region, f'{region}_stationen.csv')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        csv_file.write_station_to_csv(path, rows)
        log.info(f"{region}: {len(rows)} stations written to {path}")
