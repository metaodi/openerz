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

            ruleset = rrule.rruleset()
            adder = RuleAdder(ruleset, start_date, end_date)
            for slot in collection['schedule']:
                log.debug(f"Adding rule for {slot} (RuleAdder)")
                adder.add_rule(slot)

            # build a new list, so the per-collection excludes do not end up
            # in the config's top-level list and apply to later collections
            excludes = list(config.get('exclude') or []) + list(collection.get('exclude') or [])
            excludes = expand_excludes(config, excludes, start_date, end_date)
            excluder = RuleExcluder(ruleset, start_date, end_date)
            for slot in excludes:
                log.debug(f"Adding rule for {slot} (RuleExcluder)")
                excluder.add_rule(slot)
        
            for col_date in ruleset.between(start_date, end_date, inc=True):
                yield {
                    'region': region,
                    'area': area,
                    'zip': zip_code,
                    'station': station,
                    'col_date': col_date.date().isoformat(),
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
                     Optional("exclude"): Or([str], [And(date, Use(lambda n: n.isoformat()))], None),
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
