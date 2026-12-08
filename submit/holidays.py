"""
Public holidays for the rule editor (proposed as exclusions of a region config).

The holidays of lib/holidays.js (used in the PDF calendar) are marked as `default`.
Further, mostly catholic, holidays are listed as well, but only preselected for the cantons
where they are public holidays. The rule editor asks the user to check them against the source.
"""

from datetime import date, timedelta

from dateutil.easter import easter

CANTONS = [
    "AG", "AI", "AR", "BE", "BL", "BS", "FR", "GE", "GL", "GR", "JU", "LU", "NE", "NW",
    "OW", "SG", "SH", "SO", "SZ", "TG", "TI", "UR", "VD", "VS", "ZG", "ZH",
]

ALL = None
CATHOLIC = ["AI", "FR", "JU", "LU", "NW", "OW", "SZ", "TI", "UR", "VS", "ZG"]

# (month, day, name, cantons where it is a public holiday; ALL = everywhere)
FIXED = [
    (1, 1, "Neujahr", ALL),
    (1, 2, "Berchtoldstag", ["AG", "BE", "FR", "GL", "JU", "LU", "NE", "OW", "SG", "SH", "SO", "TG", "VD", "ZG", "ZH"]),
    (1, 6, "Heilige Drei Könige", ["SZ", "TI", "UR"]),
    (3, 19, "Josefstag", ["NW", "SZ", "TI", "UR", "VS"]),
    (5, 1, "Tag der Arbeit", ["BL", "BS", "JU", "NE", "SH", "TG", "TI", "ZH"]),
    (8, 1, "Bundesfeier", ALL),
    (8, 15, "Mariä Himmelfahrt", CATHOLIC + ["AG", "SO"]),
    (11, 1, "Allerheiligen", CATHOLIC + ["AG", "GL", "SG", "SO"]),
    (12, 8, "Mariä Empfängnis", ["AI", "LU", "NW", "OW", "SZ", "TI", "UR", "VS", "ZG"]),
    (12, 25, "Weihnachten", ALL),
    (12, 26, "Stephanstag", ["AG", "AI", "AR", "BE", "BL", "BS", "FR", "GL", "GR", "LU", "NE", "NW",
                             "OW", "SG", "SH", "SO", "SZ", "TG", "TI", "UR", "ZG", "ZH"]),
]

# (offset to Easter Sunday in days, name, cantons)
EASTER = [
    (-2, "Karfreitag", [c for c in CANTONS if c not in ("TI", "VS")]),
    (1, "Ostermontag", [c for c in CANTONS if c not in ("VS",)]),
    (39, "Auffahrt", ALL),
    (50, "Pfingstmontag", [c for c in CANTONS if c not in ("VS",)]),
    (60, "Fronleichnam", CATHOLIC + ["AG", "SO"]),
]


def holidays(year, canton="ZH"):
    """
    Holidays of `year` that are not on a Sunday (no collections on Sundays anyway).
    Returns a sorted list of dicts: date (ISO), name, weekday (0 = Monday), default (bool).
    """
    canton = (canton or "ZH").upper()
    result = []
    for month, day, name, cantons in FIXED:
        result.append((date(year, month, day), name, cantons))
    sunday = easter(year)
    for offset, name, cantons in EASTER:
        result.append((sunday + timedelta(days=offset), name, cantons))
    return [
        {
            "date": d.isoformat(),
            "name": name,
            "weekday": d.weekday(),
            "default": cantons is ALL or canton in cantons,
        }
        for d, name, cantons in sorted(result)
        if d.weekday() != 6
    ]
