#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import io
import re
import time
import logging
from datetime import date
import requests
from pypdf import PdfReader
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

# Haldimann AG (Murten) ist der Entsorger im Seebezirk (Kanton Freiburg) und in den angrenzenden Berner Gemeinden.
# Das Portal https://abfuhrplan.haldimannag.ch erzeugt pro Ort und Jahr einen Abfuhrplan als PDF (Formular mit Token).
# Das PDF ist ein Raster mit einer Spalte pro Monat und einer Zeile pro Wochentag, die Abfuhren sind Bilder in den
# Zellen. Welches Bild welche Abfuhr ist, steht in der Legende rechts (Bild links vom Text). Das Skript liest die
# Position der Bilder und der Tageszahlen, Ausweichdaten (rot) sind damit schon berücksichtigt.
FORM_URL = 'https://abfuhrplan.haldimannag.ch/frontend/yearplan-form'
HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; openerz)'}
TIMEOUT = 30

# Pause zwischen zwei Anfragen
PAUSE = 0.6

MONTHS = [
    'Januar', 'Februar', 'März', 'April', 'Mai', 'Juni',
    'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember',
]

# Text in der Legende (ohne «(Container)») -> waste_type, None wird ignoriert
CHRISTMAS_TREE = 'Weihnachtsbaum'
waste_type_map = {
    'Haushaltkehricht': 'waste',
    'Grüngut': 'organic',
    CHRISTMAS_TREE: 'organic',
    'Grüngut - Extern': 'organic',  # monatliche Sammlung am Samstag (Kriechenwil)
    'Sperrgut': 'bulky_goods',
    'Eisen': 'metal',
    'Sperrgut - Extern': 'bulky_goods',  # Mulde an einem Standort in der Gemeinde (Greng)
    'Häckseldienst': 'chipping_service',
    'Container Spülung': None,
    'Industrie': None,
}

# region: Orte im Formular, `location` ist der Wert der Auswahl. Pro Ort (`tours`) optional `area` und `zip`.
# Um eine weitere Gemeinde von Haldimann aufzunehmen, genügt ein Eintrag hier plus die Config der Region.
municipalities = {
    'courgevaux': {'zip': '1796', 'tours': [{'location': 27}]},  # Gurwolf
    'cressier-fr': {'zip': '1785', 'tours': [{'location': 14}]},
    'ferenbalm': {'zip': '3206', 'tours': [{'location': 17}]},
    'finsterhennen': {'zip': '2577', 'tours': [{'location': 18}]},
    'fraeschels': {'zip': '3284', 'tours': [{'location': 20}]},
    'greng': {'zip': '3280', 'tours': [{'location': 24}]},
    'gurbrue': {'zip': '3208', 'tours': [{'location': 25}]},
    'gurmels': {
        'zip': '3212',
        'tours': [
            {'location': 26, 'area': 'Gurmels'},  # inkl. Kleingurmels
            {'location': 9, 'area': 'Cordast', 'zip': '1792'},
            {'location': 28, 'area': 'Guschelmuth', 'zip': '1792'},
            {'location': 36, 'area': 'Liebistorf', 'zip': '3213'},
            {'location': 53, 'area': 'Ulmiz', 'zip': '3214'},  # seit 2026 Teil von Gurmels
            {'location': 57, 'area': 'Wallenbuch', 'zip': '3206'},
        ],
    },
    'kerzers': {'zip': '3210', 'tours': [{'location': 32}]},
    'kleinboesingen': {'zip': '3213', 'tours': [{'location': 33}]},
    'kriechenwil': {'zip': '3179', 'tours': [{'location': 34}]},
    'meyriez': {'zip': '3280', 'tours': [{'location': 39}]},  # Merlach
    'misery-courtion': {'zip': '1721', 'tours': [{'location': 42}]},
    'muenchenwiler': {'zip': '1797', 'tours': [{'location': 47}]},
    'muntelier': {'zip': '3286', 'tours': [{'location': 43}]},
    'ried-bei-kerzers': {'zip': '3216', 'tours': [{'location': 49}]},  # Agriswil hat dieselben Termine
    'siselen': {'zip': '2577', 'tours': [{'location': 52}]},
    'treiten': {'zip': '3226', 'tours': [{'location': 105}]},
    'wileroltigen': {'zip': '3207', 'tours': [{'location': 59}]},
}


def new_session(year):
    """Return a session with the cookies of the form and its token."""
    session = requests.Session()
    session.headers.update(HEADERS)
    r = session.get(f"{FORM_URL}/de/{year}", timeout=TIMEOUT)
    r.raise_for_status()
    token = re.search(r'name="_token"[^>]*value="([^"]+)"', r.text)
    if not token:
        raise ValueError(f"No token in the form {FORM_URL}")
    return session, token.group(1)


