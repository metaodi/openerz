#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check with Claude whether rule-based regions have published new collection dates.

Script regions (config with `cache:`) are refreshed by the workflow "Refresh data".
Rule-based regions (dates from rules in the config, taken by hand from a PDF or website)
cannot be refreshed automatically. For each of them whose config ends within --ahead days,
Claude looks at the known sources (URLs in the config comments and `quelle_url` in
research/gemeinden.csv) with web search/fetch and reports whether a calendar for the
period after `end_date` is published.

With --issues, a GitHub issue (label `neue-quelldaten`) is opened for each region with
new data. Regions with an open issue are not checked again (saves API calls). The issue
is closed automatically as soon as the config covers more than --ahead days again.
This requires the `gh` CLI with a token that can write issues.

Credentials: in GitHub Actions with Workload Identity Federation (ANTHROPIC_FEDERATION_RULE_ID,
ANTHROPIC_ORGANIZATION_ID, optional ANTHROPIC_WORKSPACE_ID and permission `id-token: write`): a fresh
GitHub OIDC token is fetched for every token exchange (GitHub tokens are short-lived and single-use).
Otherwise whatever the Anthropic SDK finds (ANTHROPIC_API_KEY, `ant auth login` profile, ...).

Usage:
  check_sources.py [--ahead 120] [--model MODEL] [--issues] [--dry-run] [region ...]
