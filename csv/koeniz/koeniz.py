#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import time
import logging
import requests
from icalendar import Calendar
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

# Köniz publiziert die Abfuhrdaten in der Gemeinde-App (https://koeniz.citymobile.ch, anthrazit-App wie bei Schlieren).
# Pro Ortsteil und Kategorie gibt es ein ICS unter /appl/ical.php?apid=<id>&calhome=6297623.
# Die Feeds enthalten nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
ICS_URL = 'https://koeniz.citymobile.ch/appl/ical.php?apid={apid}&calhome=6297623'
# the server limits the requests: pause between the downloads
DELAY = 2

SHREDDER = 'Schredderdienst Grüngut, Anmeldung erforderlich (Website, Köniz-App oder Telefon 031 970 93 73), CHF 25'
CHRISTMAS_TREE = 'Christbaumabfuhr'

# Ortsteil: (zip, Kehricht+Sperrgut, Grünabfuhr, Papier+Karton, Schredderdienst, Christbaumabfuhr)
areas = {
    'Wabern': ('3084', 9952934, 16234374, 5991191, 14733682, 3280596),
    'Spiegel': ('3095', 15085929, 15895253, 14768079, 9968532, 15378421),
    'Köniz': ('3098', 8547700, 12946931, 12975532, 3216953, 8907115),
    'Schliern': ('3098', 4140740, 15654807, 14629058, 74894, 7223358),
    'Liebefeld': ('3097', 996100, 13308195, 2996893, 13978880, 15903287),
    'Niederwangen': ('3172', 3628341, 1270484, 9208857, 9508774, 12814990),
    'Oberwangen': ('3173', 12802479, 6659436, 339941, 10935681, 9294837),
    'Thörishaus': ('3174', 4861463, 10077184, 12443355, 12594730, 1634508),
    'Gasel': ('3144', 7093268, 1287116, 114967, 10881984, 2766961),
    'Nieder-/Oberscherli': ('3145', 13671506, 8977286, 14651853, 7658104, 16096647),
    'Mittelhäusern': ('3147', 12702751, 236260, 13219810, 4340438, 3936620),
}

# Sperrgut wird zusammen mit dem Kehricht abgeholt, Papier und Karton zusammen.
# Die Christbaumabfuhr (ein Termin im Januar) kommt als Grüngut.
categories = [
    (['waste', 'bulky_goods'], ''),
    (['organic'], ''),
    (['paper', 'cardboard'], ''),
    (['chipping_service'], SHREDDER),
    (['organic'], CHRISTMAS_TREE),
]


def rows_for_feed(apid, area, zip_code, waste_types, description):
    url = ICS_URL.format(apid=apid)
    log.info(f"Download URL: {url}")
    content = None
    for attempt in range(1, 6):
        try:
            content = dl.download_content(url)
            break
        except requests.exceptions.RequestException as e:
            if attempt == 5:
                raise
            # the server blocks for a while after too many requests (429)
            log.warning(f"Download of {url} failed ({e}), retry in {30 * attempt}s")
            time.sleep(30 * attempt)
    time.sleep(DELAY)
    # only VEVENTs are used, the VTIMEZONE contains DTSTARTs as well
    cal = Calendar.from_ical(content)
    rows = []
    for event in cal.walk('VEVENT'):
        col_date = event['DTSTART'].dt
        col_date = col_date.date() if hasattr(col_date, 'date') else col_date
        for waste_type in waste_types:
            rows.append({
                'region': 'koeniz',
                'area': area,
                'zip': zip_code,
                'col_date': col_date.isoformat(),
                'waste_type': waste_type,
                'description': description,
            })
    if not rows:
        raise ValueError(f"No events found in {url}")
    return rows


try:
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', 'koeniz.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, 'koeniz.csv')

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV koeniz.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        sys.exit(0)

    new_rows = []
    for area, (zip_code, *apids) in areas.items():
        for apid, (waste_types, description) in zip(apids, categories):
            new_rows.extend(rows_for_feed(apid, area, zip_code, waste_types, description))

    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing koeniz.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)

except Exception:
    log.exception("Error in koeniz.py")
    sys.exit(1)
