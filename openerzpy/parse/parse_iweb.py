# -*- coding: utf-8 -*-
"""Parser for the waste collection table of municipality websites built with i-web.

Many municipalities with an i-web website have a page (often `/abfalldaten` or `/abfall`)
with a table `icmsTable-abfallsammlung`. The rows of the table are embedded as JSON in the
attribute `data-entities`. Some municipalities list single collection dates there
(with a column `_anlassDate`), others only describe recurring collections.
The table usually only contains collections from today on.
"""

import html
import json
import re


def parse_abfallsammlung(page):
    """
    Yield (name, iso_date, entry) for each dated row of the table `icmsTable-abfallsammlung`.

    `name` is the plain text name of the collection, `iso_date` the date as YYYY-MM-DD,
    `entry` the raw row (e.g. to read `abfallkreisNameList`).
    """
    m = re.search(r'id="icmsTable-abfallsammlung"[^>]*data-entities="([^"]*)"', page, re.S)
    if not m:
        raise ValueError("Table icmsTable-abfallsammlung not found")
    entities = json.loads(html.unescape(m.group(1)))
    for entry in entities['data']:
        name = re.sub(r'<[^>]+>', '', html.unescape(entry['name'])).strip()
        if '_anlassDate' not in entry:
            raise ValueError(f"Table has no dates (column _anlassDate missing) for {name}")
        d = re.search(r'(\d{2})\.(\d{2})\.(\d{4})', entry['_anlassDate'])
        if not d:
            raise ValueError(f"No date found for {name}: {entry['_anlassDate']}")
        yield name, f"{d[3]}-{d[2]}-{d[1]}", entry
