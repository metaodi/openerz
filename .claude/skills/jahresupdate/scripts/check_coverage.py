#!/usr/bin/env python3
"""Zeigt pro Region, welchen Zeitraum die generierten Kalender-CSVs abdecken.

Usage:
  uv run .claude/skills/jahresupdate/scripts/check_coverage.py [--year 2027] [region ...]

Ohne Region werden alle csv/<region>/<region>.csv geprüft.
Pro Region: Config-Zeitraum + Status, CSV-Zeitraum, Anzahl Termine im Zieljahr
und Termine pro waste_type/area im Zieljahr (fehlende Kombinationen fallen so auf).
"""
import argparse
import csv
import datetime
import pathlib
from collections import Counter

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--year", type=int, default=datetime.date.today().year + 1)
    p.add_argument("--detail", action="store_true", help="Termine pro waste_type/area anzeigen")
    p.add_argument("regions", nargs="*")
    args = p.parse_args()
    year = str(args.year)

    configs = sorted((ROOT / "config" / "regions").glob("*.yml"))
    for cfg_path in configs:
        region = cfg_path.stem
        if args.regions and region not in args.regions:
            continue
        cfg = yaml.safe_load(cfg_path.read_text())
        cfg_info = f"config {cfg.get('start_date')}..{cfg.get('end_date')} status={cfg.get('status')}"
        if cfg.get("cache"):
            cfg_info += " cache=ja"

        csv_path = ROOT / "csv" / region / f"{region}.csv"
        if not csv_path.exists():
            print(f"-- {region:20} {cfg_info} | KEIN CSV")
            continue
        with csv_path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        dates = sorted(r["col_date"] for r in rows if r.get("col_date"))
        in_year = [r for r in rows if r.get("col_date", "").startswith(year)]
        rng = f"{dates[0]}..{dates[-1]}" if dates else "leer"
        flag = "OK " if in_year else "!! "
        print(f"{flag}{region:20} {cfg_info} | csv {rng} | {len(in_year)} Termine {year}")
        if args.detail and in_year:
            counts = Counter((r["waste_type"], r.get("area") or "-") for r in in_year)
            for (wt, area), n in sorted(counts.items()):
                months = sorted({r["col_date"][5:7] for r in in_year if r["waste_type"] == wt and (r.get("area") or "-") == area})
                print(f"     {wt:18} area={area:6} {n:4}  Monate {months[0]}-{months[-1]} ({len(months)})")


if __name__ == "__main__":
    main()
