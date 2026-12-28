#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Research the waste collection calendars of municipalities in research/gemeinden.csv with Claude.

For each selected municipality (not yet integrated), Claude searches the official website of the
municipality or its waste association (web search/fetch) and reports where and in which format the
collection calendar is published. The research columns of research/gemeinden.csv are updated
(`status`, `quelle_url`, `format`, `plattform`, `verband`, `naechste_pruefung`, `notizen`), a report is written with --report.

Municipalities and cantons not yet in gemeinden.csv are added first with research/build_gemeinden.py
(official swisstopo data). The selection needs at least one filter, the biggest municipalities come first (--limit caps the costs):

  research_sources.py --gemeinde Allschwil              # one municipality (name or BFS number)
  research_sources.py --kanton SO --bezirk Olten         # a district
  research_sources.py --kanton BL --status recherchiert --limit 10
  research_sources.py --faellig                         # check date (`naechste_pruefung`) reached
  research_sources.py --faellig --kanton LU --list      # only list them, including integrated ones

Credentials as in check_sources.py (Workload Identity Federation in GitHub Actions or the Anthropic SDK defaults).
"""

import argparse
import csv
import datetime
import logging
import os
import pathlib
import re
import subprocess
import sys

from check_sources import DEFAULT_MODEL, ask_claude, make_client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "research"))
import build_gemeinden  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
CSV_PATH = ROOT / "research" / "gemeinden.csv"
STATUSES = ["offen", "recherchiert", "kandidat", "nicht-publiziert", "ungeeignet"]
NOTE_RE = re.compile(r"^\[Claude [^\]]*\] .*? \|\| ")  # automatic note of an earlier run

log = logging.getLogger(__name__)

RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": STATUSES,
            "description": "kandidat: maschinenlesbare Quelle (ICS, API, strukturierte HTML-Tabelle mit Einzelterminen); "
                           "recherchiert: Kalender gefunden, aber nur schwer maschinell lesbar (meist PDF); "
                           "nicht-publiziert: Kalender für das gesuchte Jahr noch nicht online (nur ältere); "
                           "ungeeignet: Gemeinde publiziert grundsätzlich keinen Abfallkalender; offen: Website nicht erreichbar oder unklar",
        },
        "quelle_url": {"type": "string", "description": "beste gefundene Quelle für den Kalender (direkte URL), sonst leer"},
        "format": {"type": "string", "description": "ics, pdf, html, api, app oder keins, kombinierbar mit + (z.B. ics+pdf)"},
        "plattform": {"type": "string", "description": "CMS bzw. Anbieter, z.B. i-web, GOViS, WordPress, entsorglos.swiss; sonst leer"},
        "verband": {"type": "string", "description": "Zweckverband oder Entsorger, falls relevant; sonst leer"},
        "jahr": {"type": "string", "description": "neuestes Jahr bzw. Zeitraum, für den Termine publiziert sind, z.B. 2027"},
        "notiz": {"type": "string", "description": "1-3 Sätze auf Deutsch: Abfallarten, Gebiete/Zonen, Besonderheiten, Zweifel"},
    },
    "required": ["status", "quelle_url", "format", "plattform", "verband", "jahr", "notiz"],
    "additionalProperties": False,
}

SYSTEM = """Du recherchierst für OpenERZ (API für Abfuhrtermine von Schweizer Gemeinden), wo und in welcher Form \
eine Gemeinde ihren Abfallkalender (Abfuhrtermine für Kehricht, Papier, Karton, Grüngut usw.) publiziert. \
Suche mit web_search und öffne die Seiten mit web_fetch (PDFs sind möglich). Nur offizielle Seiten der Gemeinde \
oder ihres Entsorgungsverbands zählen. Domains nicht raten und prüfen, dass Seite und Gemeinde zusammenpassen: \
Es gibt gleichnamige Gemeinden in anderen Kantonen (z.B. ist niederglatt.ch Niederglatt SG, die Gemeinde im \
Kanton Zürich ist niederglatt-zh.ch).
Häufige Plattformen: i-web (Seiten /abfalldaten mit Termintabelle, /abfallorte), GOViS (/public/upload/assets/...), \
entsorglos.swiss (<gemeinde>.entsorglos.swiss/calendar.ics), anthrazit-App (m.<gemeinde>.ch, ICS unter \
/appl/ical.php), Zweckverbände mit gemeinsamen Kalendern (z.B. KVA Thurgau, ZEBA, REAL). Gibt es ein ICS oder eine \
Tabelle mit Einzelterminen, ist das wichtiger als ein PDF.
Kurz und sachlich antworten, keine Termine auflisten. Was du nicht selbst gesehen hast, als unsicher markieren."""


def read_rows():
    with CSV_PATH.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def write_rows(fieldnames, rows):
    # same format as research/build_gemeinden.py
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def split(value):
    return [v.strip() for v in re.split(r"[,\n]", value or "") if v.strip()]


def is_gemeinde(row, gemeinde):
    return build_gemeinden.matches(gemeinde, int(row["bfs_nr"]), row["gemeinde"], row["kanton"])


def missing(rows, gemeinden, kanton):
    """Arguments for research/build_gemeinden.py: municipalities and canton not yet in gemeinden.csv."""
    result = [g for g in gemeinden if not any(is_gemeinde(r, g) for r in rows)]
    if kanton and sum(1 for r in rows if r["kanton"].casefold() == kanton.casefold() and r["status"] != "integriert") == 0:
        result.append(kanton.upper())
    return result


def add_missing(args):
    """Add municipalities/cantons to gemeinden.csv with the official data (research/build_gemeinden.py)."""
    log.info(f"Not yet in gemeinden.csv, adding with research/build_gemeinden.py: {', '.join(args)}")
    subprocess.run([sys.executable, str(ROOT / "research" / "build_gemeinden.py"), *args], check=True)


def target_year(today):
    """Year of the calendar that is looked for: from November on the next one."""
    return today.year + 1 if today.month >= 11 else today.year


def is_due(row, today):
    value = row.get("naechste_pruefung")
    return bool(value) and datetime.date.fromisoformat(value) <= today


def next_check(status, jahr, today):
    """Date of the next check after a research, empty if none is needed."""
    if status == "ungeeignet" or str(target_year(today)) in jahr:
        return ""
    if today.month >= 11 or today.month <= 2:
        return (today + datetime.timedelta(days=14)).isoformat()  # the calendars are published around new year
    return datetime.date(today.year, 12, 1).isoformat()


def select(rows, gemeinden, kanton, bezirk, statuses, limit, due=None):
    """Municipalities to research. With `due` (date) only those to be checked until then, whatever their status."""
    result = []
    found = set()
    for row in rows:
        named = [g for g in gemeinden if is_gemeinde(row, g)]
        if gemeinden and not named:
            continue
        found.update(named)
        if kanton and row["kanton"].casefold() != kanton.casefold():
            continue
        if bezirk and row["bezirk"].casefold() != bezirk.casefold():
            continue
        if due and not is_due(row, due):
            continue
        if row["status"] == "integriert":
            if gemeinden:
                log.warning(f"{row['gemeinde']} ist bereits integriert ({row['openerz_region']}), siehe check_sources.py")
            continue
        if not gemeinden and not due and row["status"] not in statuses:
            continue  # a municipality given by name is researched whatever its status
        result.append(row)
    for gemeinde in gemeinden:
        if gemeinde not in found:
            log.warning(f"Gemeinde {gemeinde!r} nicht gefunden")
    result.sort(key=lambda r: (r["naechste_pruefung"] if due else "", -int(r["einwohner"] or 0)))
    return result[:limit] if limit else result


def build_prompt(row, today):
    lines = [
        f"Heute ist der {today.isoformat()}. Gesucht ist der Abfallkalender {target_year(today)}.",
        f"Gemeinde: {row['gemeinde']} (Kanton {row['kanton']}"
        + (f", Bezirk {row['bezirk']}" if row["bezirk"] else "")
        + f", BFS {row['bfs_nr']}, PLZ {row['plz'] or '?'}, {row['einwohner'] or '?'} Einwohner)",
    ]
    known = {k: row[k] for k in ("status", "quelle_url", "format", "plattform", "verband") if row.get(k)}
    if known:
        lines.append("Bisheriger Stand: " + ", ".join(f"{k}={v}" for k, v in known.items()))
    if row.get("notizen"):
        lines += ["Bisherige Notizen:", row["notizen"]]
    lines += ["", "Wo und in welcher Form ist der Abfallkalender publiziert?"]
    return "\n".join(lines)


def apply_result(row, result, today):
    old_status = row["status"]
    status = result["status"]
    if status == "offen" and old_status in ("recherchiert", "kandidat", "nicht-publiziert"):
        status = old_status  # website unreachable this time: keep what is known
    row["status"] = status
    row["naechste_pruefung"] = next_check(status, result["jahr"], today)
    for key in ("quelle_url", "format", "plattform", "verband"):
        if result[key].strip():
            row[key] = result[key].strip()
    note = result["notiz"].replace("\n", " ").strip()
    if result["jahr"].strip():
        note = f"Neuester Kalender: {result['jahr'].strip()}. {note}"
    old_note = NOTE_RE.sub("", row.get("notizen") or "")
    row["notizen"] = f"[Claude {today.strftime('%d.%m.%Y')}] {note}" + (f" || {old_note}" if old_note else "")


def print_due(rows, gemeinden, kanton, bezirk, today):
    due = [r for r in rows if is_due(r, today)
           and (not gemeinden or any(is_gemeinde(r, g) for g in gemeinden))
           and (not kanton or r["kanton"].casefold() == kanton.casefold())
           and (not bezirk or r["bezirk"].casefold() == bezirk.casefold())]
    due.sort(key=lambda r: (r["status"] != "integriert", r["naechste_pruefung"], r["kanton"], r["gemeinde"]))
    for r in due:
        print(f"{r['naechste_pruefung']}  {r['kanton']}  {r['status']:16}  {r['gemeinde']:28}  {r['quelle_url']}")
    print(f"{len(due)} fällig (davon {sum(r['status'] == 'integriert' for r in due)} integriert)")


def cell(text):
    return (text or "").replace("|", "/").replace("\n", " ")


def main():
    logging.basicConfig(format="%(asctime)s %(levelname)-8s %(message)s", level=logging.INFO, datefmt="%Y-%m-%d %H:%M:%S")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gemeinde", action="append", default=[],
                        help="name or BFS number, several separated by commas or by repeating the option")
    parser.add_argument("--kanton")
    parser.add_argument("--bezirk")
    parser.add_argument("--status", default="offen,recherchiert,kandidat",
                        help="only municipalities with this status (comma separated), ignored for --gemeinde and --faellig")
    parser.add_argument("--faellig", action="store_true",
                        help="only municipalities whose check date (naechste_pruefung) is reached")
    parser.add_argument("--list", action="store_true",
                        help="with --faellig: only list the due municipalities, including integrated ones")
    parser.add_argument("--limit", type=int, default=20, help="maximum number of municipalities (0 = no limit)")
    parser.add_argument("--model", default=os.environ.get("SOURCES_MODEL") or DEFAULT_MODEL)
    parser.add_argument("--report", help="write a Markdown report to this file")
    parser.add_argument("--no-add", action="store_true",
                        help="do not add municipalities or cantons missing in gemeinden.csv (research/build_gemeinden.py)")
    parser.add_argument("--dry-run", action="store_true", help="only list the municipalities and prompts, do not call Claude")
    args = parser.parse_args()

    gemeinden = [g for value in args.gemeinde for g in split(value)]
    if not (gemeinden or args.kanton or args.bezirk or args.faellig):
        parser.error("at least one of --gemeinde, --kanton, --bezirk or --faellig is required")
    if args.list and not args.faellig:
        parser.error("--list needs --faellig")
    statuses = split(args.status)
    unknown = set(statuses) - set(STATUSES)
    if unknown:
        parser.error(f"unknown status {', '.join(sorted(unknown))}, possible: {', '.join(STATUSES)}")

    today = datetime.date.today()
    fieldnames, rows = read_rows()
    if args.list:
        print_due(rows, gemeinden, args.kanton, args.bezirk, today)
        return
    to_add = [] if args.no_add or args.faellig else missing(rows, gemeinden, args.kanton)
    if to_add:
        add_missing(to_add)
        fieldnames, rows = read_rows()
    todo = select(rows, gemeinden, args.kanton, args.bezirk, statuses, args.limit, today if args.faellig else None)
    log.info(f"{len(todo)} municipalities selected")
    if not todo:
        sys.exit(1 if gemeinden else 0)

    client = None if args.dry_run else make_client()
    table = []
    done = failed = 0
    for row in todo:
        prompt = build_prompt(row, today)
        if args.dry_run:
            print(f"--- {row['gemeinde']}\n{prompt}\n")
            continue
        try:
            result = ask_claude(client, args.model, prompt, system=SYSTEM, schema=RESULT_SCHEMA)
        except Exception as e:
            log.error(f"{row['gemeinde']}: research failed: {e}")
            table.append(f"| {row['gemeinde']} | {row['kanton']} | {row['status']} | :warning: Fehler | | | {cell(str(e)[:100])} |")
            failed += 1
            continue
        old_status = row["status"]
        apply_result(row, result, today)
        done += 1
        log.info(f"{row['gemeinde']:24} {old_status} -> {row['status']} {result['format']} {result['quelle_url']}")
        table.append(f"| {row['gemeinde']} | {row['kanton']} | {old_status} | {row['status']} | {cell(result['format'])} "
                     f"| {cell(result['quelle_url'])} | {cell(result['notiz'])} |")
        write_rows(fieldnames, rows)  # after every municipality, so that a cancelled run keeps its results

    if args.dry_run:
        return

    report = "\n".join([
        f"## Recherche der Abfallkalender ({done} recherchiert, {failed} fehlgeschlagen, Modell `{args.model}`)",
        "",
        "| Gemeinde | Kanton | Status bisher | Status neu | Format | Quelle | Notiz |",
        "|---|---|---|---|---|---|---|",
        *table,
    ])
    print(report)
    if args.report:
        pathlib.Path(args.report).write_text(report + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(report + "\n")
    if failed and not done:
        log.error(f"All {failed} researches failed")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        log.exception("Error in research_sources.py")
        sys.exit(1)