"""

import argparse
import base64
import csv
import datetime
import json
import logging
import os
import pathlib
import re
import sys
import urllib.request

from check_data_coverage import gh, load_configs

ROOT = pathlib.Path(__file__).resolve().parent
LABEL = "neue-quelldaten"
TITLE = "Neue Abfuhrdaten publiziert: {region}"
DEFAULT_MODEL = "claude-sonnet-5-5"
URL_RE = re.compile(r"https?://[^\s)>\"']+")

log = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)

RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["neu", "nicht_publiziert", "unklar"],
            "description": "neu: Termine nach end_date sind publiziert; nicht_publiziert: noch nichts Neues; "
                           "unklar: Quelle nicht erreichbar oder nicht eindeutig",
        },
        "period": {"type": "string", "description": "Zeitraum der neuen Daten, z.B. '2027' oder '06/2027-05/2028', sonst leer"},
        "urls": {"type": "array", "items": {"type": "string"}, "description": "URLs der neuen Quelle(n), sonst die geprüften"},
        "summary": {"type": "string", "description": "1-3 Sätze auf Deutsch: was gefunden wurde, Besonderheiten (neue Quelle, Änderungen)"},
    },
    "required": ["status", "period", "urls", "summary"],
    "additionalProperties": False,
}

SYSTEM = """Du prüfst für OpenERZ (API für Abfuhrtermine von Schweizer Gemeinden), ob eine Gemeinde \
einen neuen Abfallkalender publiziert hat. Die bisherigen Termine stammen aus einem PDF oder einer Webseite \
der Gemeinde bzw. ihres Entsorgungsverbands und wurden von Hand als Regeln erfasst. \
Prüfe die genannten Quellen mit web_fetch (PDFs sind möglich). Ist dort nichts Neues, suche gezielt mit \
web_search (Gemeindename, Abfallkalender/Entsorgungskalender, Jahr), bleibe aber bei offiziellen Seiten der \
Gemeinde oder des Verbands. Domains nicht raten, Gemeinden mit gleichem Namen in anderen Kantonen beachten.
"neu" nur melden, wenn du konkrete Abfuhrtermine für die Zeit nach dem bisherigen Enddatum gesehen hast \
(nicht nur eine Ankündigung). Kurz und sachlich antworten, keine Termine auflisten."""


def load_research():
    research = {}
    path = ROOT / "research" / "gemeinden.csv"
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            region = row.get("openerz_region")
            if region and region not in research:
                research[region] = row
    return research


def config_urls(region):
    text = (ROOT / "config" / "regions" / f"{region}.yml").read_text(encoding="utf-8")
    urls = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            urls += [u.rstrip(".,;:") for u in URL_RE.findall(line)]
    return urls


def candidates(configs, limit):
    """Rule-based regions whose data ends before `limit`."""
    result = {}
    for region, config in configs.items():
        if config.get("cache"):
            continue  # script region, see refresh_data.yml
        end = config.get("end_date")
        if isinstance(end, str):
            end = datetime.date.fromisoformat(end)
        if end and end < limit:
            result[region] = config
    return result


def build_prompt(region, config, research, today):
    row = research.get(region) or {}
    urls = list(dict.fromkeys(config_urls(region) + ([row["quelle_url"]] if row.get("quelle_url") else [])))
    lines = [
        f"Heute ist der {today.isoformat()}.",
        f"Gemeinde: {config['name']} (Kanton {config['canton']}, BFS {config['bfs']}, PLZ {config.get('zip') or row.get('plz') or '?'})",
        f"OpenERZ-Region: {region}",
        f"Bisherige Daten: {config.get('start_date')} bis {config.get('end_date')}",
        f"Abfallarten: {', '.join(config.get('collections') or {})}",
    ]
    if row.get("plattform") or row.get("verband"):
        lines.append(f"Plattform: {row.get('plattform') or '?'}, Verband: {row.get('verband') or '?'}")
    lines.append("Bekannte Quellen:")
    lines += [f"- {u}" for u in urls] or ["- (keine, bitte suchen)"]
    if row.get("notizen"):
        lines += ["Notizen aus der Recherche:", row["notizen"]]
    lines += ["", f"Sind Abfuhrtermine für die Zeit nach dem {config.get('end_date')} publiziert?"]
    return "\n".join(lines)


def github_oidc_token():
    """Fetch a new GitHub Actions OIDC token for the Anthropic API (called by the SDK on every exchange)."""
    url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=https://api.anthropic.com"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        token = json.load(response)["value"]
    log_claims(token)
    return token


def log_claims(token):
    """Log the claims a federation rule can match on (not secret, the signature is not logged)."""
    global _claims_logged
    if _claims_logged:
        return
    _claims_logged = True
    try:
        payload = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except Exception as e:
        log.warning(f"Could not decode the GitHub OIDC token: {e}")
        return
    keys = ("iss", "sub", "aud", "repository", "repository_owner", "ref", "event_name", "workflow", "job_workflow_ref", "environment")
    log.info("GitHub OIDC token claims: " + ", ".join(f"{k}={claims.get(k)}" for k in keys if k in claims))


_claims_logged = False


def make_client():
    import anthropic

    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        if os.environ.get(name) == "":
            del os.environ[name]  # an empty value would take precedence over federation
    if os.environ.get("ANTHROPIC_FEDERATION_RULE_ID") and os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"):
        log.info("Using Workload Identity Federation with GitHub OIDC tokens")
        return anthropic.Anthropic(credentials=anthropic.WorkloadIdentityCredentials(
            identity_token_provider=github_oidc_token,
            federation_rule_id=os.environ["ANTHROPIC_FEDERATION_RULE_ID"],
            organization_id=os.environ["ANTHROPIC_ORGANIZATION_ID"],
            service_account_id=os.environ.get("ANTHROPIC_SERVICE_ACCOUNT_ID") or None,
            workspace_id=os.environ.get("ANTHROPIC_WORKSPACE_ID") or None,
        ))
    return anthropic.Anthropic()


def ask_claude(client, model, prompt, max_resumes=5):
    tools = [
        {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 8},
        {"type": "web_search_20260318", "name": "web_search", "max_uses": 4},
    ]
    messages = [{"role": "user", "content": prompt}]
    container = None
    for _ in range(max_resumes + 1):
        kwargs = {"container": container} if container else {}
        response = client.beta.messages.create(
            model=model,
            max_tokens=16000,
            system=SYSTEM,
            tools=tools,
            messages=messages,
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": RESULT_SCHEMA}},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            **kwargs,
        )
        if getattr(response, "container", None):
            container = response.container.id
        if response.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": response.content})
    if response.stop_reason == "refusal":
        raise RuntimeError(f"refusal: {response.stop_details}")
    if response.stop_reason not in ("end_turn", "stop_sequence"):
        raise RuntimeError(f"unexpected stop_reason {response.stop_reason}")
    text = "".join(b.text for b in response.content if b.type == "text")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"invalid JSON from model: {text[:200]}") from e


def open_issues():
    out = gh("issue", "list", "--label", LABEL, "--state", "open", "--limit", "200", "--json", "number,title")
    return {issue["title"]: issue["number"] for issue in json.loads(out)}


def issue_body(region, config, result, model):
    repo_url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', 'metaodi/openerz')}"
    urls = "\n".join(f"- {u}" for u in result["urls"]) or "- (keine)"
    return f"""Für **{config['name']}** (`{region}`) sind gemäss automatischer Prüfung neue Abfuhrdaten publiziert.

