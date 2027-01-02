#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection dates of municipalities of the AVM (Abfallbewirtschaftungs-Verband Mittelbünden).

The start page of https://abfall.avm-gr.ch/ contains one calendar (current and next year) with the
dates of all places (waste, cardboard and paper). Places (villages) of a municipality are its areas.

Cardboard dates missing in this calendar and the special waste collections are taken from the plans
of the AVM (PDF), see avm_zusatz.yml.

Output per region: csv/<region>/<region>.csv
"""
import sys
import os
import re
import json
import html
import logging
from datetime import date

import yaml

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

CALENDAR_URL = 'https://abfall.avm-gr.ch/'

# region -> places of the calendar: name -> zip code
# (without the places that have no dates at all: Portein, Reischen and Sils Campi)
municipalities = {
    'albula-alvra': {
        'Alvaneu-Bad': 7473, 'Alvaneu-Dorf': 7492, 'Alvaschein': 7451, 'Brienz': 7084, 'Mon': 7458,
        'Solis': 7451, 'Stierva': 7459, 'Surava': 7472, 'Tiefencastel': 7450, 'Vazerol': 7084,
    },
    'andeer': {'Andeer': 7440, 'Clugin': 7440, 'Pignia': 7440},
    'avers': {'Avers': 7447},
    'berguen-filisur': {'Bergün': 7482, 'Filisur': 7477},
    'bonaduz': {'Bonaduz': 7402},
    'cazis': {'Cazis': 7408, 'Präz': 7424, 'Sarn': 7423, 'Tartar': 7422},
    'domat-ems': {'Domat/Ems': 7013},
    'domleschg': {
        'Almens': 7416, 'Feldis': 7404, 'Paspels': 7417, 'Pratval': 7415, 'Rodels': 7415,
        'Scheid': 7419, 'Tomils': 7418,
    },
    'felsberg': {'Felsberg': 7012},
    'ferrera': {'Ferrera': 7444},
    'flerden': {'Flerden': 7426},
    'fuerstenau': {'Fürstenau': 7414},
    'lantsch-lenz': {'Lantsch/Lenz': 7083},
    'masein': {'Masein': 7425},
    'muntogna-da-schons': {'Casti-Wergenstein': 7433, 'Donat': 7433, 'Lohn': 7433, 'Mathon': 7433},
    'rhaezuens': {'Rhäzüns': 7403},
    'rheinwald': {'Hinterrhein': 7438, 'Medels': 7436, 'Nufenen': 7437, 'Splügen': 7435},
    'rongellen': {'Rongellen': 7430},
    'rothenbrunnen': {'Rothenbrunnen': 7405},
    'scharans': {'Scharans': 7412},
    'schmitten-gr': {'Schmitten': 7493},
    'sils-im-domleschg': {'Sils': 7411},
    'sufers': {'Sufers': 7434},
    'surses': {
        'Bivio': 7457, 'Cunter': 7452, 'Marmorera': 7456, 'Mulegns': 7455, 'Riom-Parsonz': 7463,
        'Salouf': 7462, 'Savognin': 7460, 'Sur': 7456, 'Tinizong-Rona': 7453,
    },
    'tamins': {'Tamins': 7015},
    'thusis': {'Mutten': 7431, 'Thusis': 7430},
    'trin': {'Trin': 7014},
    'tschappina': {'Obertschappina': 7428, 'Tschappina': 7428},
    'urmein': {'Oberurmein': 7427, 'Urmein': 7427},
    'zillis-reischen': {'Zillis': 7432},
}

waste_type_map = {
    'kehricht': 'waste',
    'karton': 'cardboard',
    'papier': 'paper',
}

MONTHS = [
    'januar', 'februar', 'märz', 'april', 'mai', 'juni',
    'juli', 'august', 'september', 'oktober', 'november', 'dezember',
]


def parse_calendar(text):
    """
    Return {name of the place: set of (waste type, date)} of the calendar on the start page.
    The dates of a place are marked as dots with the classes "<type> <id of the place>".
    """
    ids = json.loads(re.search(r'community_ids\s*=\s*(\[.*?\])', text).group(1))
    names = json.loads(re.search(r'community_names\s*=\s*(\[.*?\])', text).group(1))
    places = dict(zip(ids, names))
    events = {name: set() for name in names}

    # split at the headings of the months, e.g. "<h2>M&auml;rz 2027</h2>"
    parts = re.split(r'<h2>([^<\s]+) (20\d\d)</h2>', text)
    for month_name, year, body in zip(parts[1::3], parts[2::3], parts[3::3]):
        month = MONTHS.index(html.unescape(month_name).lower()) + 1
        for cell in body.split('</table>')[0].split('<td')[1:]:
            day = re.search(r'<div class="week(?:day|end)">(\d+)\.', cell)
            if not day:
                continue
            col_date = date(int(year), month, int(day.group(1))).isoformat()
            for kind, place_id in re.findall(r'calendar-dot (\w+) (\d+)', cell):
                events[places[place_id]].add((waste_type_map[kind], col_date))
    return events


def load_supplement():
    with open(os.path.join(__location__, 'avm_zusatz.yml'), encoding='utf-8') as f:
        return yaml.safe_load(f)


def special_collections(supplement, places):
    """
    Return {(place, date): description} of the special waste collections. A place without a collection
    point of its own gets all collections of its municipality.
    """
    result = {}
    municipal = [s for s in supplement['special'] if set(s['communities']) & set(places)]
    for place in places:
        own = [s for s in municipal if place in s['communities']] or municipal
        for s in own:
            result.setdefault((place, s['date'].isoformat()), []).append(s['description'])
    return {key: '; '.join(value) for key, value in result.items()}


def region_rows(region, places, events, supplement):
    rows = []

    def add(place, waste_type, col_date, description=''):
        rows.append({
            'region': region,
            'zip': places[place],
            # regions with a single place have no area
            'area': place if len(places) > 1 else '',
            'station': '',
            'waste_type': waste_type,
            'col_date': col_date,
            'description': description,
        })

    for place in places:
        if not events.get(place):
            raise ValueError(f"{region}: no dates for {place} in the calendar")
        for waste_type, col_date in events[place]:
            add(place, waste_type, col_date)
        years = {d[:4] for t, d in events[place] if t == 'cardboard'}
        for day in supplement['cardboard'].get(place, []):
            if day.isoformat()[:4] not in years:
                add(place, 'cardboard', day.isoformat())

    for (place, col_date), description in special_collections(supplement, places).items():
        add(place, 'special', col_date, description)
    return rows


def check_years(region, config, places, events):
    """
    Raise an error if the calendar has no dates at all for a year of the config (start_date to end_date).
    The AVM sometimes publishes the months of a year without any dates (e.g. while revising the calendar);
    writing the CSV would then remove all dates of that year from the cache.
    Past years are not checked, the AVM removes them from the calendar.
    """
    years = {d[:4] for place in places for _, d in events.get(place, ())}
    first_year = max(int(str(config['start_date'])[:4]), date.today().year)
    for year in range(first_year, int(str(config['end_date'])[:4]) + 1):
        if str(year) not in years:
            raise ValueError(f"{region}: the calendar of {CALENDAR_URL} contains no dates for {year}")


def generate_csvs(selected):
    supplement = load_supplement()
    events = None
    for region in selected:
        config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{region}.yml')
        config = parse_config.load_config(config_path)
        region_dir = os.path.join(__location__, '..', region)
        os.makedirs(region_dir, exist_ok=True)
        csv_path = os.path.join(region_dir, f'{region}.csv')

        if cache.use_cache(config, 'calendar'):
            log.info(f"Load {region}.csv from {config['cache']['calendar']}...")
            cache.copy_file_from_cache(config['cache']['calendar'], csv_path)
            continue

        if events is None:
            log.info(f"Download {CALENDAR_URL}")
            events = parse_calendar(dl.download(CALENDAR_URL))

        check_years(region, config, municipalities[region], events)

        # in refresh mode the end date is extended (e.g. to detect the calendar of the next year)
        start_date, end_date = parse_config.date_range(config)
        start, end = start_date.date().isoformat(), end_date.date().isoformat()
        rows = [
            r for r in region_rows(region, municipalities[region], events, supplement)
            if start <= r['col_date'] < end
        ]
        rows.sort(key=lambda r: (r['col_date'], r['area'], r['waste_type']))
        log.info(f"{region}: {len(rows)} entries between {start} and {end} (exclusive)")
        csv_file.write_calendar_to_csv(csv_path, rows)


try:
    # optionally only some regions, e.g. `avm.py thusis cazis`
    generate_csvs(sys.argv[1:] or list(municipalities))
except Exception:
    log.exception("Error in avm.py")
    sys.exit(1)
