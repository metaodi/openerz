#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare freshly downloaded calendar CSVs with the frozen cache files.

Run the region scripts with OPENERZ_REFRESH=1 first, so that they download
the data instead of copying the cache. This script then compares
csv/<region>/<region>.csv with the cache file of each region (only entries
from today on) and writes a markdown report.
With --apply the changed CSVs are copied to their cache file (cache/<region>.csv).

Regions with many areas (e.g. streets in Luzern) cache their calendar per tour
and the mapping area -> tour separately (config `cache: areas`). For them
csv/<region>/<region>_tours.csv is compared with the calendar cache and
csv/<region>/<region>_areas.csv with the mapping (replaced as a whole).

With --only-downloaded, regions without a downloaded CSV are left out of the report instead of
being reported as failed (the refresh workflow uses it when only some region scripts were run).

With --skipped DIR, the regions of the files DIR/<region>.txt (containing the date of the last successful download)
are reported as skipped: their script was not downloaded because of its interval (.github/refresh_intervals.yml).

Usage:
  compare_data.py [--report report.md] [--changed changed.txt] [--failed failed.txt] [--skipped DIR] [--only-downloaded] [--apply]
"""

import argparse
import csv
import datetime
import logging
import os
import pathlib
import sys

import yaml

from openerzpy.file.cache import write_areas

ROOT = pathlib.Path(__file__).resolve().parent

log = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)


CALENDAR_HEADER = ["region", "zip", "area", "station", "waste_type", "col_date", "description"]


def load_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def row_key(r):
    return (r.get("area") or "", r.get("station") or "", r["waste_type"], r["col_date"])


def future_keys(rows, cutoff, end):
    return {row_key(r) for r in rows if cutoff <= r.get("col_date", "") <= end}


def last_date(rows):
    return max((r["col_date"] for r in rows if r.get("col_date")), default=None)


def config_range(config):
    return str(config["start_date"]), str(config["end_date"])


def in_range(rows, start, end):
    return [r for r in rows if start <= r.get("col_date", "") <= end]


def merge_rows(old_rows, new_rows, cutoff, start, end):
    """
    Entries before cutoff from the cache, from cutoff on from the source, limited to start..end.
    Entries of waste types the source doesn't provide (e.g. added by config rules) are kept from the cache.
    """
    new_types = {r["waste_type"] for r in new_rows}
    rows = [r for r in old_rows if r.get("col_date", "") < cutoff or r["waste_type"] not in new_types]
    rows += [r for r in new_rows if r.get("col_date", "") >= cutoff]
    return in_range(rows, start, end)


def write_cache(path, rows):
    """Write the rows in a stable format (sorted, all values quoted), so that the diff only shows real changes."""
    unique = {}
    for r in rows:
        unique.setdefault(row_key(r), r)
    out = sorted(
        unique.values(),
        key=lambda r: (r["col_date"], r.get("area") or "", r["waste_type"], r.get("station") or ""),
    )
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CALENDAR_HEADER, quoting=csv.QUOTE_ALL, extrasaction="ignore")
        writer.writeheader()
        for r in out:
            writer.writerow({k: r.get(k) or "" for k in CALENDAR_HEADER})


def area_changes(old_rows, new_rows):
    """Return (added, removed, changed) areas of the mapping area -> tour(s)."""
    old, new = {}, {}
    for rows, tours in ((old_rows, old), (new_rows, new)):
        for r in rows:
            tours.setdefault((r["region"], r["area"]), set()).add(r["tour"])
    added = new.keys() - old.keys()
    removed = old.keys() - new.keys()
    changed = {k for k in old.keys() & new.keys() if old[k] != new[k]}
    return added, removed, changed


def cache_configs():
    for cfg_path in sorted((ROOT / "config" / "regions").glob("*.yml")):
        config = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        cache_file = (config.get("cache") or {}).get("calendar")
        if cache_file:  # regions generated from config rules don't have an external source
            yield config, cache_file


def trim_caches():
    for config, cache_file in cache_configs():
        path = ROOT / cache_file
        if not path.exists():
            continue
        start, end = config_range(config)
        rows = load_csv(path)
        kept = in_range(rows, start, end)
        write_cache(path, kept)
        if len(kept) != len(rows):
            log.info(f"{cache_file}: removed {len(rows) - len(kept)} entries outside {start}..{end}")


def load_skipped(directory):
    """Return {region: date of the last successful download} of the files <directory>/<region>.txt."""
    if not directory or not os.path.isdir(directory):
        return {}
    return {
        path.stem: path.read_text(encoding="utf-8").strip()
        for path in sorted(pathlib.Path(directory).glob("*.txt"))
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", help="write markdown report to this file")
    parser.add_argument("--changed", help="write paths of changed CSVs to this file")
    parser.add_argument("--failed", help="file with regions whose script failed (one per line)")
    parser.add_argument("--skipped", help="directory with <region>.txt of regions skipped because of their interval")
    parser.add_argument("--only-downloaded", action="store_true",
                        help="skip regions without a downloaded CSV instead of reporting them as failed")
    parser.add_argument("--apply", action="store_true", help="update the cache files of the changed regions")
    parser.add_argument("--trim", action="store_true", help="only limit the cache files to start_date/end_date (and normalize their format)")
    args = parser.parse_args()

    if args.trim:
        trim_caches()
        return

    cutoff = datetime.date.today().isoformat()
    failed = set()
    if args.failed and os.path.exists(args.failed):
        failed = {line.strip() for line in open(args.failed, encoding="utf-8") if line.strip()}
    skipped = load_skipped(args.skipped)

    rows = []
    changed = []
    for config, cache_file in cache_configs():
        region = config["region"]
        start, end = config_range(config)
        areas_file = config["cache"].get("areas")
        # with a mapping of the areas, the calendar is cached per tour
        new_path = ROOT / "csv" / region / (f"{region}_tours.csv" if areas_file else f"{region}.csv")
        old_path = ROOT / cache_file
        old_rows = load_csv(old_path) if old_path.exists() else []
        old_keys = future_keys(old_rows, cutoff, end)
        old_last = last_date(old_rows)

        new_areas_path = ROOT / "csv" / region / f"{region}_areas.csv"
        if region in skipped:
            rows.append(
                f"| {region} | {old_last or '–'} | – | – | – |"
                f" :pause_button: übersprungen (letzter Abruf {skipped[region]}, siehe `.github/refresh_intervals.yml`) |"
            )
            continue
        if args.only_downloaded and region not in failed and not new_path.exists():
            continue
        if region in failed or not new_path.exists() or (areas_file and not new_areas_path.exists()):
            rows.append(f"| {region} | {old_last or '–'} | – | – | – | :warning: Skript fehlgeschlagen |")
            continue

        new_rows = load_csv(new_path)
        new_keys = future_keys(new_rows, cutoff, end)
        new_last = last_date(new_rows)
        added = new_keys - old_keys
        # some regions add waste types from config rules (e.g. oekibus) that are not part of the source,
        # only count removed entries of waste types the source still provides
        new_types = {k[2] for k in new_keys}
        removed = {k for k in old_keys - new_keys if k[2] in new_types}
        after_end = [r for r in new_rows if r.get("col_date", "") > end]

        areas_changed = False
        areas_note = ""
        if areas_file:
            old_areas_path = ROOT / areas_file
            old_areas = load_csv(old_areas_path) if old_areas_path.exists() else []
            new_areas = load_csv(new_areas_path)
            areas_added, areas_removed, areas_moved = area_changes(old_areas, new_areas)
            areas_changed = bool(areas_added or areas_removed or areas_moved)
            if areas_changed:
                areas_note = (
                    f" (Gebiete: {len(areas_added)} neu, {len(areas_removed)} entfernt,"
                    f" {len(areas_moved)} andere Tour)"
                )

        if not new_keys and old_keys:
            result = ":warning: Quelle liefert keine zukünftigen Termine mehr"
        elif not added and not removed and not areas_changed:
            result = "unverändert"
        else:
            result = ":arrows_counterclockwise: **Aktualisierung verfügbar**" + areas_note
            if removed and len(removed) > len(old_keys) / 2:
                result += " (:warning: mehr als die Hälfte der zukünftigen Termine entfernt, prüfen!)"
            changed.append(str(new_path.relative_to(ROOT)))
            if args.apply:
                if added or removed:
                    write_cache(old_path, merge_rows(old_rows, new_rows, cutoff, start, end))
                    log.info(f"Updated {cache_file} with {new_path.relative_to(ROOT)} (entries from {cutoff} on)")
                if areas_changed:
                    # the mapping is replaced as a whole (areas are not dated)
                    write_areas(ROOT / areas_file, new_areas)
                    log.info(f"Updated {areas_file} with {new_areas_path.relative_to(ROOT)}")
        if after_end:
            result += (
                f" (:information_source: {len(after_end)} Termine nach end_date {end} bis {last_date(after_end)},"
                " nicht übernommen: end_date erweitern)"
            )

        rows.append(f"| {region} | {old_last or '–'} | {new_last or '–'} | {len(added)} | {len(removed)} | {result} |")
        log.info(f"{region}: +{len(added)} -{len(removed)} ({result})")

    report = "\n".join([
        f"## Vergleich Quelle vs. Cache (Termine ab {cutoff})",
        "",
        "| Region | Cache bis | Quelle bis | + neu | − entfernt | Ergebnis |",
        "|---|---|---|---|---|---|",
        *(rows or ["| – | – | – | – | – | keine Daten heruntergeladen |"]),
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
