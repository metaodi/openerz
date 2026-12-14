#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from recurrent.event_parser import RecurringEvent
from dateutil import rrule
from datetime import datetime, date, timedelta
import yaml
import json
from schema import Schema, And, Or, Use, Optional, SchemaError
import sys
import os
import re
import logging
from pprint import pformat

from openerzpy import holidays as region_holidays


log = logging.getLogger(__name__)

logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.captureWarnings(True)

__location__ = os.path.realpath(
    os.path.join(
        os.getcwd(),
        os.path.dirname(__file__)
    )
)


CANTONS = [
    "AG", "AI", "AR", "BE", "BL", "BS", "FR", "GE", "GL", "GR", "JU", "LU", "NE", "NW",
    "OW", "SG", "SH", "SO", "SZ", "TG", "TI", "UR", "VD", "VS", "ZG", "ZH",
]
REQUIRED_METADATA = ["name", "canton", "bfs"]

# keyword in `exclude`: all holidays of the region (canton or `holidays` of the config, see openerzpy/holidays.py)
HOLIDAYS_KEYWORD = "holidays"


def expand_excludes(config, excludes, start_date, end_date):
    """Replace the keyword `holidays` in a list of exclusions by the holidays of the region."""
    result = []
    for slot in excludes:
        if isinstance(slot, str) and slot.strip().lower() == HOLIDAYS_KEYWORD:
            result += [d.isoformat() for d, _ in region_holidays.region_holidays(config, start_date.date(), end_date.date())]
        else:
            result.append(slot)
    return result


WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
REPLACEMENT_RE = re.compile(r"^(next|previous) (day|" + "|".join(WEEKDAYS) + r")$")


