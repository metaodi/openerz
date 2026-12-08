"""
Public holidays for the rule editor (proposed as exclusions of a region config).

The holidays are defined in config/holidays.yml (also used for the PDF calendar, see lib/holidays.js).
Holidays that apply to the given canton are marked as `default` (preselected), the others are listed
as well, so the rule editor can ask the user to check them against the source.
"""

import os
from datetime import date, timedelta

import yaml
from dateutil.easter import easter

from openerzpy.parse.parse_config import CANTONS

HOLIDAYS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "holidays.yml")

_definitions = None


def definitions():
    global _definitions
    if _definitions is None:
        with open(HOLIDAYS_PATH, encoding="utf-8") as f:
            _definitions = yaml.safe_load(f)["holidays"]
    return _definitions


def applies(entry, canton):
    if "cantons" in entry:
        return canton in entry["cantons"]
    return canton not in entry.get("except", [])


def holiday_date(entry, year):
    if "easter" in entry:
        return easter(year) + timedelta(days=entry["easter"])
    month, day = (int(p) for p in entry["date"].split("-"))
    return date(year, month, day)


def holidays(year, canton="ZH"):
    """
    Holidays of `year` that are not on a Sunday (no collections on Sundays anyway).
    Returns a sorted list of dicts: date (ISO), name, weekday (0 = Monday), default (bool).
    """
    canton = (canton or "ZH").upper()
    result = sorted(
        (holiday_date(entry, year), entry["name"], applies(entry, canton)) for entry in definitions()
    )
    return [
        {"date": d.isoformat(), "name": name, "weekday": d.weekday(), "default": default}
        for d, name, default in result
        if d.weekday() != 6
    ]


__all__ = ["CANTONS", "holidays"]
