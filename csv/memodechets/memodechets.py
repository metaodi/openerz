#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import time
import logging
from datetime import datetime
from urllib.parse import quote
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config


__location__ = os.path.realpath(
    os.path.join(
        os.getcwd(),
        os.path.dirname(__file__)
    )
)

# Logging
log = logging.getLogger(__name__)
log.setLevel(logging.DEBUG)

logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.captureWarnings(True)

# MEMODéchets (https://www.memodechets.ch, Fondation Arc Jurassien Déchets / UDITIS) ist die Abfall-App der
# Gemeinden in den Kantonen Neuchâtel, Jura, Freiburg, Waadt und im Berner Jura (Liste: /FR/Cities.json).
# Pro Gemeinde gibt es Zonen (Seite /MemoDechets/<Gemeinde>-<Zone>), pro Zone eine Tournée-ID.
# Die ID steht auf der Zonen-Seite im Logo (/Main/Logo/<id>), die Zonen einer Gemeinde stehen in der Strassenliste
# (/Main/Streets?lang=FR&commune=<Gemeinde>, jede Adresse verweist auf ihre Zonen-Seite).
# Die Termine einer Zone kommen als FullCalendar-Events (JSON) von /Main/Tournees/<id>, ohne start/end gibt es
# einen Fehler 500. Feiertage sind Ganztages-Events mit TypeDechetId 0 und werden ignoriert.
# Gemeinden ohne Strassenliste (oder mit Zonen, die anders heissen) führen ihre Zonen explizit in `tours` auf.
BASE_URL = 'https://www.memodechets.ch'
STREETS_URL = BASE_URL + '/Main/Streets?lang=FR&commune={commune}'
ZONE_URL = BASE_URL + '/MemoDechets/{slug}'
TOURNEES_URL = BASE_URL + '/Main/Tournees/{id}?__Language__=FR&start={start}&end={end}'

# Pause zwischen zwei Anfragen
PAUSE = 0.5

# region: Gemeinde. Zwei Varianten:
# - `commune` (so wie in der URL, commune=...): die Zonen stammen aus der Strassenliste, Gebiet = Zone (La Chaux-de-Fonds)
# - `tours`: explizite Liste der Zonen-Seiten (Slug aus /MemoDechets/<slug>), pro Eintrag
#     `area`: Gebietsname (ohne: kein Gebiet, die Gemeinde hat nur eine Tour)
#     `zip`: PLZ des Gebiets (sonst die der Gemeinde)
#     `skip_types`: TypeDechetId, die nicht übernommen werden (z.B. Öffnungstage der Déchèterie statt Abfuhr)
#     `drop`: {waste_type: [Wochentage (0 = Montag)]}, Termine dieser Wochentage werden verworfen
#     `area_by_weekday`: {Wochentag: Gebietsname}, wenn eine Tour mehrere Gebiete an verschiedenen Tagen enthält
# Um eine weitere MEMODéchets-Gemeinde aufzunehmen, genügt ein Eintrag hier plus die Config der Region.
DUEDINGEN_DROP = {'paper': [2], 'cardboard': [2]}  # Mittwoch: Sammlung für Gewerbe und Industrie (jeden 2. Mittwoch)