def as_date(value):
    """date for a date or an ISO string, None otherwise."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return None


def replacement_spec(spec, holiday, name):
    """
    The replacement of a holiday from `holiday_replacement` of a collection: a rule
    (e.g. `next day`) or a date for all holidays, or a mapping with the keys `default`,
    the name of a holiday (see config/holidays.yml) or the date of a holiday.
    The date takes precedence over the name, the name over `default`. Without a match: `none`.
    """
    if spec is None:
        return "none"
    if not isinstance(spec, dict):
        return spec
    for key, value in spec.items():
        if as_date(key) == holiday:
            return value
    if name in spec:
        return spec[name]
    return spec.get("default", "none")


def replacement_date(spec, holiday, blocked):
    """
    Replacement date of a collection on `holiday` according to `spec` (rule, date or `none`).
    Rules skip Sundays and the dates in `blocked` (holidays of the region).
    """
    fixed = as_date(spec)
    if fixed:
        return fixed
    rule = str(spec).strip().lower()
    if rule == "none":
        return None
    m = REPLACEMENT_RE.match(rule)
    if not m:
        raise ValueError(
            f"Unknown holiday replacement '{spec}' (next/previous day, next/previous <weekday>, none or a date)."
        )
    step = 1 if m.group(1) == "next" else -1
    target = None if m.group(2) == "day" else WEEKDAYS.index(m.group(2))
    candidate = holiday
    for _ in range(21):
        candidate += timedelta(days=step)
        if candidate.weekday() == 6 or candidate in blocked:
            continue
        if target is None or candidate.weekday() == target:
            return candidate
    raise ValueError(f"No replacement found for {holiday} ('{spec}').")


def holiday_changes(config, collection, scheduled, remaining, start_date, end_date):
    """
    The scheduled dates of a collection that were removed by an exclusion and are holidays of the region,
    as (holiday, name, replacement, fixed) tuples. `replacement` is the replacement date according to
    `holiday_replacement` of the collection, None without replacement. `fixed` is True for a date given
    explicitly in the config: it always applies, even if it is excluded itself (e.g. Saturday 2.1. as
    replacement for Neujahr, although Berchtoldstag is excluded).
    """
    spec = collection.get("holiday_replacement")
    margin = timedelta(days=21)
    holidays = dict(region_holidays.region_holidays(config, (start_date - margin).date(), (end_date + margin).date()))
    result = []
    for day in sorted(scheduled - remaining):
        if day not in holidays:
            continue
        if spec is None:
            result.append((day, holidays[day], None, False))
            continue
        day_spec = replacement_spec(spec, day, holidays[day])
        replacement = replacement_date(day_spec, day, holidays)
        result.append((day, holidays[day], replacement, as_date(day_spec) is not None))
    return result


def holiday_replacements(config, collection, scheduled, remaining, start_date, end_date):
    """
    Replacement dates (`holiday_replacement` of a collection) for the scheduled dates
    that were removed by an exclusion and are holidays of the region, as (date, fixed) tuples
    (see holiday_changes).
    """
    return [
        (replacement, fixed)
        for _, _, replacement, fixed in holiday_changes(config, collection, scheduled, remaining, start_date, end_date)
        if replacement
    ]


def check_holiday_replacements(config):
    """
    Errors in `holiday_replacement` of the collections of a (validated) config: keys must be `default`,
    the name or the date of a holiday of the region, a fixed date under a name only if the holiday
    occurs once in the period of the config.
    """
    start = as_date(config['start_date'])
    end = as_date(config['end_date'])
    holidays = region_holidays.region_holidays(config, start, end)
    dates = {d for d, _ in holidays}
    count = {}
    for _, name in holidays:
        count[name] = count.get(name, 0) + 1
    errors = []
    for waste_type, collections in config['collections'].items():
        for collection in collections or []:
            spec = collection.get('holiday_replacement')
            if not isinstance(spec, dict):
                continue
            for key, value in spec.items():
                where = f"holiday_replacement of {waste_type}: {key}"
                key_date = as_date(key)
                if key_date:
                    if key_date not in dates:
                        errors.append(f"{where} is no holiday of the region in the period of the config")
                elif key != 'default':
                    if key not in region_holidays.names():
                        errors.append(f"{where} is no holiday (see config/holidays.yml)")
                    elif as_date(value) and count.get(key, 0) != 1:
                        errors.append(f"{where}: a fixed date needs the date of the holiday as key "
                                      f"({key} occurs {count.get(key, 0)} times in the period)")
    return errors


def collection_dates(config, collection, start_date, end_date):
    """
    Dates of a collection between start_date and end_date (datetime, inclusive):
    `scheduled` (set of dates of the schedule, before the exclusions), `dates` (set of the final dates,
    with the replacements of excluded holidays) and `holidays` (see holiday_changes).
    """
    ruleset = rrule.rruleset()
    adder = RuleAdder(ruleset, start_date, end_date)
    for slot in collection['schedule']:
        log.debug(f"Adding rule for {slot} (RuleAdder)")
        adder.add_rule(slot)

    # build a new list, so the per-collection excludes do not end up
    # in the config's top-level list and apply to later collections
    excludes = list(config.get('exclude') or []) + list(collection.get('exclude') or [])
    excludes = expand_excludes(config, excludes, start_date, end_date)
    scheduled = {d.date() for d in ruleset.between(start_date, end_date, inc=True)}
    excluder = RuleExcluder(ruleset, start_date, end_date)
    for slot in excludes:
        log.debug(f"Adding rule for {slot} (RuleExcluder)")
        excluder.add_rule(slot)

    # replacement dates for the collections that fall on an excluded holiday
    remaining = {d.date() for d in ruleset.between(start_date, end_date, inc=True)}
    changes = holiday_changes(config, collection, scheduled, remaining, start_date, end_date)
    # replacements from a rule are subject to the excludes, explicit dates always apply
    fixed_dates = set()
    for _, _, replacement, fixed in changes:
        if not replacement:
            continue
        log.debug(f"Adding holiday replacement {replacement}")
        if fixed:
            if start_date.date() <= replacement <= end_date.date():
                fixed_dates.add(replacement)
        else:
            ruleset.rdate(datetime.combine(replacement, datetime.min.time()))

    dates = {d.date() for d in ruleset.between(start_date, end_date, inc=True)} | fixed_dates
    return {'scheduled': scheduled, 'dates': dates, 'holidays': changes}


def generate_events(config_path, verbose=False):
    if verbose:
        log.setLevel(logging.DEBUG)
    config = load_config(config_path)
    region = config['region']
    start_date = datetime.fromisoformat(config['start_date'])
    end_date = datetime.fromisoformat(config['end_date'])

    for waste_type, collections in config['collections'].items():
        if not collections:
            continue
        for collection in collections:
            area = collection.get('area', '')
            station = collection.get('station', '')
            zip_code = config.get('zip') or collection.get('zip', '')
            description = collection.get('description', '')

            col_dates = collection_dates(config, collection, start_date, end_date)['dates']
            for col_date in sorted(col_dates):
                yield {
                    'region': region,
                    'area': area,
                    'zip': zip_code,
                    'station': station,
                    'col_date': col_date.isoformat(),
                    'waste_type': waste_type,
                    'description': description,
                }


def load_config(config_path):
    waste_type_path = os.path.join(__location__, '..', '..', 'config', 'waste_types.yml')
    with open(waste_type_path, 'r') as f:
        waste_types = yaml.safe_load(f)

    schema = Schema({
        "region": And(str, len),
        Optional("status", default="done"): And(str, Or("todo", "in-progress", "done")),
        "start_date": Or(str, And(date, Use(lambda n: n.isoformat()))),
        "end_date": Or(str, And(date, Use(lambda n: n.isoformat()))),
        "collections": {
             Or(*list(waste_types.keys())): Or([
                 {
                     "schedule": [Or(str, And(date, Use(lambda n: n.isoformat())))],
                     Optional("area"): And(Use(str), Use(str.lower), str, len),
                     Optional("zip"): And(Use(int), lambda n: 1000 <= n <= 9999),
                     Optional("station"): And(str, len),
                     Optional("description"): And(str, len),
                     Optional("exclude"): Or([Or(str, And(date, Use(lambda n: n.isoformat())))], None),
                     # replacement dates for holidays: rule or date, or a mapping default/name/date -> rule or date
                     Optional("holiday_replacement"): Or(str, date, {Or(str, date): Or(str, date)}),
                 }
             ], None)
        },
        Optional("zip"): And(Use(int), lambda n: 1000 <= n <= 9999),
        # metadata of the region (website, PDF, research), required by validate_config.py
        Optional("name"): And(str, len),
        Optional("canton"): And(str, Use(str.upper), lambda c: c in CANTONS),
        Optional("bfs"): And(int, lambda n: 1 <= n <= 9999),
        # short description of the areas on the website, e.g. "Zone A–D"
        Optional("area_label"): And(str, len),
        # street: the areas are streets, zip: the areas are zip codes (the website asks for them)
        Optional("area_type"): Or("street", "zip"),
        # villages of the municipality the search of the website should find as well
        Optional("places"): [And(str, len)],
        # holidays of the region (names from config/holidays.yml), replaces the list of the canton,
        # e.g. for the reformed districts of Aargau (without Fronleichnam)
        Optional("holidays"): [And(str, len)],
        Optional("exclude"): Or([Or(str, And(date, Use(lambda n: n.isoformat())))], None),
        Optional("cache"): {
            Optional("calendar"): And(str, len),
            Optional("station"): And(str, len),
            # mapping area -> tour, if `calendar` contains the entries per tour (see cache.expand_areas)
            Optional("areas"): And(str, len),
        },
    })

    with open(config_path, encoding="utf-8") as f:
        config = yaml.safe_load(f)

    validated_config = schema.validate(config)
    log.debug(pformat(validated_config))
    return validated_config


class RuleGenerator(object):
    def __init__(self, ruleset, start_date, end_date):
        self.ruleset = ruleset
        self.start_date = start_date
        self.end_date = end_date
        self.parser = RecurringEvent(now_date=start_date)

    def add_rule(self, slot):
        result = self.parser.parse(slot)
        if self.parser.is_recurring:
            rule = rrule.rrulestr(self.parser.get_RFC_rrule(), dtstart=self.start_date)
            self.rule_action(rule)
        elif isinstance(result, datetime):
            self.date_action(result)
        else:
            raise ValueError(f"Could not find rule for '{slot}'.")

    def rule_action(self, rule):
        raise NotImplementedError("This should never be called")

    def date_action(self, rule_date):
        raise NotImplementedError("This should never be called")


class RuleAdder(RuleGenerator):
    def rule_action(self, rule):
        self.ruleset.rrule(rule)

    def date_action(self, rule_date):
        self.ruleset.rdate(rule_date)


class RuleExcluder(RuleGenerator):
    def rule_action(self, rule):
        ex_dates = list(rule.between(self.start_date, self.end_date, inc=True))
        for d in ex_dates:
            self.ruleset.exdate(d)

    def date_action(self, rule_date):
        self.ruleset.exdate(rule_date)


def date_range(config):
    """
    Return (start_date, end_date) of a config as datetime objects (end exclusive).

    If the environment variable OPENERZ_REFRESH is set, the end date is extended
    to at least 400 days from today, so that new data published in a source
    (e.g. the calendar of next year) can be detected.
    """
    start_date = datetime.fromisoformat(str(config['start_date']))
    # the end of the range is exclusive, add one day to include events on the end date
    end_date = datetime.fromisoformat(str(config['end_date'])) + timedelta(days=1)
    if os.environ.get("OPENERZ_REFRESH"):
        min_end = datetime.combine(date.today(), datetime.min.time()) + timedelta(days=400)
        end_date = max(end_date, min_end)
    return start_date, end_date
