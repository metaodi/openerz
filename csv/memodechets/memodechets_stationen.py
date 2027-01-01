#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (Déchèterie, Ecopoints) of the municipalities in MEMODéchets.

MEMODéchets lists the points on the page "Points de collectes" of a zone
(https://www.memodechets.ch/MemoDechets/PointsDeCollectes/<slug>, the list is the same for all zones of a municipality):
type, name, accepted materials (alt text of the icons) and coordinates (Leaflet markers in the page).
The page has no address and no zip code. Both come from swisstopo (identify at the coordinates): the zip code from the
Amtliches Ortschaftenverzeichnis, the address of the nearest building (GWR, about 20 m) as "bei ...".

Only points with at least one of the materials in MATERIALS are included. Points for organic waste only are skipped:
they are mostly containers along the streets (e.g. 183 in Plaffeien, 37 in Lajoux) and not collection stations.
Some pages list the points of a whole perimeter (several municipalities). With `bfs` only the points inside these
municipalities (swisstopo boundaries) are kept. With `skip_only` points which take only these types are skipped, too. La Chaux-de-Fonds has no `bfs`: the déchèterie Intercommunale
du Crêt-du-Locle is in Le Locle (zip code 2400), but serves La Chaux-de-Fonds.

Not run by generate_csvs.sh: run it manually to update csv/<region>/<region>_stationen.csv.

Usage:
  uv run csv/memodechets/memodechets_stationen.py [region ...]   (default: all regions below)
"""
import html
import logging
import os
import re
import sys
import time

from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy.stations import STATION_TYPES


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

POINTS_URL = 'https://www.memodechets.ch/MemoDechets/PointsDeCollectes/{slug}'
IDENTIFY_URL = (
    'https://api3.geo.admin.ch/rest/services/api/MapServer/identify'
    '?geometry={lng},{lat}&geometryType=esriGeometryPoint&sr=4326'
    '&layers=all:{layer}&tolerance={tolerance}'
    '&mapExtent={west},{south},{east},{north}&imageDisplay=100,100,96&returnGeometry=false'
)
PLZ_LAYER = 'ch.swisstopo-vd.ortschaftenverzeichnis_plz'
BUILDING_LAYER = 'ch.bfs.gebaeude_wohnungs_register'
MUNICIPALITY_LAYER = 'ch.swisstopo.swissboundaries3d-gemeinde-flaeche.fill'
PAUSE = 0.5

# region: slug of a zone page of the municipality, bfs: BFS numbers of the municipalities the points must lie in
REGIONS = {
    'la-chaux-de-fonds': {'slug': 'La-Chaux-de-Fonds-Zone-I'},
    'villars-sur-glane': {'slug': 'Villars-sur-Glane', 'bfs': [2228]},
    'le-locle': {'slug': 'Le-Locle-Les-Brenets-Zone-Le-Locle', 'bfs': [6436]},
    'val-de-travers': {'slug': 'Val-de-Travers-Couvet-Motiers-Travers-Noiraigue', 'bfs': [6512]},
    'marly': {'slug': 'Marly-2026', 'bfs': [2206]},
    'milvignes': {'slug': 'Milvignes', 'bfs': [6416]},
    'duedingen': {'slug': 'Dudingen-Zone-2', 'bfs': [2293]},
    'moutier': {'slug': 'Moutier-Quartier-1', 'bfs': [6831]},
    'boudry': {'slug': 'Boudry', 'bfs': [6404]},
    'preverenges': {'slug': 'Preverenges', 'bfs': [5643]},
    'avenches': {'slug': 'Avenches', 'bfs': [5451]},
    'le-landeron': {'slug': 'Le-Landeron', 'bfs': [6455]},
    'mont-vully': {'slug': 'Mont-Vully', 'bfs': [2284]},
    'brot-plamboz': {'slug': 'Brot-Plamboz'},  # Déchèterie in einer anderen Gemeinde (Verband), deshalb ohne bfs
    'champoz': {'slug': 'Champoz-Champoz', 'bfs': [683]},
    'corminboeuf': {'slug': 'Corminboeuf', 'bfs': [2183]},
    'cottens-fr': {'slug': 'Cottens', 'bfs': [2186]},
    'courtedoux': {'slug': 'Courtedoux', 'bfs': [6785]},
    'courtelary': {'slug': 'Courtelary-Mont-Crosin', 'bfs': [434]},
    'cremines': {'slug': 'Cremines', 'bfs': [691]},
    'develier': {'slug': 'Develier-Develier', 'bfs': [6712]},
    'echarlens': {'slug': 'Echarlens', 'bfs': [2131]},
    'eschert': {'slug': 'Eschert-Eschert', 'bfs': [692]},
    'givisiez': {'slug': 'Givisiez'},  # Déchèterie in einer anderen Gemeinde (Verband), deshalb ohne bfs
    'grandval': {'slug': 'Grandval', 'bfs': [694]},
    'grandvillard': {'slug': 'Grandvillard', 'bfs': [2134]},
    'granges-paccot': {'slug': 'Granges-Paccot'},  # Déchèterie in einer anderen Gemeinde (Verband), deshalb ohne bfs
    'grolley-ponthaux': {'slug': 'Grolley-Ponthaux', 'bfs': [2239]},
    'haut-intyamon': {'slug': 'Haut-Intyamon', 'bfs': [2121]},
    'la-ferriere': {'slug': 'La-Ferriere', 'bfs': [435]},
    'lajoux-ju': {'slug': 'Lajoux-JU', 'bfs': [6750]},
    'le-bemont-ju': {'slug': 'Le-Bemont-JU', 'bfs': [6741]},
    'le-noirmont': {'slug': 'Le-Noirmont', 'bfs': [6754]},
    'les-bois': {'slug': 'Les-Bois', 'bfs': [6742]},
    'les-breuleux': {'slug': 'Les-Breuleux', 'bfs': [6743]},
    'les-enfers': {'slug': 'Les-Enfers', 'bfs': [6745]},
    'les-ponts-de-martel': {'slug': 'Les-Ponts-de-Martel', 'bfs': [6437]},
    'lignieres': {'slug': 'Lignieres', 'bfs': [6456]},
    'montfaucon': {'slug': 'Montfaucon-Montfavergier', 'bfs': [6751]},
    'morlon': {'slug': 'Morlon'},  # Déchèterie in einer anderen Gemeinde (Verband), deshalb ohne bfs
    'muriaux': {'slug': 'Muriaux', 'bfs': [6753]},
    'pierrafortscha': {'slug': 'Pierrafortscha-francais'},  # Déchèterie in einer anderen Gemeinde (Verband), deshalb ohne bfs
    'plasselb': {'slug': 'Plasselb', 'bfs': [2300]},
    'pont-la-ville': {'slug': 'Pont-la-Ville', 'bfs': [2147]},
    'renan': {'slug': 'Renan-BE', 'bfs': [441]},
    'roches-be': {'slug': 'Roches-BE', 'bfs': [704]},
    'romont-be': {'slug': 'Romont-BE', 'bfs': [442]},
    'saicourt': {'slug': 'Saicourt-Le-Fuet-Bellelay', 'bfs': [706]},
    'saint-brais': {'slug': 'Saint-Brais', 'bfs': [6758]},
    'sauge': {'slug': 'Sauge-Sauge', 'bfs': [449]},
    'schelten': {'slug': 'Schelten-Schelten', 'bfs': [708]},
    'sonvilier': {'slug': 'Sonvilier-Mont-Soleil-La-Chaux-dAbel', 'bfs': [445]},
    'sorens': {'slug': 'Sorens', 'bfs': [2153]},
    'vallon': {'slug': 'Vallon'},  # Déchèterie in einer anderen Gemeinde (Verband), deshalb ohne bfs
    'vaulruz': {'slug': 'Vaulruz', 'bfs': [2155]},
    'villeret': {'slug': 'Villeret', 'bfs': [448]},
    'villorsonnens': {'slug': 'Villorsonnens', 'bfs': [2114]},
    # Gruppe 2 (alphabetisch)
    'boesingen': {'slug': 'Bosingen', 'bfs': [2295]},
    'la-neuveville': {'slug': 'La-Neuveville', 'bfs': [723]},
    'moudon': {'slug': 'Moudon', 'bfs': [5678]},
    'murten': {'slug': 'Murten-Morat-Stadt', 'bfs': [2275]},
    'plaffeien': {'slug': 'Plaffeien', 'bfs': [2299]},
    'porrentruy': {'slug': 'Porrentruy-Secteur-A-2027', 'bfs': [6800]},
    'romont-fr': {'slug': 'Romont', 'bfs': [2096]},
    'schmitten-fr': {'slug': 'Schmitten', 'bfs': [2305]},
    'tavannes': {'slug': 'Tavannes', 'bfs': [713]},
    'tramelan': {'slug': 'Tramelan', 'bfs': [446]},
    'ueberstorf': {'slug': 'Ueberstorf', 'bfs': [2308]},
    'val-de-charmey': {'slug': 'Val-de-Charmey', 'bfs': [2163]},
    'valbirse': {'slug': 'Valbirse', 'bfs': [717]},
    # Gruppe Berner Jura 2 (Verwaltungskreis Jura bernois)
    'orvin': {'slug': 'Orvin', 'bfs': [438]},
    'sonceboz-sombeval': {'slug': 'Sonceboz-Sombeval', 'bfs': [444]},
    'nods': {'slug': 'Nods', 'bfs': [724]},
    'perrefitte': {'slug': 'Perrefitte', 'bfs': [701]},
    'petit-val': {'slug': 'Petit-Val', 'bfs': [716]},
    'sorvilier': {'slug': 'Sorvilier', 'bfs': [711]},
    'pery-la-heutte': {'slug': 'Pery-La-Heutte', 'bfs': [450]},
    'court': {'slug': 'Court', 'bfs': [690]},
    'loveresse': {'slug': 'Loveresse', 'bfs': [696]},
    'belprahon': {'slug': 'Belprahon', 'bfs': [681]},
    'corcelles-be': {'slug': 'Corcelles-BE', 'bfs': [687]},
    'mont-tramelan': {'slug': 'Mont-Tramelan', 'bfs': [437]},
    'rebevelier': {'slug': 'Rebevelier', 'bfs': [715]},
    'cormoret': {'slug': 'Cormoret-Village', 'bfs': [432]},
    # Gruppe 4 (Freiburg, Jura, Neuenburg)
    'avry': {'slug': 'Avry', 'bfs': [2174]},
    'giffers': {'slug': 'Giffers'},  # gemeinsame Sammelstelle mit Tentlingen, liegt knapp ausserhalb, deshalb ohne bfs
    'les-genevez-ju': {'slug': 'Les-Genevez-JU', 'bfs': [6748]},
    'matran': {'slug': 'Matran', 'bfs': [2208]},
    'prez': {'slug': 'Prez', 'bfs': [2237]},
    'rechthalten': {'slug': 'Rechthalten', 'bfs': [2301]},
    'rochefort': {'slug': 'Rochefort-Rochefort', 'bfs': [6413]},
    'soubey': {'slug': 'Soubey', 'bfs': [6759]},
    'st-silvester': {'slug': 'St-Silvester-Gemeinde-St-Silvester', 'bfs': [2303]},
    'tentlingen': {'slug': 'Tentlingen'},  # gemeinsame Sammelstelle mit Giffers, deshalb ohne bfs
    'val-terbi': {'slug': 'Val-Terbi-Vicques', 'bfs': [6730]},
    # Gruppe 5 (Freiburg)
    # Bulle: rund 100 Container für Kehrichtsäcke und Papier an der Strasse, keine Sammelstellen
    'bulle': {'slug': 'Bulle-Bulle-Nord', 'bfs': [2125], 'skip_only': {'paper', 'cardboard'}},
    'courtepin': {'slug': 'Courtepin-Courtepin-francais', 'bfs': [2254]},
    'saint-aubin-fr': {'slug': 'Saint-Aubin', 'bfs': [2041]},
    # Gruppe Städte
    # skip_ids: die Déchetterie mobile hat keinen festen Standort (8 Halte in den Quartieren mit eigenen Zeiten)
    'payerne': {'slug': 'Payerne-2026', 'bfs': [5822], 'skip_ids': {33347}},
    'delemont': {'slug': 'Delemont-Zone-1-Ville-et-Bellerive', 'bfs': [6711]},
    # Gruppe Bezirk Delémont
    # courrendlin und courtetelle fehlen absichtlich: MEMODéchets nennt dort keine Materialien, die Stationen
    # stammen von Hand aus dem Guide des déchets (nicht überschreiben). courroux ebenfalls von Hand aus Guide und
    # MEMODéchets angelegt (ohne swisstopo); der Eintrag hier ersetzt die Adressen durch die von swisstopo
    'courroux': {'slug': 'Courroux', 'bfs': [6709]},
    'bex': {'slug': 'Bex', 'bfs': [5402]},
    # Déchetterie in Curtilles (Nachbargemeinde), deshalb ohne bfs
    'lucens': {'slug': 'Lucens-Cremin-Forel-Oulens-Brenles-Chesalles-Sarzens'},
}

CANS = {'Aluminium et boîtes de conserve', 'Aluminium', 'Boîtes de conserve (fer-blanc / tôle d’acier)'}
SCRAP_METAL = {'Ferraille (objets métalliques)', 'Vieux métaux et vélos'}
# materials (alt text of the icons) of the station types
MATERIALS = {
    'oil': {'Huiles minérales et végétales', 'Huiles minérales', 'Huiles végétales'},
    'glass': {'Verre'},
    'metal': CANS | SCRAP_METAL,
    'textile': {'Textiles et chaussures'},
    'cans': CANS,
    'scrap_metal': SCRAP_METAL,
    'paper': {'Papier', 'Papier et carton', 'Papier en vrac'},
    'cardboard': {'Carton propre', 'Papier et carton'},
    'organic': {
        'Déchets compostables ménagers',
        'Déchets de jardin',
        'Gazon',
        'Bidon déchets verts',
        'Restes de repas / déchets de cuisine / lavures',
    },
    'pet': {'PET'},
    'batteries': {'Piles, batteries et accumulateurs'},
    'plastic': {
        'Flacons en plastique avec bouchon',
        'Autres déchets plastiques (objet)',
        'Plastique dur (objet)',
    },
}
ALL_MATERIALS = set().union(*MATERIALS.values())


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
            # z.B. Sammelstellen ohne Standort (Rue de la Trame 13 «à l'extérieur» in Tramelan): ohne Koordinaten
            # lässt sich weder die Gemeinde noch die PLZ bestimmen
            log.warning(f"No coordinates for point {point_id} ({name}), skipped")
            continue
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


def in_municipality(point, bfs):
    lat, lng = point['coords']
    results = identify(MUNICIPALITY_LAYER, lat, lng)
    return any(r['attributes'].get('gde_nr') in bfs and r['attributes'].get('is_current_jahr') for r in results)


def station(region, point):
    kinds = point['kinds']
    types = {t: bool(kinds & MATERIALS[t]) for t in STATION_TYPES}
    lat, lng = point['coords']
    plz = identify(PLZ_LAYER, lat, lng)
    zip_code = int(plz[0]['attributes']['plz']) if plz else ''
    buildings = identify(BUILDING_LAYER, lat, lng, tolerance=10)
    address = ''
    if buildings:
        a = buildings[0]['attributes']
        address = f"{a['strname_deinr']}, {a['ggdename']}"
    materials = sorted(kinds & ALL_MATERIALS)
    description = f"{point['kind']}"
    if address:
        description += f", bei {address}"
    description += f" ({', '.join(materials)})"
    return {
        'region': region,
        'zip': zip_code,
        'name': f"{point['kind']} {point['name']}",
        **types,
        'description': description,
    }


def is_station(point, skip_only=()):
    types = {t for t in STATION_TYPES if point['kinds'] & MATERIALS[t]}
    return bool(types - {'organic', *skip_only})


def generate_stations(region):
    options = REGIONS[region]
    page = dl.download(POINTS_URL.format(slug=options['slug']))
    time.sleep(PAUSE)
    points = parse_points(page)
    log.info(f"{region}: {len(points)} points")
    rows = []
    for point in points:
        # first the cheap check on the materials, then the municipality
        if point['id'] in options.get('skip_ids', ()) or not is_station(point, options.get('skip_only', ())):
            continue
        if options.get('bfs') and not in_municipality(point, options['bfs']):
            log.info(f"{region}: skip {point['kind']} {point['name']} (outside of {options['bfs']})")
            continue
        rows.append(station(region, point))
    rows.sort(key=lambda s: (s['name'].lower(), s['description']))
    path = os.path.join(__location__, '..', region, f'{region}_stationen.csv')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    csv_file.write_station_to_csv(path, rows)
    log.info(f"{region}: {len(rows)} stations")


def main(regions):
    failed = []
    for region in regions:
        try:
            generate_stations(region)
        except Exception:
            log.exception(f"Error in memodechets_stationen.py for {region}")
            failed.append(region)
    if failed:
        log.error(f"Failed regions: {', '.join(failed)}")
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1:] or list(REGIONS))
