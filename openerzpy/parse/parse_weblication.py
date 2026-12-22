#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parser for the waste calendar module of the CMS Weblication (``/abfallwirtschaft/abfallkalender/``).

The list of the module only contains the dates from today on. Every entry looks like
``<li class='  indexLI'>…22.12.2026<br/><b><a …>Hauskehricht</a></b>  - Gebiet Ost<div …>``
(single or double quotes, depending on the municipality). The name of the waste type is
the link text, the text after the dash is the name of the zone (area).
"""
import html
import re

entry_re = re.compile(
    r"""indexLI["']>.*?(?P<date>\d{2}\.\d{2}\.\d{4})<br\s*/?>\s*<b>\s*(?:<a[^>]*>)?(?P<name>[^<]+)(?:</a>)?\s*</b>"""
    r"""\s*(?:-\s*(?P<zone>[^<]*))?<""",
    re.S,
)


def _clean(text):
    return re.sub(r'\s+', ' ', html.unescape(text or '')).strip()


def parse_entries(page):
    """Return the list entries of a calendar page as dicts with `col_date` (ISO), `name` and `zone`."""
    entries = []
    for m in entry_re.finditer(page):
        d, mo, y = m['date'].split('.')
        entries.append({
            'col_date': f"{y}-{mo}-{d}",
            'name': _clean(m['name']),
            'zone': _clean(m['zone']),
        })
    return entries