def download_plan(session, token, location, year):
    log.info(f"Download plan {year} of location {location}")
    r = session.post(
        FORM_URL,
        data={'_token': token, 'location': location, 'language': 'de', 'year': year},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    if not r.content.startswith(b'%PDF'):
        raise ValueError(f"No PDF for location {location} and year {year}")
    return r.content


def read_page(content):
    """Return images (name, left, center x, center y) and texts (text, x, y) of the first page."""
    images = []
    texts = []

    def image_visitor(operator, operands, cm, tm):
        if operator == b'Do':
            images.append((operands[0], cm[4], cm[4] + cm[0] / 2, cm[5] + cm[3] / 2))

    def text_visitor(text, cm, tm, font, size):
        if text.strip():
            x = cm[0] * tm[4] + cm[2] * tm[5] + cm[4]
            y = cm[1] * tm[4] + cm[3] * tm[5] + cm[5]
            texts.append((text.strip(), x, y))

    page = PdfReader(io.BytesIO(content)).pages[0]
    page.extract_text(visitor_operand_before=image_visitor, visitor_text=text_visitor)
    return images, texts


def parse_plan(content, year):
    """Return the set of (legend text, date) of a plan."""
    images, texts = read_page(content)
    if not any(t == f"Abfuhrplan {year}" for t, _, _ in texts):
        raise ValueError(f"The PDF is not the plan of {year}")

    legend_x = next(x for t, x, _ in texts if t == 'Legende') - 8
    header = sorted((x, t) for t, x, _ in texts if t in MONTHS)
    if [t for _, t in header] != MONTHS:
        raise ValueError(f"Unexpected months in the plan: {header}")
    header_y = next(y for t, _, y in texts if t == MONTHS[0])

    # Tageszahlen («1.» bis «31.»), nach x gruppiert ergeben sie die zwölf Monatsspalten
    days = sorted(
        (x, y, int(t[:-1])) for t, x, y in texts
        if re.fullmatch(r'\d{1,2}\.', t) and x < legend_x and y < header_y
    )
    columns = []
    for x, y, day in days:
        if not columns or x - columns[-1][-1][0] > 25:
            columns.append([])
        columns[-1].append((x, y, day))
    for month, column in enumerate(columns, start=1):
        length = (date(year + month // 12, month % 12 + 1, 1) - date(year, month, 1)).days
        if sorted(day for _, _, day in column) != list(range(1, length + 1)):
            raise ValueError(f"Unexpected days in month {month} of the plan")
    if len(columns) != 12:
        raise ValueError(f"{len(columns)} instead of 12 months in the plan")
    grid_bottom = min(y for _, y, _ in days) - 5

    legend = {}
    events = []
    for name, left, x, y in images:
        if not grid_bottom < y < header_y:
            continue  # Wappen und Logos
        if left > legend_x:
            label = min(
                (t for t in texts if t[1] > left and abs(t[2] + 2 - y) < 10),
                key=lambda t: abs(t[2] + 2 - y),
            )
            legend[name] = re.sub(r'\s*\(Container\)$', '', label[0])
            continue
        month = max(i for i, column in enumerate(columns, start=1) if column[0][0] < x)
        _, day_y, day = min(columns[month - 1], key=lambda d: abs(d[1] + 2.5 - y))
        if abs(day_y + 2.5 - y) > 8:
            raise ValueError(f"No day found for an image in month {month}")
        events.append((name, date(year, month, day)))

    missing = {name for name, _ in events} - set(legend)
    if missing:
        raise ValueError(f"Images without legend: {missing}")
    return {(legend[name], col_date) for name, col_date in events}


def rows_for_tour(region, muni, tour, events):
    rows = {}
    for label, col_date in sorted(events, key=lambda e: (e[0] == CHRISTMAS_TREE, e[1], e[0])):
        if label not in waste_type_map:
            raise ValueError(f"Unknown waste type in the legend: {label}")
        waste_type = waste_type_map[label]
        if not waste_type:
            continue
        key = (waste_type, col_date)
        description = ''
        if label == CHRISTMAS_TREE:
            # am selben Tag wie das Grüngut oder als eigene Tour
            description = 'inkl. Weihnachtsbäume' if key in rows else 'nur Weihnachtsbäume'
        rows[key] = {
            'region': region,
            'area': tour.get('area', ''),
            'zip': tour.get('zip', muni['zip']),
            'col_date': col_date.isoformat(),
            'waste_type': waste_type,
            'description': description,
        }
    return list(rows.values())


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
    start, end = start_date.date(), end_date.date()
    rows = []
    for year in range(start.year, end.year + 1):
        session, token = new_session(year)
        for tour in muni['tours']:
            time.sleep(PAUSE)
            events = parse_plan(download_plan(session, token, tour['location'], year), year)
            rows.extend(rows_for_tour(region, muni, tour, {e for e in events if start <= e[1] <= end}))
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
        log.exception(f"Error in haldimann.py for {region}")
        failed.append(region)

if failed:
    log.error(f"Failed regions: {', '.join(failed)}")
    sys.exit(1)
