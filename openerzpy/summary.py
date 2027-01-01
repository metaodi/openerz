"""
Summary of the rules of a region config in German, for the page of a municipality on the website
(docs/gemeinde/<region>/, written by docs/_gemeinden.py).

The text is not translated from the rules (`every 2nd and 4th Monday in Jan`), but derived from the
dates each rule generates (openerzpy.parse.parse_config): the simplest pattern (weekly, every n weeks,
n-th weekday of the month) is searched and only used if it reproduces exactly these dates. Otherwise
the dates are listed. A sentence can therefore never contradict the calendar.
"""

import calendar
import logging
import re
from datetime import date, datetime, timedelta

from dateutil import rrule

from openerzpy.parse import parse_config

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
WEEKDAYS_EN = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember"]
ORDINALS = {1: "ersten", 2: "zweiten", 3: "dritten", 4: "vierten", 5: "fünften", -1: "letzten"}

# display names and order of the waste types (as TYPES in docs/assets/js/app.js)
TYPES = {
    "waste": "Kehricht",
    "organic": "Grüngut",
    "paper": "Altpapier",
    "cardboard": "Karton",
    "plastic": "Kunststoff",
    "metal": "Metall",
    "glass": "Glas",
    "incombustibles": "Unbrennbares",
    "bulky_goods": "Sperrgut",
    "special": "Sonderabfall",
    "textile": "Textilien",
    "chipping_service": "Häckseldienst",
    "mobile": "Mobiler Recyclinghof",
    "oekibus": "Ökibus",
}

# a pattern needs at least this many dates (otherwise they are listed), at most every 4 weeks
MIN_PATTERN_DATES = 4
MAX_WEEKS = 4
# a part of a list of dates (see segments) may miss this many dates of its pattern (e.g. holidays)
MAX_MISSING = 2
# longer lists of single dates are not written out (the calendar shows them)
MAX_LISTED_DATES = 12


# ---------- formatting ----------

def fmt_date(d, year=False):
    """«15. März», with year «15. März 2027»."""
    return f"{d.day}. {MONTHS[d.month - 1]}" + (f" {d.year}" if year else "")


def fmt_weekday_date(d, year=False):
    """«Freitag, 15. März»."""
    return f"{WEEKDAYS[d.weekday()]}, {fmt_date(d, year)}"


def join(parts, last=" und "):
    parts = list(parts)
    if len(parts) < 2:
        return "".join(parts)
    return ", ".join(parts[:-1]) + last + parts[-1]


def date_range_text(first, last, year=False):
    """«vom 1. bis 30. März», «vom 15. März bis 22. November», with years where needed."""
    if first.year != last.year:
        return f"vom {fmt_date(first, True)} bis {fmt_date(last, True)}"
    if first.month == last.month:
        return f"vom {first.day}. bis {fmt_date(last, year)}"
    return f"vom {fmt_date(first)} bis {fmt_date(last, year)}"


def month_range_text(first, last, year=False):
    """«im Januar», «im Januar und Februar», «von März bis November», with years where needed."""
    def month(d, with_year):
        return MONTHS[d.month - 1] + (f" {d.year}" if with_year else "")
    if first.year != last.year:
        return f"von {month(first, True)} bis {month(last, True)}"
    if first.month == last.month:
        return f"im {month(first, year)}"
    if last.month - first.month == 1:
        return f"im {month(first, False)} und {month(last, year)}"
    return f"von {month(first, False)} bis {month(last, year)}"


def dates_text(dates, year=False):
    """
    Single dates, consecutive days of a month combined: «12.–14. März und 29.–31. Oktober».
    None if there are too many to list them.
    """
    dates = sorted(set(dates))
    if not dates or len(dates) > MAX_LISTED_DATES:
        return None
    runs = []
    for d in dates:
        if runs and d - runs[-1][-1] == timedelta(days=1) and d.month == runs[-1][-1].month:
            runs[-1].append(d)
        else:
            runs.append([d])
    # the runs of a month share the name of the month: «24. und 31. Dezember»
    months = []
    for run in runs:
        key = (run[0].year, run[0].month)
        if months and months[-1][0] == key:
            months[-1][1].append(run)
        else:
            months.append((key, [run]))
    parts = []
    for i, ((y, m), month_runs) in enumerate(months):
        days = join(f"{r[0].day}.–{r[-1].day}." if len(r) > 1 else f"{r[0].day}." for r in month_runs)
        # the year once per year (at its last month), and only if the dates are not all of one year
        with_year = year and (i == len(months) - 1 or months[i + 1][0][0] != y)
        parts.append(f"{days} {MONTHS[m - 1]}" + (f" {y}" if with_year else ""))
    return join(parts)