municipalities = {
    'la-chaux-de-fonds': {
        'commune': 'La-Chaux-de-Fonds',
        'zip': '2300',
    },
    'villars-sur-glane': {
        'zip': '1752',
        'tours': [{'slug': 'Villars-sur-Glane'}],
    },
    'le-locle': {
        'zip': '2400',
        'tours': [
            {'slug': 'Le-Locle-Les-Brenets-Zone-Le-Locle', 'area': 'Le Locle'},
            {'slug': 'Le-Locle-Les-Brenets-Zone-Les-Brenets', 'area': 'Les Brenets', 'zip': '2416'},
        ],
    },
    'val-de-travers': {
        'zip': '2114',
        'tours': [
            {'slug': 'Val-de-Travers-Couvet-Motiers-Travers-Noiraigue', 'area': 'Couvet, Môtiers, Travers, Noiraigue',
             'zip': '2108'},
            {'slug': 'Val-de-Travers-Fleurier-Les-Bayards-Boveresse-Buttes-St-Sulpice',
             'area': 'Fleurier, Les Bayards, Boveresse, Buttes, Saint-Sulpice'},
        ],
    },
    'marly': {
        'zip': '1723',
        # der Eintrag heisst «Marly - 2026» (die Termine 2027 liegen darin); die Tour «Eco quartier de l'Ancienne
        # Papeterie» hat keine Termine
        'tours': [{'slug': 'Marly-2026'}],
    },
    'milvignes': {
        'zip': '2013',
        'tours': [{
            'slug': 'Milvignes',
            # Colombier: dienstags, Auvernier und Bôle: mittwochs (PDF «Mes tournées de collecte»)
            'area_by_weekday': {1: 'Colombier', 2: 'Auvernier und Bôle'},
        }],
    },
    'duedingen': {
        'zip': '3186',
        'tours': [
            # Die Seite «Zonen 1 - 4» enthält die Freitagsabfuhr (Zone 1)
            {'slug': 'Dudingen-Zonen-1-4', 'area': 'Zone 1', 'drop': DUEDINGEN_DROP},
            {'slug': 'Dudingen-Zone-2', 'area': 'Zone 2', 'drop': DUEDINGEN_DROP},
            {'slug': 'Dudingen-Zone-3', 'area': 'Zone 3', 'drop': DUEDINGEN_DROP},
            {'slug': 'Dudingen-Zone-4', 'area': 'Zone 4', 'drop': DUEDINGEN_DROP},
        ],
    },
    'moutier': {
        'zip': '2740',
        'tours': [
            {'slug': 'Moutier-Quartier-1', 'area': 'Quartier 1'},
            {'slug': 'Moutier-Quartier-2', 'area': 'Quartier 2'},
        ],
    },
    'boudry': {
        'zip': '2017',
        'tours': [{'slug': 'Boudry'}],
    },
    'preverenges': {
        'zip': '1028',
        'tours': [{'slug': 'Preverenges'}],
    },
    'avenches': {
        'zip': '1580',
        'tours': [{'slug': 'Avenches'}],
    },
    'le-landeron': {
        'zip': '2525',
        'tours': [{'slug': 'Le-Landeron'}],
    },
    'mont-vully': {
        'zip': '1786',
        # Encombrants (33) sind Öffnungstage der Déchèterien (1. bzw. 3. Samstag), keine Abfuhr
        'tours': [{'slug': 'Mont-Vully', 'skip_types': [33]}],
    },
    # Gruppe 2 (alphabetisch)
    'boesingen': {
        'zip': '3178',
        'tours': [{'slug': 'Bosingen'}],
    },
    'la-neuveville': {
        'zip': '2520',
        'tours': [{'slug': 'La-Neuveville'}],
    },
    'moudon': {
        'zip': '1510',
        # Déchets de jardin (20) sind nur die Weihnachtsbaum-Abholung am 5./8.1. (kein Kalender für Gartenabfälle)
        'tours': [{'slug': 'Moudon', 'skip_types': [20]}],
    },
    'murten': {
        'zip': '3280',
        # Jeder Ortsteil hat eine Tour in zwei Sprachvarianten (Ortsteil-... deutsch, Localite-... französisch, gleiche
        # Termine), verwendet wird die deutsche
        'tours': [
            {'slug': 'Murten-Morat-Stadt', 'area': 'Murten Stadt'},
            {'slug': 'Murten-Morat-Ortsteil-Buchslen', 'area': 'Buchslen'},
            {'slug': 'Murten-Morat-Ortsteil-Clavaleyres', 'area': 'Clavaleyres', 'zip': '1595'},
            {'slug': 'Murten-Morat-Ortsteil-Courlevon', 'area': 'Courlevon', 'zip': '1795'},
            {'slug': 'Murten-Morat-Ortsteil-Galmiz', 'area': 'Galmiz', 'zip': '3285'},
            {'slug': 'Murten-Morat-Ortsteil-Gempenach', 'area': 'Gempenach', 'zip': '3215'},
            {'slug': 'Murten-Morat-Ortsteil-Jeuss', 'area': 'Jeuss', 'zip': '1793'},
            {'slug': 'Murten-Morat-Ortsteil-Lurtigen', 'area': 'Lurtigen', 'zip': '3215'},
            {'slug': 'Murten-Morat-Ortsteil-Salvenach', 'area': 'Salvenach', 'zip': '1794'},
        ],
    },
    'plaffeien': {
        'zip': '1716',
        'tours': [{'slug': 'Plaffeien'}],
    },
    'porrentruy': {
        'zip': '2900',
        # die Einträge «Secteur A et B» enthalten keine Termine, die Einträge «2026» sind die Vorjahreszeiträume
        'tours': [
            {'slug': 'Porrentruy-Secteur-A-2027', 'area': 'Secteur A'},
            {'slug': 'Porrentruy-Secteur-B-2027', 'area': 'Secteur B'},
        ],
    },
    'romont-fr': {
        'zip': '1680',
        # Déchets de jardin (20) sind nur die Weihnachtsbaum-Abholung am 7.1.
        'tours': [{'slug': 'Romont', 'skip_types': [20]}],
    },
    'schmitten-fr': {
        'zip': '3185',
        'tours': [{'slug': 'Schmitten'}],
    },
    'tavannes': {
        'zip': '2710',
        'tours': [{'slug': 'Tavannes'}],
    },
    'tramelan': {
        'zip': '2720',
        'tours': [{'slug': 'Tramelan'}],
    },
    'ueberstorf': {
        'zip': '3182',
        # Kehricht: Ueberstorf wöchentlich (98), Hostettle alle 2 Wochen (109, Hinweis «Hostettle alle 2 Wochen»);
        # Papier und Karton gilt für beide
        'tours': [
            {'slug': 'Ueberstorf', 'area': 'Ueberstorf', 'skip_types': [109]},
            {'slug': 'Ueberstorf', 'area': 'Hostettle', 'skip_types': [98]},
        ],
    },
    'val-de-charmey': {
        'zip': '1637',
        # ein einzelner Kehrichttermin am Samstag 9.10. (sonst nur montags bis mittwochs, auch 2026) wird nicht übernommen
        'tours': [{'slug': 'Val-de-Charmey', 'drop': {'waste': [5]}}],
    },
    'valbirse': {
        'zip': '2735',
        'tours': [{'slug': 'Valbirse'}],
    },
}

