"""
Public holidays of the regions, defined in config/holidays.yml.

A region gets the holidays of its canton (`canton` in the region config), unless the config
lists its holidays itself (`holidays`, names from holidays.yml), e.g. for the districts of Aargau.
Used for the keyword `holidays` in `exclude` (parse_config) and by the rule editor (submit/holidays.py).
The PDF calendar has the same logic in lib/holidays.js.
"""

import os
from datetime import date, timedelta

import yaml
from dateutil.easter import easter

HOLIDAYS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "holidays.yml")

_definitions = None


def definitions():
    global _definitions
    if _definitions is None:
        with open(HOLIDAYS_PATH, encoding="utf-8") as f:
            _definitions = yaml.safe_load(f)["holidays"]
    return _definitions


def names():
    return {entry["name"] for entry in definitions()}


def applies(entry, canton):
    """Whether a holiday of holidays.yml is a holiday in the canton."""
    if "cantons" in entry:
        return canton in entry["cantons"]
    return canton not in entry.get("except", [])


def holiday_date(entry, year):
    if "easter" in entry:
        return easter(year) + timedelta(days=entry["easter"])
    if "sunday" in entry:
        first = date(year, entry["sunday"]["month"], 1)
        sunday = first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (entry["sunday"]["nth"] - 1))
        return sunday + timedelta(days=entry.get("offset", 0))
    month, day = (int(p) for p in entry["date"].split("-"))
    return date(year, month, day)


def region_holidays(config, start, end):
    """
    Holidays of a region config between start and end (dates, inclusive), sorted list of (date, name).
    Canton of Zurich if the config has no canton.
    """
    canton = str(config.get("canton") or "ZH").upper()
    selected = config.get("holidays")
    result = []
    for year in range(start.year, end.year + 1):
        for entry in definitions():
            if selected is not None:
                if entry["name"] not in selected:
                    continue
            elif not applies(entry, canton):
                continue
            d = holiday_date(entry, year)
            if start <= d <= end:
                result.append((d, entry["name"]))
    return sorted(result)