# ---------- patterns ----------

def nth_of_month(d):
    return (d.day - 1) // 7 + 1


def is_last_of_month(d):
    return (d + timedelta(days=7)).month != d.month


def days_between(lo, hi):
    d = lo
    while d <= hi:
        yield d
        d += timedelta(days=1)


class Pattern:
    """A weekly or monthly pattern that generates the given dates (see find_pattern)."""

    def __init__(self, kind, weekday, anchor, weeks=1, nths=()):
        self.kind = kind          # weekly | monthly | last
        self.weekday = weekday
        self.anchor = anchor      # a date of the pattern (for every n weeks)
        self.weeks = weeks
        self.nths = tuple(sorted(nths))

    def matches(self, d):
        if d.weekday() != self.weekday:
            return False
        if self.kind == "weekly":
            return (d - self.anchor).days % (7 * self.weeks) == 0
        if self.kind == "last":
            return is_last_of_month(d)
        return nth_of_month(d) in self.nths

    def dates(self, lo, hi):
        return [d for d in days_between(lo, hi) if self.matches(d)]

    def text(self):
        wd = WEEKDAYS[self.weekday]
        if self.kind == "weekly":
            if self.weeks == 1:
                return f"jeden {wd}"
            if self.weeks in ORDINALS:
                return f"jeden {ORDINALS[self.weeks]} {wd}"
            return f"alle {self.weeks} Wochen am {wd}"
        if self.kind == "last":
            return f"am letzten {wd}"
        missing = sorted(set(range(1, 6)) - set(self.nths))
        if len(missing) == 1 and len(self.nths) > 2:
            return f"jeden {wd} ausser dem {ORDINALS[missing[0]]}"
        return f"am {join(ORDINALS[n] for n in self.nths)} {wd}"


