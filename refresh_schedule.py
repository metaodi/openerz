#!/usr/bin/env python3
"""Select the region scripts the workflow "Refresh data" skips because of their minimum interval.

Some sources must not be queried on every run (see .github/refresh_intervals.yml). The date of the
last successful download of a script is taken from the history of the workflow: the last job
"Download <script>" with conclusion success (jobs of skipped scripts are named "Download <script> (übersprungen)"
and don't count). A failed download doesn't count either, so the next run tries again.

Writes a JSON object {script: date of the last successful download} of the skipped scripts
to stdout and, with --github-output, as output `skip` of the step.

Usage:
  refresh_schedule.py --scripts '["zeba", "real"]' [--explicit "zeba"] [--ignore-intervals]
                      [--repo owner/name] [--workflow refresh_data.yml] [--github-output]
"""

import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent
INTERVALS = ROOT / ".github" / "refresh_intervals.yml"
JOB_PREFIX = "Download "


def load_intervals(path=INTERVALS):
    """Return {script: minimum days between two downloads}."""
    data = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8")) or {}
    for script, days in data.items():
        if not isinstance(days, int) or days < 1:
            raise ValueError(f"{path}: interval of {script} must be a positive number of days, not {days!r}")
    return data


def last_successes(jobs):
    """
    Return {script: date of its last successful download} of the jobs, given as (name, conclusion, completed_at).
    """
    result = {}
    for name, conclusion, completed_at in jobs:
        if conclusion != "success" or not name.startswith(JOB_PREFIX) or not completed_at:
            continue
        script = name[len(JOB_PREFIX):]
        if " " in script:  # e.g. "Download zeba (übersprungen)"
            continue
        day = datetime.date.fromisoformat(completed_at[:10])
        if script not in result or day > result[script]:
            result[script] = day
    return result


def select_skips(intervals, scripts, successes, today, explicit=(), ignore_intervals=False):
    """Return {script: date of the last successful download} of the scripts to skip."""
    if ignore_intervals:
        return {}
    skips = {}
    for script in scripts:
        days = intervals.get(script)
        last = successes.get(script)
        if days and script not in explicit and last and (today - last).days < days:
            skips[script] = last
    return skips


def gh_api(path, jq):
    out = subprocess.run(
        ["gh", "api", "--paginate", path, "--jq", jq],
        check=True, capture_output=True, text=True,
    ).stdout
    return [line for line in out.splitlines() if line]


def fetch_jobs(repo, workflow, since):
    """Jobs (name, conclusion, completed_at) of the runs of the workflow created since the date (all branches)."""
    current = os.environ.get("GITHUB_RUN_ID")
    run_ids = gh_api(
        f"repos/{repo}/actions/workflows/{workflow}/runs?created=>={since.isoformat()}&per_page=100",
        ".workflow_runs[].id",
    )
    jobs = []
    for run_id in run_ids:
        if run_id == current:
            continue
        for line in gh_api(
            f"repos/{repo}/actions/runs/{run_id}/jobs?per_page=100",
            '.jobs[] | [.name, .conclusion // "", .completed_at // ""] | @tsv',
        ):
            jobs.append(tuple(line.split("\t")))
    return jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scripts", required=True, help="JSON list of the region scripts of this run")
    parser.add_argument("--explicit", default="", help="scripts named explicitly (space separated): never skipped")
    parser.add_argument("--ignore-intervals", action="store_true", help="skip no script")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"), help="owner/name")
    parser.add_argument("--workflow", default="refresh_data.yml")
    parser.add_argument("--github-output", action="store_true", help="write output `skip` to $GITHUB_OUTPUT")
    args = parser.parse_args()

    scripts = json.loads(args.scripts)
    explicit = set(args.explicit.split())
    intervals = load_intervals()
    today = datetime.date.today()

    candidates = [s for s in scripts if s in intervals and s not in explicit]
    skips = {}
    if candidates and not args.ignore_intervals:
        since = today - datetime.timedelta(days=max(intervals[s] for s in candidates))
        try:
            successes = last_successes(fetch_jobs(args.repo, args.workflow, since))
        except subprocess.CalledProcessError as e:
            # don't fail the whole run, download all scripts instead
            print(f"::warning::Verlauf des Workflows nicht lesbar, kein Skript übersprungen: {e.stderr.strip()}",
                  file=sys.stderr)
            successes = {}
        skips = select_skips(intervals, scripts, successes, today, explicit, args.ignore_intervals)

    for script, last in sorted(skips.items()):
        print(
            f"::notice::{script} übersprungen: letzter erfolgreicher Abruf am {last.isoformat()},"
            f" Intervall {intervals[script]} Tage (.github/refresh_intervals.yml)",
            file=sys.stderr,
        )
    result = json.dumps({s: d.isoformat() for s, d in sorted(skips.items())})
    print(result)
    if args.github_output:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"skip={result}\n")


if __name__ == "__main__":
    main()
