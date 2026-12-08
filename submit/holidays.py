"""
Public holidays for the rule editor (proposed as exclusions of a region config).

The holidays are defined in config/holidays.yml (see openerzpy/holidays.py, also used for the PDF calendar).
Holidays that apply to the given canton are marked as `default` (preselected), the others are listed
as well, so the rule editor can ask the user to check them against the source.
"""

from openerzpy.holidays import applies, definitions, holiday_date
from openerzpy.parse.parse_config import CANTONS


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