def find_pattern(dates, strict=False):
    """
    The simplest pattern that generates exactly these dates between the first and the last, or None.
    `strict`: for parts of a list of dates (see segments), only every week or every second week,
    a monthly pattern has to span three months and be one weekday or the 1st and 3rd / 2nd and 4th.
    """
    dates = sorted(set(dates))
    if len(dates) < MIN_PATTERN_DATES or len({d.weekday() for d in dates}) != 1:
        return None
    weekday = dates[0].weekday()
    gaps = {(b - a).days for a, b in zip(dates, dates[1:])}
    candidates = []
    if len(gaps) == 1 and next(iter(gaps)) % 7 == 0 and next(iter(gaps)) // 7 <= (2 if strict else MAX_WEEKS):
        candidates.append(Pattern("weekly", weekday, dates[0], weeks=next(iter(gaps)) // 7))
    nths = {nth_of_month(d) for d in dates}
    months = (dates[-1].year - dates[0].year) * 12 + dates[-1].month - dates[0].month + 1
    if not strict or (months >= 3 and (len(nths) == 1 or nths in ({1, 3}, {2, 4}))):
        candidates.append(Pattern("monthly", weekday, dates[0], nths=nths))
    if all(is_last_of_month(d) for d in dates):
        candidates.append(Pattern("last", weekday, dates[0]))
    for pattern in candidates:
        if pattern.dates(dates[0], dates[-1]) == dates:
            return pattern
    return None


def weekly_run(dates, i, weeks):
    """
    The longest run of dates from dates[i] on every `weeks` weeks on the same weekday, where at most
    a few dates of the pattern may be missing (e.g. holidays). Dates on other days in between are skipped.
    Returns (dates of the run, missing dates).
    """
    anchor = dates[i]
    step = 7 * weeks
    run, best = [anchor], [anchor]
    for d in dates[i + 1:]:
        if d.weekday() != anchor.weekday() or (d - anchor).days % step:
            continue
        expected = (d - anchor).days // step + 1
        if expected - len(run) - 1 > MAX_MISSING:
            break
        run.append(d)
        # few missing dates compared to the length of the run
        if (expected - len(run)) * 5 <= expected:
            best = list(run)
    expected = [anchor + timedelta(days=step * k) for k in range((best[-1] - anchor).days // step + 1)]
    return best, sorted(set(expected) - set(best))


def segments(dates):
    """
    Split a list of dates into parts that follow a pattern and the remaining single dates,
    e.g. Grüngut every second week in winter and every week in summer.
    Returns ([(dates of the pattern, missing dates), …], single dates).
    """
    rest = sorted(set(dates))
    parts = []
    while True:
        # the longest run first: weekly in summer wins over a run every second week that starts in March
        best, best_key = None, None
        for i in range(len(rest)):
            for weeks in (1, 2):
                run, missing = weekly_run(rest, i, weeks)
                if len(run) >= MIN_PATTERN_DATES and len(run) > 2 * len(missing):
                    key = (len(run), -len(missing), -weeks)
                    if not best_key or key > best_key:
                        best, best_key = (run, missing), key
            end = next((j for j in range(len(rest), i + MIN_PATTERN_DATES - 1, -1)
                        if find_pattern(rest[i:j], strict=True)), None)
            if end and (not best_key or (end - i, 0, 0) > best_key):
                best, best_key = (rest[i:end], []), (end - i, 0, 0)
        if not best:
            break
        parts.append(best)
        rest = [d for d in rest if d not in set(best[0])]
    return sorted(parts, key=lambda p: p[0][0]), rest


def describe(dates, period_start, period_end, year=False):
    """
    One sentence for the dates, e.g. «jeden Montag von März bis November» or «am ersten Samstag im Monat»,
    or None if they follow no simple pattern. The range is left out if the pattern covers the whole
    period of the config.
    """
    dates = sorted(set(dates))
    pattern = find_pattern(dates)
    if not pattern:
        return None
    first, last = dates[0], dates[-1]
    month_start = first.replace(day=1)
    month_end = last.replace(day=calendar.monthrange(last.year, last.month)[1])
    monthly = pattern.kind != "weekly"
    text = pattern.text()
    if pattern.dates(period_start, period_end) == dates:
        rng = "im Monat" if monthly else ""
    elif pattern.dates(month_start, month_end) == dates:
        rng = month_range_text(first, last, year)
        if monthly and (first.year, first.month) != (last.year, last.month):
            rng = "im Monat, " + rng
    elif pattern.dates(period_start, last) == dates:
        rng = ("im Monat " if monthly else "") + f"bis {fmt_date(last, year)}"
    elif pattern.dates(first, period_end) == dates:
        rng = ("im Monat " if monthly else "") + f"ab {fmt_date(first, year)}"
    else:
        rng = ("im Monat " if monthly else "") + date_range_text(first, last, year)
    if pattern.kind == "weekly" and pattern.weeks > 1 and not rng.startswith(("ab ", "vom ")):
        # every second week: which week counts
        rng = (rng + " " if rng else "") + f"(ab {fmt_date(first, year)})"
    return f"{text} {rng}".strip()


# ---------- config ----------

def rule_dates(slot, start, end):
    """Dates of one entry of a schedule between start and end (datetime)."""
    ruleset = rrule.rruleset()
    parse_config.RuleAdder(ruleset, start, end).add_rule(slot)
    return sorted({d.date() for d in ruleset.between(start, end, inc=True)})


def schedule_items(collection, start, end, year, today):
    """Sentences for the schedule of a collection from today on, as (text, first date, last date)."""
    rules, single = [], set()
    for slot in collection["schedule"]:
        explicit = parse_config.as_date(slot)
        if explicit:
            if start.date() <= explicit <= end.date():
                single.add(explicit)
        else:
            rules.append(rule_dates(slot, start, end))
    rules = sorted((r for r in rules if r), key=lambda r: r[0])
    period = (start.date(), end.date())

    all_dates = sorted(set().union(*rules) | single) if rules or single else []
    if not all_dates:
        return []
    text = describe(all_dates, *period, year=year)
    if text:
        return [(text, all_dates[0], all_dates[-1])] if all_dates[-1] >= today else []

    items = []
    # consecutive rules with one pattern are combined (e.g. one rule per year)
    groups = []
    for dates in rules:
        if groups and describe(groups[-1] + dates, *period, year=year):
            groups[-1] = sorted(set(groups[-1] + dates))
        else:
            groups.append(list(dates))
    covered = set()
    for dates in groups:
        covered |= set(dates)
        text = describe(dates, *period, year=year)
        if text:
            items.append((text, dates[0], dates[-1]))
        else:
            items += list_items(dates, period, year, today)
    items = [item for item in items if item[2] >= today]
    extra = sorted(single - covered)
    if extra:
        if items:
            extra = [d for d in extra if d >= today]
            listed = dates_text(extra, year)
            if extra:
                text = f"zusätzlich am {listed}" if listed else f"zusätzlich an {len(extra)} Terminen (siehe Kalender)"
                items.append((text, extra[0], extra[-1]))
        else:
            items = list_items(extra, period, year, today)
    return items


def list_items(dates, period, year, today):
    """
    Dates without one pattern: the parts with a pattern as sentences, the other dates listed,
    as (text, first date, last date), only those from today on.
    """
    parts, single = segments(dates)
    items = []
    for run, missing in parts:
        text = describe(sorted(run + missing), *period, year=year)
        if missing:
            exception = f"ausser am {dates_text(missing, year)}"
            text = text[:-1] + f", {exception})" if text.endswith(")") else f"{text} ({exception})"
        items.append((text, run[0], run[-1]))
    items = sorted((item for item in items if item[2] >= today), key=lambda item: item[1])
    single = [d for d in single if d >= today]
    if single:
        listed = dates_text(single, year)
        if listed:
            text = ("zusätzlich am " if items else "am ") + listed
        else:
            more = "zusätzlich an" if items else "an"
            text = f"{more} {len(single)} {'weiteren ' if items else ''}Terminen (siehe Kalender)"
        items.append((text, single[0], single[-1]))
    return items


def replacement_rule_text(spec):
    """Text for a rule of `holiday_replacement` (e.g. `next day`), None for a mapping or date."""
    if not isinstance(spec, str) or parse_config.as_date(spec):
        return None
    rule = spec.strip().lower()
    if rule == "none":
        return "entfällt sie"
    m = parse_config.REPLACEMENT_RE.match(rule)
    if not m:
        return None
    direction, target = m.groups()
    if target == "day":
        return "findet sie am nächsten Werktag statt" if direction == "next" else "findet sie am Werktag davor statt"
    wd = WEEKDAYS[WEEKDAYS_EN.index(target)]
    return f"findet sie am nächsten {wd} statt" if direction == "next" else f"findet sie am {wd} davor statt"


def area_label(area, zip_areas=False):
    """As areaLabel in docs/assets/js/app.js: «Gebiet A», «PLZ 8001», «Oberdorf»."""
    area = str(area)
    if zip_areas:
        return f"PLZ {area}"
    if len(area) <= 2 and area.isalnum():
        return f"Gebiet {area.upper()}"
    return "".join(p[:1].upper() + p[1:] for p in re.split(r"(\s|-)", area))


def holiday_texts(changes, today, start, end):
    """
    Texts for the holidays of a collection from today on (see parse_config.holiday_changes):
    the replacements, e.g. «Ostermontag (29. März) → Donnerstag, 1. April», and one sentence for the holidays
    without replacement, e.g. «Keine Abfuhr an Ostermontag (29. März) und Auffahrt (6. Mai)».
    The year is only written if the dates are of more than one year. Replacements outside of the period of
    the config (start, end: dates) are not in the calendar and left out.
    """
    changes = [c for c in changes if max(c[0], c[2] or c[0]) >= today and start <= (c[2] or c[0]) <= end]
    year = len({d.year for h, _, r, _ in changes for d in (h, r) if d}) > 1
    replaced = [f"{name} ({fmt_date(h, year)}) → {fmt_weekday_date(r, year)}" for h, name, r, _ in changes if r]
    dropped = [f"{name} ({fmt_date(h, year)})" for h, name, r, _ in changes if not r]
    return replaced, ([f"Keine Abfuhr an {join(dropped)}"] if dropped else [])


def group_content(group):
    """A group without its areas: groups with the same content are combined."""
    return {k: v for k, v in group.items() if k not in ("areas", "area_keys")}


def summarize(config_path, today=None):
    """
    Summary of the rules of a region config for the website:
    {'region', 'start', 'end', 'cache', 'types': [{'type', 'types', 'name', 'groups': [...]}]}
    (waste types with the same rules are combined: `types` lists them, `type` is the first).
    A group are the collections of a waste type with the same text: {'areas': [labels], 'area_keys': [areas of
    the config, empty for all areas], 'items': [texts],
    'holiday_rule': text or None, 'holidays': [texts], 'excluded': [texts], 'station', 'description'}.
    Only rules and dates from today on are listed (`today`, default: the current date).
    """
    logging.getLogger(parse_config.__name__).setLevel(logging.WARNING)
    today = today or date.today()
    config = parse_config.load_config(config_path)
    start = datetime.fromisoformat(config["start_date"])
    end = datetime.fromisoformat(config["end_date"])
    year = start.year != end.year
    zip_areas = config.get("area_type") == "zip"
    order = list(TYPES)
    all_areas = sorted({area_label(c["area"], zip_areas)
                        for cols in config["collections"].values() for c in cols or [] if c.get("area")})

    types = []
    for waste_type, collections in sorted(config["collections"].items(),
                                          key=lambda kv: order.index(kv[0]) if kv[0] in order else 99):
        if not collections:
            continue
        groups = []
        for collection in collections:
            dates = parse_config.collection_dates(config, collection, start, end)
            items = [text for text, _, _ in schedule_items(collection, start, end, year, today)]
            holiday_days = {h for h, _, _, _ in dates["holidays"]}
            holidays, excluded = holiday_texts(dates["holidays"], today, start.date(), end.date())
            dropped = sorted(d for d in dates["scheduled"] - dates["dates"] - holiday_days if d >= today)
            if dropped:
                listed = dates_text(dropped, year)
                excluded.append(f"Keine Abfuhr am {listed}" if listed
                                else f"An {len(dropped)} Terminen fällt die Abfuhr aus (siehe Kalender)")
            if not items and not holidays and not excluded:
                continue
            spec = collection.get("holiday_replacement")
            group = {
                "areas": [area_label(collection["area"], zip_areas)] if collection.get("area") else [],
                "area_keys": [str(collection["area"])] if collection.get("area") else [],
                "items": items,
                "holiday_rule": replacement_rule_text(spec) if holidays else None,
                "holidays": holidays,
                "excluded": excluded,
                "station": collection.get("station", ""),
                "description": collection.get("description", ""),
            }
            same = next((g for g in groups if group_content(g) == group_content(group)), None)
            if same:
                same["areas"] += group["areas"]
                same["area_keys"] += group["area_keys"]
            else:
                groups.append(group)
        if groups:
            # one group for all areas of the region: no labels needed
            if len(groups) == 1 and sorted(groups[0]["areas"]) in ([], all_areas):
                groups[0]["areas"] = []
                groups[0]["area_keys"] = []
            # waste types with the same rules share one entry, e.g. «Kehricht und Sperrgut»
            same = next((t for t in types if t["groups"] == groups), None)
            if same:
                same["types"].append(waste_type)
                same["name"] = join(TYPES.get(t, t) for t in same["types"])
            else:
                types.append({"type": waste_type, "types": [waste_type], "name": TYPES.get(waste_type, waste_type),
                              "groups": groups})

    return {
        "region": config["region"],
        "start": start.date(),
        "end": end.date(),
        "cache": bool(config.get("cache")),
        "types": types,
    }