# TypeDechetId -> waste_type, 0 sind Feiertage
waste_type_map = {
    36: 'organic',  # Déchets compostables ménagers
    20: 'organic',  # Déchets de jardin (gleiche Termine wie die Kompostabfuhr, Duplikate werden zusammengeführt)
    106: 'organic',  # Gazon
    26: 'paper',  # Papier
    12: 'cardboard',  # Carton propre
    2: 'metal',  # Ferraille (objets métalliques)
    129: 'metal',  # Vieux métaux
    33: 'bulky_goods',  # Déchets encombrants combustibles
    15: 'special',  # Déchets spéciaux
    133: 'mobile',  # Déchèterie mobile
    97: 'chipping_service',  # Tournée spéciale branches
}
# Ordures ménagères in allen Varianten (sacs officiels, Vaud, VADEC, Celtor, orange, ...)
for _type_id in (23, *range(82, 97), 98, 108, 109, 110, 116, 130, 131):
    waste_type_map[_type_id] = 'waste'
# Papier et carton: ein Eintrag, beide Abfallarten
multi_type_map = {
    11: ('paper', 'cardboard'),
}
# keine Abfuhr oder keine Abfallart: Déchèterie (99), Conteneur 800 litres (128), Molok (111), Verre (19),
# Déchets inertes (7), ...
ignored_types = {99, 128, 111, 29, 30, 7, 112, 123, 16, 120, 19}


