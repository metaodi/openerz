#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare freshly downloaded calendar CSVs with the frozen cache files.

Run the region scripts with OPENERZ_REFRESH=1 first, so that they download
the data instead of copying the cache. This script then compares
csv/<region>/<region>.csv with the cache file of each region (only entries
from today on) and writes a markdown report.
With --apply the changed CSVs are copied to their cache file (cache/<region>.csv).

Usage:
  compare_data.py [--report report.md] [--changed changed.txt] [--failed failed.txt] [--apply]
"""

import argparse
import csv
import datetime
import logging
import os
import pathlib
import shutil
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent

log = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)


def read_rows(path, cutoff):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    keys = {
        (r.get("area") or "", r.get("station") or "", r["waste_type"], r["col_date"])
        for r in rows
        if r.get("col_date", "") >= cutoff
    }
    last = max((r["col_date"] for r in rows if r.get("col_date")), default=None)
    return keys, last


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", help="write markdown report to this file")
    parser.add_argument("--changed", help="write paths of changed CSVs to this file")
    parser.add_argument("--failed", help="file with regions whose script failed (one per line)")
    parser.add_argument("--apply", action="store_true", help="copy the changed CSVs to their cache file")
    args = parser.parse_args()

    cutoff = datetime.date.today().isoformat()
    failed = set()
    if args.failed and os.path.exists(args.failed):
        failed = {line.strip() for line in open(args.failed, encoding="utf-8") if line.strip()}

    rows = []
    changed = []
    for cfg_path in sorted((ROOT / "config" / "regions").glob("*.yml")):
        config = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        region = config["region"]
        cache_file = (config.get("cache") or {}).get("calendar")
        if not cache_file:
            continue  # regions generated from config rules don't have an external source

        new_path = ROOT / "csv" / region / f"{region}.csv"
        old_path = ROOT / cache_file
        old_keys, old_last = read_rows(old_path, cutoff) if old_path.exists() else (set(), None)

        if region in failed or not new_path.exists():
            rows.append(f"| {region} | {old_last or '–'} | – | – | – | :warning: Skript fehlgeschlagen |")
            continue

        new_keys, new_last = read_rows(new_path, cutoff)
        added = new_keys - old_keys
        # some regions add waste types from config rules (e.g. oekibus) that are not part of the source,
        # only count removed entries of waste types the source still provides
        new_types = {k[2] for k in new_keys}
        removed = {k for k in old_keys - new_keys if k[2] in new_types}

        if not new_keys and old_keys:
            result = ":warning: Quelle liefert keine zukünftigen Termine mehr"
        elif not added and not removed:
            result = "unverändert"
        else:
            result = ":arrows_counterclockwise: **Aktualisierung verfügbar**"
            if removed and len(removed) > len(old_keys) / 2:
                result += " (:warning: mehr als die Hälfte der zukünftigen Termine entfernt, prüfen!)"
            changed.append(str(new_path.relative_to(ROOT)))
            if args.apply:
                shutil.copyfile(new_path, old_path)
                log.info(f"Copied {new_path.relative_to(ROOT)} to {cache_file}")

        rows.append(f"| {region} | {old_last or '–'} | {new_last or '–'} | {len(added)} | {len(removed)} | {result} |")
        log.info(f"{region}: +{len(added)} -{len(removed)} ({result})")

    report = "\n".join([
        f"## Vergleich Quelle vs. Cache (Termine ab {cutoff})",
        "",
        "| Region | Cache bis | Quelle bis | + neu | − entfernt | Ergebnis |",
        "|---|---|---|---|---|---|",
        *rows,
    ])
    print(report)

    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(report + "\n")
    if args.changed:
        with open(args.changed, "w", encoding="utf-8") as f:
            f.write("".join(f"{p}\n" for p in changed))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(report + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("Error in compare_data.py")
        sys.exit(1)
