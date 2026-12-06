#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check if the OpenERZ API still has collection dates far enough in the future.

For each region the last available date is fetched from the API. If it is
less than --days in the future, the region is reported as outdated.

With --issues, a GitHub issue (label `data-coverage`) is opened for each
outdated region and closed again as soon as the region has enough data.
This requires the `gh` CLI with a token that can write issues.

Usage:
  check_data_coverage.py [--days 14] [--api URL] [--issues] [region ...]
"""

import argparse
import datetime
import json
import logging
import os
import pathlib
import subprocess
import sys
import urllib.parse
import urllib.request

import yaml

ROOT = pathlib.Path(__file__).resolve().parent
LABEL = "data-coverage"
TITLE = "Keine aktuellen Abfuhrdaten: {region}"

log = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)


def load_configs(regions):
    configs = {}
    for path in sorted((ROOT / "config" / "regions").glob("*.yml")):
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        region = config["region"]
        if regions and region not in regions:
            continue
        configs[region] = config
    return configs


def last_date(api, region):
    query = urllib.parse.urlencode({"region": region, "sort": "date:desc", "limit": 1})
    with urllib.request.urlopen(f"{api}?{query}", timeout=60) as response:
        data = json.load(response)
    result = data.get("result") or []
    if not result:
        return None
    return datetime.date.fromisoformat(result[0]["date"][:10])


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def open_issues():
    out = gh("issue", "list", "--label", LABEL, "--state", "open", "--limit", "200", "--json", "number,title")
    return {issue["title"]: issue["number"] for issue in json.loads(out)}


def issue_body(region, config, last, limit, days):
    last_text = last.isoformat() if last else "keine Daten"
    repo_url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', 'metaodi/openerz')}"
    return f"""Für **{region}** hat die API nur noch Abfuhrdaten bis **{last_text}**.
Erwartet werden Daten mindestens bis {limit.isoformat()} ({days} Tage in der Zukunft).

- Config: [`config/regions/{region}.yml`]({repo_url}/blob/main/config/regions/{region}.yml), \
Zeitraum {config.get('start_date')} bis {config.get('end_date')}, Status `{config.get('status')}`
- API: https://openerz.metaodi.ch/api/calendar.json?region={region}&sort=date:desc

Mögliche Ursachen: Die Gemeinde hat die neuen Daten noch nicht publiziert, die Quelle liefert nur ein
rollendes Zeitfenster (z.B. entsorglos.swiss) oder die neuen Daten wurden noch nicht in `cache/` übernommen bzw. deployt.
Vorgehen siehe `.claude/skills/jahresupdate/SKILL.md`.

_Dieses Issue wird vom Workflow "Check data coverage" erstellt und automatisch geschlossen, sobald wieder genug Daten vorhanden sind._
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=int(os.environ.get("COVERAGE_DAYS") or 14))
    parser.add_argument("--api", default="https://openerz.metaodi.ch/api/calendar.json")
    parser.add_argument("--issues", action="store_true", help="open/close GitHub issues")
    parser.add_argument("regions", nargs="*")
    args = parser.parse_args()

    today = datetime.date.today()
    limit = today + datetime.timedelta(days=args.days)
    configs = load_configs(args.regions)

    outdated = {}
    rows = []
    for region, config in configs.items():
        try:
            last = last_date(args.api, region)
        except Exception as e:
            log.error(f"{region}: API request failed: {e}")
            rows.append(f"| {region} | Fehler | {config.get('status')} | :warning: API-Fehler |")
            continue
        ok = last is not None and last >= limit
        state = ":white_check_mark:" if ok else ":x:"
        rows.append(f"| {region} | {last or '–'} | {config.get('status')} | {state} |")
        log.info(f"{region:22} last date {last} -> {'OK' if ok else 'OUTDATED'}")
        if not ok:
            outdated[region] = (config, last)

    summary = "\n".join([
        f"## Datenabdeckung (Daten erwartet bis {limit.isoformat()})",
        "",
        "| Region | Letztes Datum | Status Config | OK |",
        "|---|---|---|---|",
        *rows,
    ])
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(summary + "\n")

    if not args.issues:
        return

    gh("label", "create", LABEL, "--color", "d93f0b", "--description", "Abfuhrdaten laufen bald aus", "--force")
    existing = open_issues()
    for region, config in configs.items():
        title = TITLE.format(region=region)
        if region in outdated and title not in existing:
            config, last = outdated[region]
            log.info(f"Open issue for {region}")
            gh("issue", "create", "--title", title, "--label", LABEL,
               "--body", issue_body(region, config, last, limit, args.days))
        elif region not in outdated and title in existing and any(f"| {region} |" in r and ":white_check_mark:" in r for r in rows):
            log.info(f"Close issue #{existing[title]} for {region}")
            gh("issue", "close", str(existing[title]),
               "--comment", f"Die API hat wieder Daten über den {limit.isoformat()} hinaus, Issue wird automatisch geschlossen.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("Error in check_data_coverage.py")
        sys.exit(1)
