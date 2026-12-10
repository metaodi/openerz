#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import re
import logging
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config
from openerzpy import parse_iweb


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

# Oberwil (BL) publiziert die Sammeltermine als Tabelle (JSON im Attribut `data-entities`)
# auf der Seite "Abfallsammlungen". Die Tabelle enthält nur Termine ab heute, ältere Termine werden
# aus dem Cache übernommen. Die wöchentlichen Abfuhren (Kehricht, Bioabfall) sind Regeln in der Config,
# die Ersatzdaten der Kehrichtabfuhr kommen aus der Tabelle.
calendar_url = 'https://www.oberwil.ch/abfalldaten'

areas = ('Ziegelei', 'Bruderholz')

# Reihenfolge ist relevant: der erste passende Anfang des Namens gilt
waste_type_map = (
    ('Hauskehricht', ('waste', 'bulky_goods'), ''),
    ('Papier und Karton', ('paper', 'cardboard'), ''),
    ('Metall', ('metal',), ''),
    ('Grobsperrgut', ('bulky_goods',), 'Grobsperrgut'),
    ('Häckseldienst', ('chipping_service',), 'Voranmeldung erforderlich'),
    ('Sammlung von verholztem Material', ('organic',), 'Verholztes Material (Voranmeldung erforderlich)'),
    ('Sammlung Weihnachtsbäume', ('organic',), 'Weihnachtsbäume'),
    ('Sonderabfalltag', ('special',), ''),
)
# keine Abfuhr
ignored = ('Bring- und Holtag',)


def rows_for_entry(name, col_date):
    if name.startswith(ignored):
        return []
    for prefix, waste_types, description in waste_type_map:
        if name.startswith(prefix):
            break
    else:
        log.error(f"Could not map {name}")
        raise KeyError(name)

    # "..., Seite Ziegelei" gilt nur für diese Seite, ohne Angabe für die ganze Gemeinde
    m = re.search(r', Seite (\w+)', name)
    area = ''
    if m:
        if m[1] not in areas:
            raise ValueError(f"Unknown area in {name}")
        area = m[1].lower()

    return [{
        'region': 'oberwil-bl',
        'area': area,
        'zip': '4104',
        'col_date': col_date,
        'waste_type': waste_type,
        'description': description,
    } for waste_type in waste_types]


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'oberwil-bl.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'oberwil-bl.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV oberwil-bl.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    log.info(f"Download URL: {calendar_url}")
    page = dl.download(calendar_url)
    new_rows = [
        row
        for name, col_date, _ in parse_iweb.parse_abfallsammlung(page)
        for row in rows_for_entry(name, col_date)
    ]

    # the table only contains entries from today on, older entries are taken from the cache;
    # waste and bulky goods come from rules and from the table (replacement dates)
    rows = cache.merge_with_cache(config, new_rows, source_types=('waste', 'bulky_goods', 'organic'))

    log.info("Start writing oberwil-bl.csv")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in oberwil-bl.py")
    sys.exit(1)
