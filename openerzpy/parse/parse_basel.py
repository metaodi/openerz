#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parser for the waste calendars of Basel: one PDF per zone, linked on the website of the canton (bs.ch).

The table on the first page has a row per month and a column per waste type. Household waste has no dates,
only its weekdays in the header and the holidays without collection (red cells).
Every date is checked against the weekday in the header, so a changed layout or a calendar of
another year raises a ValueError instead of returning wrong dates.
"""
import calendar
import datetime
import html
import io
import re

import pypdf

MONTHS = ['Jan', 'Febr', 'März', 'April', 'Mai', 'Juni', 'Juli', 'Aug', 'Sept', 'Okt', 'Nov', 'Dez']
WEEKDAYS = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag']
SHORT_WEEKDAYS = {name[:2]: name for name in WEEKDAYS}

# Kleinsperrgut is collected with the household waste (G-UF: with Grobsperrgut) and has no dates of its own.
# Papier and Karton are collected on the same days, the open data of Basel lists them as Papierabfuhr.
WASTE_TYPES = {
    'Papier': 'paper',
    'Karton': 'paper',
    'Metall': 'metal',
    'Grobsperrgut': 'bulky_goods',
    'Unbrennbares': 'incombustibles',
    'Grüngut': 'organic',
    'Häckseldienst': 'chipping_service',
}
COLUMNS = ['Hauskehricht', 'Kleinsperrgut', *WASTE_TYPES]

month_re = re.compile(rf"^\s*({'|'.join(MONTHS)})\.?\s{{2,}}(.*?)\s{{2,}}\1\.?\s*$")
dates_re = re.compile(r'(?:(?:Mo|Di|Mi|Do|Fr)\. ?)?\d{2}\.(?: ?/ ?(?:(?:Mo|Di|Mi|Do|Fr)\. ?)?\d{2}\.)*')


def find_calendar_links(page, year):
    """Return {zone: URL} of the PDF calendars of a year, empty if they are not published (yet)."""
    section = re.search(rf'<h\d[^>]*>\s*Basler Abfuhrpläne {year}\b.*?</h\d>.*?<ul\b[^>]*>(.*?)</ul>', page, re.S)
    if not section:
        return {}
    links = {}
    for href, text in re.findall(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', section[1], re.S):
        zone = re.match(r'Zone\s+([A-Z](?:-[A-Z]+)?)\b', html.unescape(re.sub(r'<[^>]+>', '', text)).strip())
        if zone:
            links[zone[1].replace('-', '')] = html.unescape(href)
    return links


def _days_of_month(year, month, weekday):
    days = range(1, calendar.monthrange(year, month)[1] + 1)
    dates = [datetime.date(year, month, day) for day in days]
    return [d for d in dates if d.weekday() == WEEKDAYS.index(weekday)]


def _cell_dates(cell, year, month, weekday):
    if cell in ('–', '-'):
        return []
    if cell == f'jeden {weekday}':
        return _days_of_month(year, month, weekday)
    if not dates_re.fullmatch(cell):
        raise ValueError(f"Unexpected cell {cell!r} ({month}/{year})")
    dates = []
    for short, day in re.findall(r'(?:([A-Z][a-z])\. ?)?(\d{2})\.', cell):
        date = datetime.date(year, month, int(day))
        # a few dates are on another weekday, marked with its abbreviation ("Mo. 12.")
        expected = SHORT_WEEKDAYS.get(short, weekday)
        if date not in _days_of_month(year, month, expected):
            raise ValueError(f"{date} is not a {expected}")
        dates.append(date)
    return dates


def parse_table(text, year):
    """Return the collections of the table (layout text of the PDF) as sorted list of (date, waste type)."""
    lines = text.splitlines()
    header = next((i for i, line in enumerate(lines) if sorted(line.split()) == sorted(COLUMNS)), None)
    if header is None:
        raise ValueError("Header of the table not found")
    columns = [c for c in lines[header].split() if c in WASTE_TYPES]

    weekday_line = next((line for line in lines[header:] if len(re.findall('|'.join(WEEKDAYS), line)) > 2), '')
    waste_days = re.match(rf"\s*({'|'.join(WEEKDAYS)}) & ({'|'.join(WEEKDAYS)})\s", weekday_line)
    if not waste_days and 'Täglich zugänglich' not in weekday_line:  # underground containers
        raise ValueError("Weekdays of the household waste not found")
    # the last columns are Grüngut and Häckseldienst, all others have the same weekday
    # (the header of a column may be empty)
    *others, organic, chipping = re.findall('|'.join(WEEKDAYS), re.sub(r'\w+ & \w+', '', weekday_line))
    if len(set(others)) != 1 or columns[-2:] != ['Grüngut', 'Häckseldienst']:
        raise ValueError(f"Unexpected weekdays: {weekday_line.strip()!r}")
    weekdays = {**dict.fromkeys(columns, others[0]), 'Grüngut': organic, 'Häckseldienst': chipping}

    rows = [m for m in map(month_re.match, lines[header:]) if m]
    if [m[1] for m in rows] != MONTHS:
        raise ValueError(f"Unexpected months: {[m[1] for m in rows]}")

    collections = set()
    for month, match in enumerate(rows, start=1):
        cells = re.split(r'\s{2,}', match[2])
        holidays = set()
        if waste_days and re.search(r'\d{2}\. [A-Z][a-z]{2}', cells[0]):
            for holiday in cells.pop(0).split(','):
                holidays.add(datetime.date(year, month, int(re.match(r'\s*(\d{2})\. [A-Z]', holiday)[1])))
        if len(cells) != len(columns):
            raise ValueError(f"Expected {len(columns)} cells, got {cells}")
        if waste_days:
            dates = {d for weekday in waste_days.groups() for d in _days_of_month(year, month, weekday)}
            if not holidays <= dates:
                raise ValueError(f"Holidays {holidays} are not on {waste_days.groups()}")
            collections.update((d, 'waste') for d in dates - holidays)
        for column, cell in zip(columns, cells):
            collections.update((d, WASTE_TYPES[column]) for d in _cell_dates(cell, year, month, weekdays[column]))
    return sorted(collections)


def parse_pdf(content, zone, year):
    """Return the collections of a PDF calendar (bytes) as sorted list of (date, waste type)."""
    text = pypdf.PdfReader(io.BytesIO(content)).pages[0].extract_text(extraction_mode='layout')
    title = re.search(r'Abfuhrdaten Zone ([A-Z](?:-[A-Z]+)?)', text)
    if not title or title[1].replace('-', '') != zone:
        raise ValueError(f"The PDF is not the calendar of zone {zone}")
    return parse_table(text, year)
