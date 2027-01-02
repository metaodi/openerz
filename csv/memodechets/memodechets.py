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
#     `type_map`: {TypeDechetId: waste_type}, übersteuert die Zuordnung (auch für ignorierte Typen) für diese Tour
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
    # Gruppe kleine Gemeinden (Freiburg, Jura, Berner Jura, Neuenburg), alphabetisch
    'broc': {
        'zip': '1636',
        'tours': [{'slug': 'Broc'}],
    },
    'brot-plamboz': {
        'zip': '2318',
        'tours': [{'slug': 'Brot-Plamboz'}],
    },
    'champoz': {
        'zip': '2735',
        'tours': [{'slug': 'Champoz-Champoz'}],
    },
    'corminboeuf': {
        'zip': '1720',
        'tours': [{'slug': 'Corminboeuf'}],
    },
    'cornaux': {
        'zip': '2087',
        'tours': [{'slug': 'Cornaux'}],
    },
    'cottens-fr': {
        'zip': '1741',
        'tours': [{'slug': 'Cottens'}],
    },
    'courtedoux': {
        'zip': '2905',
        'tours': [{'slug': 'Courtedoux'}],
    },
    'courtelary': {
        'zip': '2608',
        'tours': [
            {'slug': 'Courtelary-Mont-Crosin', 'area': 'Mont-Crosin'},
            {'slug': 'Courtelary-Village', 'area': 'Village'},
        ],
    },
    'cremines': {
        'zip': '2746',
        'tours': [{'slug': 'Cremines'}],
    },
    'cressier-ne': {
        'zip': '2088',
        'tours': [{'slug': 'Cressier-NE'}],
    },
    'develier': {
        'zip': '2802',
        # Develier und Develier-Dessus haben dieselben Termine (Tour 4304 bzw. 4303), eine Tour genügt
        'tours': [{'slug': 'Develier-Develier'}],
    },
    'echarlens': {
        'zip': '1646',
        'tours': [{'slug': 'Echarlens'}],
    },
    'eschert': {
        'zip': '2743',
        'tours': [{'slug': 'Eschert-Eschert'}],
    },
    'givisiez': {
        'zip': '1762',
        'tours': [{'slug': 'Givisiez'}],
    },
    'grandval': {
        'zip': '2745',
        'tours': [{'slug': 'Grandval'}],
    },
    'grandvillard': {
        'zip': '1666',
        'tours': [{'slug': 'Grandvillard'}],
    },
    'granges-paccot': {
        'zip': '1763',
        'tours': [{'slug': 'Granges-Paccot'}],
    },
    'grolley-ponthaux': {
        'zip': '1772',
        'tours': [{'slug': 'Grolley-Ponthaux'}],
    },
    'haut-intyamon': {
        'zip': '1669',
        'tours': [{'slug': 'Haut-Intyamon'}],
    },
    'la-ferriere': {
        'zip': '2333',
        'tours': [{'slug': 'La-Ferriere'}],
    },
    'lajoux-ju': {
        'zip': '2718',
        'tours': [{'slug': 'Lajoux-JU'}],
    },
    'le-bemont-ju': {
        'zip': '2360',
        'tours': [{'slug': 'Le-Bemont-JU'}],
    },
    'le-noirmont': {
        'zip': '2340',
        'tours': [{'slug': 'Le-Noirmont'}],
    },
    'les-bois': {
        'zip': '2336',
        'tours': [{'slug': 'Les-Bois'}],
    },
    'les-breuleux': {
        'zip': '2345',
        'tours': [{'slug': 'Les-Breuleux'}],
    },
    'les-enfers': {
        'zip': '2363',
        'tours': [{'slug': 'Les-Enfers'}],
    },
    'les-ponts-de-martel': {
        'zip': '2316',
        'tours': [{'slug': 'Les-Ponts-de-Martel'}],
    },
    'lignieres': {
        'zip': '2523',
        'tours': [{'slug': 'Lignieres'}],
    },
    'montfaucon': {
        'zip': '2362',
        'tours': [{'slug': 'Montfaucon-Montfavergier'}],
    },
    'morlon': {
        'zip': '1638',
        # Déchets compostables (36) sind die Öffnungszeiten der Déchetterie verte (di, do, sa), keine Abfuhr
        'tours': [{'slug': 'Morlon', 'skip_types': [36]}],
    },
    'muriaux': {
        'zip': '2338',
        'tours': [{'slug': 'Muriaux'}],
    },
    'pierrafortscha': {
        'zip': '1723',
        # die Gemeinde hat eine deutsche und eine französische Seite mit denselben Terminen
        'tours': [{'slug': 'Pierrafortscha-francais'}],
    },
    'plasselb': {
        'zip': '1737',
        'tours': [{'slug': 'Plasselb'}],
    },
    'plateau-de-diesse': {
        'zip': '2515',
        'tours': [{'slug': 'Plateau-de-Diesse'}],
    },
    'pont-la-ville': {
        'zip': '1649',
        'tours': [{'slug': 'Pont-la-Ville'}],
    },
    'renan': {
        'zip': '2616',
        'tours': [{'slug': 'Renan-BE'}],
    },
    'roches-be': {
        'zip': '2762',
        'tours': [{'slug': 'Roches-BE'}],
    },
    'romont-be': {
        'zip': '2538',
        'tours': [{'slug': 'Romont-BE'}],
    },
    'saicourt': {
        'zip': '2712',
        'tours': [{'slug': 'Saicourt-Le-Fuet-Bellelay'}],
    },
    'saint-brais': {
        'zip': '2364',
        'tours': [{'slug': 'Saint-Brais'}],
    },
    'sauge': {
        'zip': '2536',
        'tours': [{'slug': 'Sauge-Sauge'}],
    },
    'schelten': {
        'zip': '2827',
        'tours': [{'slug': 'Schelten-Schelten'}],
    },
    'sonvilier': {
        'zip': '2615',
        'tours': [
            {'slug': 'Sonvilier-Mont-Soleil-La-Chaux-dAbel', 'area': "Mont-Soleil und La Chaux-d'Abel"},
            {'slug': 'Sonvilier-Village', 'area': 'Village'},
        ],
    },
    'sorens': {
        'zip': '1642',
        # Déchets de jardin (20) sind die Öffnungszeiten der Déchèterie (mi, sa), keine Abfuhr
        'tours': [{'slug': 'Sorens', 'skip_types': [20]}],
    },
    'vallon': {
        'zip': '1565',
        'tours': [{'slug': 'Vallon'}],
    },
    'vaulruz': {
        'zip': '1627',
        # Encombrants (33) sind die Öffnungszeiten der Sperrgut-Mulde (samstags, 1. Dienstag), keine Abfuhr
        'tours': [{'slug': 'Vaulruz', 'skip_types': [33]}],
    },
    'villeret': {
        'zip': '2613',
        'tours': [{'slug': 'Villeret'}],
    },
    'villorsonnens': {
        'zip': '1694',
        'tours': [{'slug': 'Villorsonnens'}],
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
    # Gruppe Berner Jura 2 (Verwaltungskreis Jura bernois)
    'orvin': {
        'zip': '2534',
        'tours': [{'slug': 'Orvin'}],
    },
    'sonceboz-sombeval': {
        'zip': '2605',
        # Déchèterie (99) sind Öffnungstage; «Déchets spéciaux» ist ein einmaliger Sammeltag (Sa 4.9., 9-11 Uhr)
        'tours': [{'slug': 'Sonceboz-Sombeval'}],
    },
    'nods': {
        'zip': '2518',
        # Papier, Sperrgut und Spezialabfälle sind Sammeltage bei der Déchèterie (Fr/Sa) und bleiben drin;
        # die normalen Öffnungstage der Déchèterie (Typ 99) sind ignoriert
        'tours': [{'slug': 'Nods'}],
    },
    'perrefitte': {
        'zip': '2742',
        'tours': [{'slug': 'Perrefitte'}],
    },
    'petit-val': {
        'zip': '2716',
        'tours': [{'slug': 'Petit-Val'}],
    },
    'sorvilier': {
        'zip': '2736',
        'tours': [{'slug': 'Sorvilier'}],
    },
    'pery-la-heutte': {
        'zip': '2603',
        'tours': [{'slug': 'Pery-La-Heutte'}],
    },
    'court': {
        'zip': '2738',
        'tours': [{'slug': 'Court'}],
    },
    'loveresse': {
        'zip': '2732',
        # Kehricht: Conteneur 800 litres (128) wöchentlich montags, entspricht der wöchentlichen Kehrichtabfuhr
        # (Celtor-Säcke) im Guide; die Gemeinde hat keinen anderen Kehrichttyp
        'tours': [{'slug': 'Loveresse', 'type_map': {128: 'waste'}}],
    },
    'belprahon': {
        'zip': '2744',
        'tours': [{'slug': 'Belprahon'}],
    },
    'corcelles-be': {
        'zip': '2747',
        'tours': [{'slug': 'Corcelles-BE'}],
    },
    'mont-tramelan': {
        'zip': '2723',
        'tours': [{'slug': 'Mont-Tramelan'}],
    },
    'rebevelier': {
        'zip': '2717',
        'tours': [{'slug': 'Rebevelier'}],
    },
    'cormoret': {
        'zip': '2612',
        'tours': [
            {'slug': 'Cormoret-Mont-Crosin', 'area': 'Mont-Crosin'},
            {'slug': 'Cormoret-Village', 'area': 'Village'},
        ],
    },
    # Gruppe 4 (Freiburg, Jura, Neuenburg), alphabetisch
    'avry': {
        'zip': '1754',
        'tours': [{'slug': 'Avry'}],
    },
    'giffers': {
        'zip': '1735',
        # Souche et tronc d'arbre (123) ist der Häckseldienst (Daten wie im Guide von Tentlingen)
        'tours': [{'slug': 'Giffers', 'type_map': {123: 'chipping_service'}}],
    },
    'les-genevez-ju': {
        'zip': '2714',
        'tours': [{'slug': 'Les-Genevez-JU'}],
    },
    'matran': {
        'zip': '1753',
        # Déchets de jardin (20) ist nur die Weihnachtsbaum-Abholung am 11.1.
        'tours': [{'slug': 'Matran', 'skip_types': [20]}],
    },
    'prez': {
        'zip': '1746',
        'tours': [{'slug': 'Prez'}],
    },
    'rechthalten': {
        'zip': '1718',
        # Déchets de jardin (20) ist der Häckseldienst (auf Anmeldung, 2 x 2 Tage im März und Oktober)
        'tours': [{'slug': 'Rechthalten', 'type_map': {20: 'chipping_service'}}],
    },
    'rochefort': {
        'zip': '2019',
        # Déchets de jardin (20) sind die «Tournées spéciales branches» (auf Anmeldung). Die Seite
        # «... Champ-du-Moulin» ohne Jahr gibt es seit Januar 2027 nicht mehr
        'tours': [
            {'slug': 'Rochefort-Rochefort', 'area': 'Rochefort', 'type_map': {20: 'chipping_service'}},
            {'slug': 'Rochefort-Brot-Dessous-Fretereules-Champ-du-Moulin-2027',
             'area': 'Brot-Dessous, Fretereules, Champ-du-Moulin', 'zip': '2149',
             'type_map': {20: 'chipping_service'}},
        ],
    },
    'soubey': {
        'zip': '2887',
        'tours': [{'slug': 'Soubey'}],
    },
    'st-silvester': {
        'zip': '1736',
        'tours': [{'slug': 'St-Silvester-Gemeinde-St-Silvester'}],
    },
    'tentlingen': {
        'zip': '1734',
        # die Gemeinde hat eine deutsche und eine französische Seite mit denselben Terminen
        # Souche et tronc d'arbre (123) ist der Häckseldienst (Daten im Guide)
        'tours': [{'slug': 'Tentlingen', 'type_map': {123: 'chipping_service'}}],
    },
    'val-terbi': {
        'zip': '2824',
        'tours': [
            {'slug': 'Val-Terbi-Corban', 'area': 'Corban', 'zip': '2826'},
            {'slug': 'Val-Terbi-Montsevelier', 'area': 'Montsevelier', 'zip': '2828'},
            {'slug': 'Val-Terbi-Vermes', 'area': 'Vermes', 'zip': '2829'},
            {'slug': 'Val-Terbi-Vicques', 'area': 'Vicques'},
        ],
    },
    # Gruppe 5 (Freiburg)
    'bulle': {
        'zip': '1630',
        # Secteur A (Bulle Nord) und B (Bulle Sud / La Tour-de-Trême) haben 2027 genau die gleichen Termine (App und PDF)
        'tours': [{'slug': 'Bulle-Bulle-Nord'}],
    },
    'saint-aubin-fr': {
        'zip': '1566',
        # 33: Öffnungszeiten der Encombrants-Mulde in der Déchèterie, keine Abfuhr
        'tours': [{'slug': 'Saint-Aubin', 'skip_types': [33]}],
    },
    # Gruppe Städte
    'payerne': {
        'zip': '1530',
        # Eine Tour (4138) mit drei Kehricht-Typen, je einer pro Sektor (Plan im Guide des déchets, gleiche Farben im
        # Kalender): 116 (gelb) Secteur ouest di/fr, 130 (rot) Secteur est mo/do, 109 (blau) Hameaux und Trey do.
        # Papier und Karton gilt für alle
        'tours': [
            {'slug': 'Payerne-2026', 'area': 'Secteur Ouest', 'skip_types': [109, 130]},
            {'slug': 'Payerne-2026', 'area': 'Secteur Est', 'skip_types': [109, 116]},
            {'slug': 'Payerne-2026', 'area': 'Hameaux et Trey', 'zip': '1551', 'skip_types': [116, 130]},
        ],
    },
    'lucens': {
        'zip': '1522',
        # Eine Tour (4131) mit drei Kehricht-Typen, Zuordnung laut Beilage der Gemeinde (Annexe 1, gleiche Farben im
        # Kalender): 116 (gelb) Lucens do, 130 (rot) Cremin, Forel und Oulens do, 109 (blau) Brenles, Chesalles und
        # Sarzens mo
        'tours': [
            {'slug': 'Lucens-Cremin-Forel-Oulens-Brenles-Chesalles-Sarzens', 'area': 'Lucens',
             'skip_types': [109, 130]},
            {'slug': 'Lucens-Cremin-Forel-Oulens-Brenles-Chesalles-Sarzens', 'area': 'Cremin, Forel und Oulens',
             'zip': '1526', 'skip_types': [109, 116]},
            {'slug': 'Lucens-Cremin-Forel-Oulens-Brenles-Chesalles-Sarzens',
             'area': 'Brenles, Chesalles und Sarzens', 'zip': '1683', 'skip_types': [116, 130]},
        ],
    },
    'delemont': {
        'zip': '2800',
        # Termine 2027 nur bis Ende März («Suite des tournées dans le nouveau MEMODéchets avril-décembre 2027»)
        'tours': [
            {'slug': 'Delemont-Zone-1-Ville-et-Bellerive', 'area': 'Zone 1 (Ville et Bellerive)'},
            {'slug': 'Delemont-Zone-2-Gare', 'area': 'Zone 2 (Gare)'},
        ],
    },
    # Gruppe Bezirk Delémont: «Conteneur 800 litres» (128, «conteneurs pucés») ist hier nicht die Kehrichtabfuhr der
    # Haushalte (diese bringen die Säcke in die Moloks) und bleibt ignoriert
    'courrendlin': {
        'zip': '2830',
        # «Validité : Janvier - Mars 2027» (die Seite ohne Gültigkeit gibt es seit Januar 2027 nicht mehr); Grüngut nur
        # bis 31.3.
        'tours': [{'slug': 'Courrendlin-Validite-Janvier-Mars-2027-Courrendlin-Rebeuvelier-Vellerat'}],
    },
    'courroux': {
        'zip': '2822',
        'tours': [{'slug': 'Courroux'}],
    },
    'courtetelle': {
        'zip': '2852',
        'tours': [{'slug': 'Courtetelle'}],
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
# Déchets inertes (7), Plantes à incinérer (114), ...
ignored_types = {99, 128, 111, 29, 30, 7, 112, 123, 16, 120, 19, 114}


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
        type_map = tour.get('type_map', {})
        if type_id == 0 or type_id in skip_types:
            continue
        if type_id in type_map:
            waste_types = (type_map[type_id],)
        elif type_id in ignored_types:
            continue
        elif type_id in multi_type_map:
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