**Zeitraum:** {result['period'] or '?'}

{result['summary']}

**Quellen:**
{urls}

- Config: [`config/regions/{region}.yml`]({repo_url}/blob/main/config/regions/{region}.yml), \
bisher {config.get('start_date')} bis {config.get('end_date')}

**Vorgehen:** Quelle prüfen und die Config nachführen, siehe `.claude/skills/jahresupdate/SKILL.md` \
(oder mit dem Skill `abfall-orchestrator`, Modus `update`, für mehrere Regionen auf einmal).

_Dieses Issue wurde vom Workflow "Refresh data" (Job "Check sources", Modell `{model}`) erstellt und wird \
automatisch geschlossen, sobald die Config wieder genug weit in die Zukunft reicht. Die Einschätzung stammt von \
einem Sprachmodell und kann falsch sein._
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ahead", type=int, default=int(os.environ.get("SOURCES_AHEAD_DAYS") or 120),
                        help="check regions whose end_date is less than this many days in the future")
    parser.add_argument("--model", default=os.environ.get("SOURCES_MODEL") or DEFAULT_MODEL)
    parser.add_argument("--issues", action="store_true", help="open/close GitHub issues")
    parser.add_argument("--dry-run", action="store_true", help="only list the regions and prompts, do not call Claude")
    parser.add_argument("regions", nargs="*")
    args = parser.parse_args()

    today = datetime.date.today()
    limit = today + datetime.timedelta(days=args.ahead)
    configs = load_configs(args.regions)
    todo = candidates(configs, limit)
    research = load_research()
    log.info(f"{len(todo)} rule-based regions end before {limit.isoformat()}")

    existing = {}
    if args.issues:
        gh("label", "create", LABEL, "--color", "1d76db", "--description", "Gemeinde hat neue Abfuhrdaten publiziert", "--force")
        existing = open_issues()
        # close issues of regions whose config has been updated in the meantime
        for region, config in configs.items():
            title = TITLE.format(region=region)
            if title in existing and region not in todo:
                log.info(f"Close issue #{existing[title]} for {region}")
                gh("issue", "close", str(existing[title]), "--comment",
                   f"Die Config reicht jetzt bis {config.get('end_date')}, Issue wird automatisch geschlossen.")

    client = None
    if not args.dry_run:
        client = make_client()

    rows = []
    new = {}
    checked = failed = 0
    for region, config in todo.items():
        title = TITLE.format(region=region)
        if title in existing:
            rows.append(f"| {region} | {config.get('end_date')} | Issue #{existing[title]} offen | | |")
            continue
        prompt = build_prompt(region, config, research, today)
        if args.dry_run:
            print(f"--- {region}\n{prompt}\n")
            continue
        try:
            result = ask_claude(client, args.model, prompt)
        except Exception as e:
            log.error(f"{region}: check failed: {e}")
            rows.append(f"| {region} | {config.get('end_date')} | :warning: Fehler | | {str(e)[:100]} |")
            failed += 1
            continue
        checked += 1
        log.info(f"{region:22} {result['status']:16} {result['period']}")
        icon = {"neu": ":new:", "nicht_publiziert": ":hourglass:", "unklar": ":grey_question:"}[result["status"]]
        summary = result["summary"].replace("|", "/").replace("\n", " ")
        rows.append(f"| {region} | {config.get('end_date')} | {icon} {result['status']} | {result['period']} | {summary} |")
        if result["status"] == "neu":
            new[region] = (config, result)

    if args.dry_run:
        return

    summary = "\n".join([
        f"## Quellen der Regel-Regionen (Config endet vor {limit.isoformat()})",
        "",
        "| Region | end_date | Ergebnis | Zeitraum | Zusammenfassung |",
        "|---|---|---|---|---|",
        *rows,
    ])
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(summary + "\n")

    if args.issues:
        for region, (config, result) in new.items():
            log.info(f"Open issue for {region}")
            gh("issue", "create", "--title", TITLE.format(region=region), "--label", LABEL,
               "--body", issue_body(region, config, result, args.model))

    if failed and not checked:
        # e.g. authentication failed: make the workflow run fail instead of reporting success
        log.error(f"All {failed} checks failed")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("Error in check_sources.py")
        sys.exit(1)