def zone_slugs(commune):
    """Return the slugs of all zones of a commune (e.g. La-Chaux-de-Fonds-Zone-A) from its street list."""
    streets = dl.jsondownload(STREETS_URL.format(commune=quote(commune)))
    slugs = sorted({s['Url'].rsplit('/', 1)[-1] for s in streets})
    if not slugs:
        raise ValueError(f"No zones found for {commune}")
    return slugs


def zone_id(slug):
    html = dl.download(ZONE_URL.format(slug=quote(slug)))
    ids = set(re.findall(r'/Main/Logo/(\d+)', html))
    if len(ids) != 1:
        raise ValueError(f"Cannot find the tour id of {slug}: {ids}")
    return ids.pop()


def area_name(commune, slug):
    # La-Chaux-de-Fonds-Zone-A -> Zone A, La-Chaux-de-Fonds-Cabanons-des-environs -> Cabanons des environs
    return slug[len(commune):].strip('-').replace('-', ' ')


def rows_for_zone(region, muni, slug, start, end, tour=None):
    """Return the rows of the tour of a zone page. `tour` holds the options of an entry in `tours`."""
    tour = tour or {}
    tour_id = zone_id(slug)
    time.sleep(PAUSE)
    url = TOURNEES_URL.format(id=tour_id, start=start, end=end)
    log.info(f"Download URL: {url}")
    events = dl.jsondownload(url)
    if 'commune' in muni:
        area = area_name(muni['commune'], slug)
    else:
        area = tour.get('area', '')
    skip_types = set(tour.get('skip_types', []))
    rows = []
    unknown = set()
    for event in events:
        type_id = event.get('TypeDechetId')
        if type_id == 0 or type_id in ignored_types or type_id in skip_types:
            continue
        if type_id in multi_type_map:
            waste_types = multi_type_map[type_id]
        elif type_id in waste_type_map:
            waste_types = (waste_type_map[type_id],)
        else:
            unknown.add((type_id, event.get('title')))
            continue
        # start ist ein UTC-Zeitpunkt (z.B. 2027-01-20 07:00:00Z), der Tag bleibt derselbe
        col_date = datetime.strptime(event['start'][:10], '%Y-%m-%d').date()
        event_area = tour.get('area_by_weekday', {}).get(col_date.weekday(), area)
        for waste_type in waste_types:
            if col_date.weekday() in tour.get('drop', {}).get(waste_type, []):
                continue
            rows.append({
                'region': region,
                'area': event_area,
                'zip': tour.get('zip', muni['zip']),
                'col_date': col_date.isoformat(),
                'waste_type': waste_type,
                'description': '',
            })
    for type_id, title in sorted(unknown, key=str):
        log.warning(f"{slug}: unknown waste type {type_id} ({title}) ignored")
    if not rows:
        log.warning(f"No events found in {url}")
    return rows


def generate_muni_csv(region, muni):
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{region}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, '..', region, f'{region}.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV {region}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        return

    start_date, end_date = parse_config.date_range(config)
    start, end = start_date.date().isoformat(), end_date.date().isoformat()
    rows = []
    if 'commune' in muni:
        tours = [{'slug': slug} for slug in zone_slugs(muni['commune'])]
    else:
        tours = muni['tours']
    for tour in tours:
        rows.extend(rows_for_zone(region, muni, tour['slug'], start, end, tour))
        time.sleep(PAUSE)
    # gleiche Termine aus mehreren Typen (z.B. Kompost und Gartenabfälle) nur einmal
    rows = list({(r['area'], r['col_date'], r['waste_type']): r for r in rows}.values())
    if not rows:
        raise ValueError(f"No events found for {region}")

    log.info(f"Start writing {region}.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)


# a failing region does not stop the others
failed = []
for region, muni in municipalities.items():
    try:
        generate_muni_csv(region, muni)
    except Exception:
        log.exception(f"Error in memodechets.py for {region}")
        failed.append(region)

if failed:
    log.error(f"Failed regions: {', '.join(failed)}")
    sys.exit(1)
