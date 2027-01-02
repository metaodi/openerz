"""
OpenERZ submit service: accepts suggestions for new municipalities from the website.

Endpoints:
  GET  /isalive    health check
  GET  /config     settings the website needs (captcha site key, source types)
  GET  /gemeinden  known municipalities and their status (from research/gemeinden.csv)
  POST /preview    validate a region config (YAML) and return the generated dates
  POST /issue      create a GitHub issue for a new municipality
  GET  /feiertage  public holidays of a year and canton (?jahr=2027&kanton=ZH), for the rule editor
  GET  /regionen/<region>  current config of a region (from GitHub), for the rule editor
  POST /pr         create a pull request with a new or changed region config from the rule editor

The service never merges anything: it only creates issues and pull requests (on branches community/*). There are no file uploads: a PDF
calendar must be linked on the website of the municipality, otherwise the rules are described.
See submit/README.md for the configuration.
"""

import csv
import glob
import logging
import os
import re
import tempfile
import threading
import time
import unicodedata
import uuid
from collections import Counter, defaultdict, deque
from datetime import date

import requests
import yaml
from flask import Flask, jsonify, request
from schema import SchemaError

from openerzpy.parse.parse_config import check_holiday_replacements, generate_events, load_config
from submit.github import DryRunGitHub, GitHub, GitHubError
from submit.holidays import CANTONS, holidays
from submit.integrate import IntegrationError, add_changelog_entry, add_region_to_api_test

log = logging.getLogger(__name__)

ROOT = os.environ.get("OPENERZ_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCE_TYPES = {
    "ics": "Kalender-Abo oder ICS-Datei",
    "pdf": "PDF auf der Webseite der Gemeinde",
    "html": "Webseite mit Terminen",
    "app": "App oder Online-Dienst (z.B. entsorglos, anthrazit)",
    "papier": "nicht online (Regeln beschrieben)",
    "unbekannt": "weiss nicht",
}

ROLES = {
    "einwohner": "Einwohner/in",
    "gemeinde": "Gemeindeverwaltung",
    "andere": "andere",
}

FEEDBACK_TYPES = {
    "frage": "Frage",
    "problem": "Problem",
    "feedback": "Feedback",
    "idee": "Idee",
    "sonstiges": "Sonstiges",
}

MAX_REQUEST_BYTES = 64 * 1024
MAX_PREVIEW_BYTES = 50 * 1024
MAX_PREVIEW_DAYS = 2 * 366
MAX_PREVIEW_RULES = 300
MAX_PREVIEW_EVENTS = 5000


def env_list(name, default):
    return [v.strip() for v in os.environ.get(name, default).split(",") if v.strip()]


class RateLimiter:
    """Sliding window per key (one machine, in memory: good enough to stop simple abuse)."""

    def __init__(self, limit, seconds):
        self.limit = limit
        self.seconds = seconds
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, key):
        now = time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and q[0] <= now - self.seconds:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True


def slugify(name):
    s = unicodedata.normalize("NFKD", name.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue"))
    s = s.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "gemeinde"


def one_line(value, max_len):
    return re.sub(r"\s+", " ", value or "").strip()[:max_len]


def neutralize(text):
    """
    Keep user text from pinging people, closing issues or cross-referencing other issues
    when shown in an issue (a zero-width space breaks GitHub's autolinks).
    """
    text = text.replace("@", "@\u200b")
    text = re.sub(r"#(?=\d)", "#\u200b", text)
    return re.sub(r"(?i)\bGH-(?=\d)", "GH-\u200b", text)


def quote(text):
    return "\n".join("> " + line for line in neutralize(text).splitlines()) or "> –"


def config_editable(config):
    """The rule editor can change a config if it has rules (or no data source script at all)."""
    collections = config.get("collections") or {}
    return "cache" not in config or any(collections.values())


def jsonable(value):
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [jsonable(v) for v in value]
    if isinstance(value, date):
        return value.isoformat()
    return value


ITEM_COMMENT_RE = re.compile(r"^\s*-\s*(?P<value>[^#\n]*?)\s+#\s?(?P<comment>.*)$")
LINE_COMMENT_RE = re.compile(r"^\s*#\s?(?P<comment>.*)$")


def config_comments(text):
    """
    Comments of a config: `items` maps a list item (date or rule) to its trailing comment
    (e.g. «2027-03-27 # Ersatzdatum für Karfreitag»), `notes` are the full-line comments.
    """
    items, notes = {}, []
    for line in text.splitlines():
        m = ITEM_COMMENT_RE.match(line)
        if m:
            items[m.group("value").strip().strip("'\"")] = m.group("comment").strip()
            continue
        m = LINE_COMMENT_RE.match(line)
        if m and m.group("comment").strip():
            notes.append(m.group("comment").rstrip())
    return items, notes


def diff_events(old, new):
    old_keys = Counter((e["date"], e["waste_type"], e["area"]) for e in old)
    new_keys = Counter((e["date"], e["waste_type"], e["area"]) for e in new)
    as_dicts = lambda keys: [  # noqa: E731
        {"date": d, "waste_type": t, "area": a} for (d, t, a) in sorted(keys.elements())
    ]
    return as_dicts(new_keys - old_keys), as_dicts(old_keys - new_keys)


def load_gemeinden(root):
    gemeinden = []
    known_regions = set()
    editable = {}
    configs = {}
    for config in glob.glob(os.path.join(root, "config", "regions", "*.yml")):
        with open(config, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        region = os.path.splitext(os.path.basename(config))[0]
        editable[region] = config_editable(data)
        configs[region] = data
    path = os.path.join(root, "research", "gemeinden.csv")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                gemeinden.append({
                    "name": row["gemeinde"],
                    "kanton": row["kanton"],
                    "plz": row["plz"],
                    "bfs": int(row["bfs_nr"]) if row["bfs_nr"] else None,
                    "status": row["status"] or "offen",
                    "region": row["openerz_region"] or None,
                    "quelle_url": row["quelle_url"] or None,
                    "editierbar": editable.get(row["openerz_region"], False),
                })
                if row["openerz_region"]:
                    known_regions.add(row["openerz_region"])
    # integrated regions outside of the research list (other cantons)
    for config in sorted(glob.glob(os.path.join(root, "config", "regions", "*.yml"))):
        region = os.path.splitext(os.path.basename(config))[0]
        if region not in known_regions:
            data = configs.get(region, {})
            gemeinden.append({
                "name": data.get("name") or region.replace("-", " ").title(),
                "kanton": data.get("canton") or "", "plz": "", "bfs": data.get("bfs"),
                "status": "integriert", "region": region, "quelle_url": None,
                "editierbar": editable.get(region, False),
            })
    return gemeinden


class ConfigError(Exception):
    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


def parse_config_text(text):
    if not isinstance(text, str) or not text.strip():
        raise ConfigError("Feld 'yaml' fehlt.", 400)
    if len(text.encode("utf-8")) > MAX_PREVIEW_BYTES:
        raise ConfigError("Die Konfiguration ist zu gross.", 400)
    try:
        aliases = sum(1 for t in yaml.scan(text) if isinstance(t, yaml.AliasToken))
        if aliases > 50:
            raise ConfigError("Zu viele YAML-Aliase.", 400)
        config = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ConfigError(f"Ungültiges YAML: {e}")
    if not isinstance(config, dict):
        raise ConfigError("Die Konfiguration muss ein YAML-Objekt sein.")
    return config


def _events(config):
    with tempfile.NamedTemporaryFile("w", suffix=".yml", encoding="utf-8", delete=False) as f:
        yaml.safe_dump(config, f, allow_unicode=True)
        path = f.name
    try:
        validated = load_config(path)  # schema errors before generating anything
        errors = check_holiday_replacements(validated)
        if errors:
            raise ConfigError("Fehler bei den Ersatzterminen (holiday_replacement): " + "; ".join(errors))
        events = []
        for e in generate_events(path):
            events.append({"date": e["col_date"], "waste_type": e["waste_type"], "area": e["area"]})
            if len(events) > MAX_PREVIEW_EVENTS:
                raise ConfigError("Die Regeln ergeben zu viele Termine.")
    except SchemaError as e:
        raise ConfigError(f"Die Konfiguration ist ungültig: {e}")
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        raise ConfigError(f"Fehler in den Regeln: {e}")
    finally:
        os.unlink(path)
    return sorted(events, key=lambda e: (e["date"], e["waste_type"], e["area"]))


def evaluate_config(config):
    """
    Validate a config (dict) and generate its dates.
    Returns (events, excluded): `excluded` are the dates that the rules would produce,
    but that are removed by an exclusion (e.g. a holiday), so the user can add a replacement date.
    """
    config = dict(config)
    config.setdefault("region", "vorschau")
    try:
        start = date.fromisoformat(str(config.get("start_date")))
        end = date.fromisoformat(str(config.get("end_date")))
    except ValueError:
        raise ConfigError("start_date und end_date müssen Daten im Format JJJJ-MM-TT sein.")
    if end < start or (end - start).days > MAX_PREVIEW_DAYS:
        raise ConfigError("Der Zeitraum darf höchstens zwei Jahre umfassen.")
    collections = config.get("collections")
    if not isinstance(collections, dict) or not collections:
        raise ConfigError("Die Konfiguration enthält keine Abfallarten (collections).")
    rules = sum(
        len(c.get("schedule") or []) + len(c.get("exclude") or [])
        for cs in collections.values() if isinstance(cs, list)
        for c in cs if isinstance(c, dict)
    ) + len(config.get("exclude") or [])
    if rules > MAX_PREVIEW_RULES:
        raise ConfigError("Zu viele Regeln.")

    events = _events(config)

    # the same rules without any exclusion: the difference are the excluded dates
    unexcluded = dict(config, exclude=None, collections={
        waste_type: [dict(c, exclude=None) for c in cs] if isinstance(cs, list) else cs
        for waste_type, cs in collections.items()
    })
    remaining = Counter((e["date"], e["waste_type"], e["area"]) for e in events)
    excluded = []
    for e in _events(unexcluded):
        key = (e["date"], e["waste_type"], e["area"])
        if remaining[key]:
            remaining[key] -= 1
        else:
            excluded.append(e)
    return events, excluded


REGION_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def make_github():
    repo = os.environ.get("SUBMIT_REPO", "metaodi/openerz")
    if os.environ.get("SUBMIT_DRY_RUN", "").lower() in ("1", "true", "yes"):
        return DryRunGitHub(repo, root=ROOT)
    app_id = os.environ.get("GITHUB_APP_ID")
    key = os.environ.get("GITHUB_APP_PRIVATE_KEY", "").replace("\\n", "\n")
    token = os.environ.get("SUBMIT_GITHUB_TOKEN")
    if (app_id and key) or token:
        return GitHub(repo, app_id=app_id, private_key=key or None, token=token)
    log.warning("No GitHub credentials configured: running in dry-run mode")
    return DryRunGitHub(repo, root=ROOT)


def create_app(github=None, root=ROOT, verify_captcha=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    app.json.sort_keys = False  # keep the order of SOURCE_TYPES and ROLES

    gh = github or make_github()
    allowed_origins = env_list(
        "SUBMIT_ALLOWED_ORIGINS", "https://openerz.ch,https://metaodi.ch,http://localhost:4200,http://127.0.0.1:4200"
    )
    labels = env_list("SUBMIT_LABELS", "neue-gemeinde")
    feedback_labels = env_list("SUBMIT_FEEDBACK_LABELS", "feedback")
    update_labels = env_list("SUBMIT_UPDATE_LABELS", "data-update")
    turnstile_site_key = os.environ.get("TURNSTILE_SITE_KEY", "")
    turnstile_secret = os.environ.get("TURNSTILE_SECRET_KEY", "")
    gemeinden = load_gemeinden(root)
    gemeinden_by_name = {g["name"].lower(): g for g in gemeinden}

    issue_limit = RateLimiter(int(os.environ.get("SUBMIT_ISSUES_PER_HOUR", "5")), 3600)
    preview_limit = RateLimiter(60, 60)
    pr_limit = RateLimiter(int(os.environ.get("SUBMIT_PULLS_PER_HOUR", "3")), 3600)
    base_branch = os.environ.get("SUBMIT_BASE_BRANCH", "main")

    def client_ip():
        # fly.io sets Fly-Client-IP, the connection itself comes from the proxy
        return request.headers.get("Fly-Client-IP") or request.remote_addr or "unknown"

    def check_captcha(token):
        if verify_captcha is not None:
            return verify_captcha(token)
        if not turnstile_secret:
            return True
        if not token:
            return False
        try:
            r = requests.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": turnstile_secret, "response": token, "remoteip": client_ip()},
                timeout=10,
            )
            return bool(r.json().get("success"))
        except (requests.RequestException, ValueError):
            log.exception("Turnstile verification failed")
            return False

    def error(message, status=400, field=None):
        body = {"ok": False, "error": message}
        if field:
            body["field"] = field
        return jsonify(body), status

    @app.after_request
    def cors(response):
        origin = request.headers.get("Origin")
        if origin and (origin in allowed_origins or "*" in allowed_origins):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            response.headers["Access-Control-Max-Age"] = "3600"
            response.headers["Vary"] = "Origin"
        return response

    @app.errorhandler(413)
    def too_large(_e):
        return error("Die Anfrage ist zu gross.", 413)

    @app.get("/isalive")
    def isalive():
        return "ok"

    @app.get("/config")
    def config():
        return jsonify({
            "turnstile_site_key": turnstile_site_key or None,
            "source_types": SOURCE_TYPES,
            "roles": ROLES,
            "feedback_types": FEEDBACK_TYPES,
            "dry_run": isinstance(gh, DryRunGitHub),
        })

    @app.get("/gemeinden")
    def list_gemeinden():
        response = jsonify(gemeinden)
        response.headers["Cache-Control"] = "public, max-age=3600"
        return response

    @app.post("/preview")
    def preview():
        if not preview_limit.allow(client_ip()):
            return error("Zu viele Anfragen, bitte warte einen Moment.", 429)
        data = request.get_json(silent=True) or {}
        try:
            events, excluded = evaluate_config(parse_config_text(data.get("yaml")))
        except ConfigError as e:
            return error(str(e), e.status)
        return jsonify({"ok": True, "count": len(events), "events": events, "excluded": excluded})

    @app.get("/feiertage")
    def feiertage():
        try:
            year = int(request.args.get("jahr", ""))
        except ValueError:
            return error("Parameter 'jahr' fehlt.")
        if not 2000 <= year <= 2100:
            return error("Ungültiges Jahr.")
        canton = (request.args.get("kanton") or "ZH").upper()
        if canton not in CANTONS:
            return error("Unbekannter Kanton.")
        response = jsonify(holidays(year, canton))
        response.headers["Cache-Control"] = "public, max-age=86400"
        return response

    @app.get("/regionen/<region>")
    def get_region(region):
        if not REGION_RE.match(region) or len(region) > 40:
            return error("Ungültiger Name der Region.", 404)
        try:
            text = gh.get_file(f"config/regions/{region}.yml", base_branch)
        except (GitHubError, requests.RequestException):
            log.exception("Loading the config failed")
            return error("Die Config konnte nicht geladen werden.", 502)
        if text is None:
            return error(f"Die Region «{region}» gibt es nicht.", 404)
        config = yaml.safe_load(text) or {}
        items, notes = config_comments(text)
        known = next((g for g in gemeinden if g["region"] == region), None)
        return jsonify({
            "region": region,
            "name": config.get("name") or (known["name"] if known else region),
            "editierbar": config_editable(config),
            "config": jsonable(config),
            "kommentare": items,
            "notizen": notes,
        })

    @app.post("/issue")
    def create_issue():
        form = request.form
        # honeypot: invisible field that only bots fill in; pretend everything went fine
        if form.get("website"):
            log.info("Honeypot triggered from %s", client_ip())
            return jsonify({"ok": True, "issue": None})
        if not issue_limit.allow(client_ip()):
            return error("Zu viele Meldungen in kurzer Zeit. Bitte versuche es später nochmals.", 429)
        if not check_captcha(form.get("cf-turnstile-response")):
            return error("Die Spam-Prüfung ist fehlgeschlagen. Bitte lade die Seite neu.", 400, "captcha")

        gemeinde = one_line(form.get("gemeinde"), 80)
        if len(gemeinde) < 2:
            return error("Bitte gib den Namen der Gemeinde an.", field="gemeinde")
        source_type = form.get("quelle_typ") or "unbekannt"
        if source_type not in SOURCE_TYPES:
            return error("Unbekannte Art der Quelle.", field="quelle_typ")
        source_url = one_line(form.get("quelle_url"), 500)
        if source_url and not re.match(r"^https?://[^\s/]+\.[^\s]+$", source_url):
            return error("Der Link muss mit http:// oder https:// beginnen.", field="quelle_url")
        role = form.get("rolle") or ""
        if role and role not in ROLES:
            return error("Unbekannte Rolle.", field="rolle")
        note = (form.get("bemerkung") or "").strip()[:3000]
        name = one_line(form.get("name"), 80)

        if source_type == "pdf" and not source_url:
            return error(
                "Bitte gib den Link zum PDF auf der Webseite der Gemeinde an. "
                "Ist der Kalender nicht online, wähle «Nicht online» und beschreibe die Regeln.",
                field="quelle_url",
            )
        if source_type == "papier" and len(note) < 10:
            return error(
                "Bitte beschreibe in der Bemerkung, wann welche Abfälle abgeholt werden.",
                field="bemerkung",
            )
        if not source_url and not note:
            return error(
                "Bitte gib einen Link an oder beschreibe in der Bemerkung, wo die Termine zu finden sind.",
                field="quelle_url",
            )

        known = gemeinden_by_name.get(gemeinde.lower())

        try:
            lines = [
                "_Diese Meldung wurde über das Formular auf der OpenERZ-Webseite erfasst._",
                "",
                f"**Gemeinde:** {neutralize(gemeinde)}",
                f"**Art der Quelle:** {SOURCE_TYPES[source_type]}",
                f"**Link:** {neutralize(source_url) if source_url else '–'}",
            ]
            if role:
                lines.append(f"**Gemeldet von:** {ROLES[role]}" + (f" ({neutralize(name)})" if name else ""))
            elif name:
                lines.append(f"**Gemeldet von:** {neutralize(name)}")
            lines += ["", "### Regeln" if source_type == "papier" else "### Bemerkung", "", quote(note) if note else "–", ""]
            if known:
                lines += [
                    "### Stand Recherche",
                    "",
                    f"- Status in `research/gemeinden.csv`: `{known['status']}`",
                ]
                if known["quelle_url"]:
                    lines.append(f"- Bekannte Quelle: {known['quelle_url']}")
                lines.append("")
            lines += [
                "### Nächste Schritte",
                "",
                "- [ ] Quelle prüfen (Format, Jahr, Gebiete)",
                "- [ ] `research/gemeinden.csv` nachführen",
                "- [ ] Gemeinde integrieren (Checkliste in `CLAUDE.md`)",
            ]
            issue = gh.create_issue(f"Neue Gemeinde: {gemeinde}", "\n".join(lines), labels)
        except (GitHubError, requests.RequestException):
            log.exception("Creating the issue failed")
            return error("Die Meldung konnte nicht gespeichert werden. Bitte versuche es später nochmals.", 502)

        return jsonify({"ok": True, "issue": issue, "status": known["status"] if known else None})

    @app.post("/feedback")
    def create_feedback():
        form = request.form
        if form.get("website"):
            log.info("Honeypot triggered from %s", client_ip())
            return jsonify({"ok": True, "issue": None})
        if not issue_limit.allow(client_ip()):
            return error("Zu viele Meldungen in kurzer Zeit. Bitte versuche es später nochmals.", 429)
        if not check_captcha(form.get("cf-turnstile-response")):
            return error("Die Spam-Prüfung ist fehlgeschlagen. Bitte lade die Seite neu.", 400, "captcha")

        kind = form.get("art") or ""
        if kind not in FEEDBACK_TYPES:
            return error("Bitte wähle die Art der Rückmeldung.", field="art")
        message = (form.get("nachricht") or "").strip()[:3000]
        if len(message) < 10:
            return error("Bitte schreibe etwas mehr, damit wir deine Rückmeldung verstehen.", field="nachricht")
        gemeinde = one_line(form.get("gemeinde"), 80)
        role = form.get("rolle") or ""
        if role and role not in ROLES:
            return error("Unbekannte Rolle.", field="rolle")
        name = one_line(form.get("name"), 80)
        known = gemeinden_by_name.get(gemeinde.lower()) if gemeinde else None

        try:
            lines = [
                "_Diese Rückmeldung wurde über das Formular auf der OpenERZ-Webseite erfasst._",
                "",
                f"**Art:** {FEEDBACK_TYPES[kind]}",
                f"**Gemeinde:** {neutralize(gemeinde) if gemeinde else '–'}",
            ]
            if role:
                lines.append(f"**Gemeldet von:** {ROLES[role]}" + (f" ({neutralize(name)})" if name else ""))
            elif name:
                lines.append(f"**Gemeldet von:** {neutralize(name)}")
            lines += ["", "### Nachricht", "", quote(message), ""]
            if known:
                lines += ["### Stand Recherche", "", f"- Status in `research/gemeinden.csv`: `{known['status']}`"]
                if known.get("region"):
                    lines.append(f"- Region: `{known['region']}`")
                lines.append("")
            title = FEEDBACK_TYPES[kind] + (f": {neutralize(gemeinde)}" if gemeinde else "")
            title += " – " + neutralize(one_line(message, 60))
            issue = gh.create_issue(title, "\n".join(lines), feedback_labels + [kind])
        except (GitHubError, requests.RequestException):
            log.exception("Creating the feedback issue failed")
            return error("Die Rückmeldung konnte nicht gespeichert werden. Bitte versuche es später nochmals.", 502)

        return jsonify({"ok": True, "issue": issue})

    def update_pull(region, path, gemeinde, text, config, events, excluded,
                    source_url, note, name, role, issue_nr):
        try:
            current_text = gh.get_file(path, base_branch)
        except (GitHubError, requests.RequestException):
            log.exception("Loading the config failed")
            return error("Die bestehende Config konnte nicht geladen werden.", 502)
        if current_text is None:
            return error(f"Die Region «{region}» gibt es nicht.", 404, "region")
        current = yaml.safe_load(current_text) or {}
        if not config_editable(current):
            return error("Diese Gemeinde wird automatisch aus ihrer Datenquelle geladen.", 409, "region")
        if config.get("cache") != current.get("cache"):
            return error("Die Angaben zum Cache (cache) dürfen nicht geändert werden.", 422, "yaml")
        locked = [t for t, cs in (current.get("collections") or {}).items() if not cs]
        changed = [t for t in locked if (config.get("collections") or {}).get(t, "fehlt") is not None]
        if changed:
            return error(
                "Diese Abfallarten kommen aus der Datenquelle und lassen sich nicht ändern: " + ", ".join(changed),
                422, "yaml",
            )
        try:
            old_events, _ = evaluate_config(current)
        except ConfigError:
            old_events = []
        added, removed = diff_events(old_events, events)
        if not added and not removed and text.strip() == current_text.strip():
            return error("Es gibt keine Änderungen.", 422, "yaml")
        if not pr_limit.allow(client_ip()):
            return error("Zu viele Vorschläge in kurzer Zeit. Bitte versuche es später nochmals.", 429)

        body = update_body(
            gemeinde=gemeinde, region=region, config=config, events=events, excluded=excluded,
            added=added, removed=removed, has_cache="cache" in config,
            source_url=source_url, note=note, name=name, role=role, issue_nr=issue_nr,
        )
        branch = f"community/{region}-{uuid.uuid4().hex[:6]}"
        try:
            gh.create_branch_with_files(
                branch, base_branch, {path: text.strip() + "\n"}, f"Regeln von {gemeinde} ändern (Regel-Editor)",
            )
            pull = gh.create_pull(f"Gemeinde ändern: {gemeinde} (Regel-Editor)", body, branch, base_branch,
                                  update_labels)
        except (GitHubError, requests.RequestException):
            log.exception("Creating the pull request failed")
            return error("Der Vorschlag konnte nicht gespeichert werden. Bitte versuche es später nochmals.", 502)
        return jsonify({"ok": True, "pull": pull, "count": len(events),
                        "added": len(added), "removed": len(removed)})

    @app.post("/pr")
    def create_pull():
        data = request.get_json(silent=True) or {}
        if data.get("website"):
            log.info("Honeypot triggered from %s", client_ip())
            return jsonify({"ok": True, "pull": None})
        if not preview_limit.allow(client_ip()):
            return error("Zu viele Anfragen, bitte warte einen Moment.", 429)
        if not check_captcha(data.get("captcha")):
            return error("Die Spam-Prüfung ist fehlgeschlagen. Bitte lade die Seite neu.", 400, "captcha")

        gemeinde = one_line(data.get("gemeinde") if isinstance(data.get("gemeinde"), str) else "", 80)
        if len(gemeinde) < 2:
            return error("Bitte gib den Namen der Gemeinde an.", field="gemeinde")
        source_url = one_line(data.get("quelle_url") if isinstance(data.get("quelle_url"), str) else "", 500)
        if source_url and not re.match(r"^https?://[^\s/]+\.[^\s]+$", source_url):
            return error("Der Link muss mit http:// oder https:// beginnen.", field="quelle_url")
        note = (data.get("bemerkung") if isinstance(data.get("bemerkung"), str) else "").strip()[:3000]
        if not source_url and len(note) < 10:
            return error(
                "Bitte gib den Link zur Quelle an (z.B. das PDF auf der Webseite der Gemeinde) "
                "oder beschreibe, woher die Regeln stammen.",
                field="quelle_url",
            )
        name = one_line(data.get("name") if isinstance(data.get("name"), str) else "", 80)
        role = data.get("rolle") or ""
        if role and role not in ROLES:
            return error("Unbekannte Rolle.", field="rolle")
        issue_nr = data.get("issue")
        if issue_nr not in (None, ""):
            try:
                issue_nr = int(issue_nr)
            except (TypeError, ValueError):
                return error("Die Issue-Nummer muss eine Zahl sein.", field="issue")
        else:
            issue_nr = None

        update = data.get("modus") == "aendern"
        text = data.get("yaml")
        try:
            config = parse_config_text(text)
            region = config.get("region")
            if not isinstance(region, str) or not REGION_RE.match(region) or len(region) > 40:
                raise ConfigError("Der Name der Region (region) darf nur Kleinbuchstaben, Ziffern und - enthalten.")
            if "cache" in config and not update:
                raise ConfigError("Der Regel-Editor erstellt nur Configs ohne cache.")
            if config.get("status") != "done":
                raise ConfigError("Die Config braucht status: done.")
            if not config.get("name") or not config.get("canton"):
                raise ConfigError("Die Config braucht den Namen (name) und den Kanton (canton) der Gemeinde.")
            events, excluded = evaluate_config(config)
            if not events:
                raise ConfigError("Die Regeln ergeben keine Termine.")
        except ConfigError as e:
            return error(str(e), e.status, "yaml")

        path = f"config/regions/{region}.yml"
        if update:
            return update_pull(region, path, gemeinde, text, config, events, excluded,
                               source_url, note, name, role, issue_nr)
        try:
            if gh.get_file(path, base_branch) is not None:
                return error(
                    f"Die Region «{region}» gibt es schon. Der Editor kann bisher nur neue Gemeinden erfassen.",
                    409, "region",
                )
            if not pr_limit.allow(client_ip()):
                return error("Zu viele Vorschläge in kurzer Zeit. Bitte versuche es später nochmals.", 429)
            header = [
                f"# {gemeinde}: erfasst mit dem Regel-Editor auf der OpenERZ-Webseite",
                f"# Quelle: {source_url}" if source_url else "# Quelle: siehe Pull Request",
            ]
            files = {path: "\n".join(header) + "\n" + text.strip() + "\n"}
            done, open_steps = [], []
            steps = [
                ("test/test.api.js", "Region in `test/test.api.js` ergänzt (Anzahl und Liste)",
                 lambda t: add_region_to_api_test(t, region)),
                ("CHANGELOG.md", "Eintrag im `CHANGELOG.md`",
                 lambda t: add_changelog_entry(
                     t, f"New region `{region}` ({gemeinde}) based on rules entered in the rule editor of the website")),
            ]
            for file_path, label, edit in steps:
                current = gh.get_file(file_path, base_branch)
                try:
                    if current is None:
                        raise IntegrationError(f"{file_path} nicht gefunden")
                    files[file_path] = edit(current)
                    done.append(label)
                except IntegrationError as e:
                    log.warning("Integration step skipped: %s", e)
                    open_steps.append(f"{label} – automatisch nicht möglich: {e}")

            body = pull_body(
                gemeinde=gemeinde, region=region, config=config, events=events, excluded=excluded,
                source_url=source_url, note=note, name=name, role=role, issue_nr=issue_nr,
                done=done, open_steps=open_steps,
            )
            branch = f"community/{region}-{uuid.uuid4().hex[:6]}"
            gh.create_branch_with_files(branch, base_branch, files, f"Neue Gemeinde {gemeinde} (Regel-Editor)")
            pull = gh.create_pull(f"Neue Gemeinde: {gemeinde} (Regel-Editor)", body, branch, base_branch, labels)
        except (GitHubError, requests.RequestException):
            log.exception("Creating the pull request failed")
            return error("Der Vorschlag konnte nicht gespeichert werden. Bitte versuche es später nochmals.", 502)

        return jsonify({"ok": True, "pull": pull, "count": len(events)})

    return app


def body_head(gemeinde, region, config, source_url, note, name, role, issue_nr):
    lines = [
        "_Dieser Vorschlag wurde mit dem Regel-Editor auf der OpenERZ-Webseite erfasst._",
        "",
        f"**Gemeinde:** {neutralize(gemeinde)} (Region `{region}`)",
        f"**Quelle:** {neutralize(source_url) if source_url else '–'}",
        f"**Zeitraum:** {config.get('start_date')} bis {config.get('end_date')}",
    ]
    if role or name:
        who = ROLES.get(role, "")
        if name:
            who = f"{who} ({neutralize(name)})" if who else neutralize(name)
        lines.append(f"**Erfasst von:** {who}")
    if issue_nr:
        lines.append(f"**Gehört zu:** #{issue_nr}")
    if note:
        lines += ["", "### Bemerkung", "", quote(note)]
    return lines


def event_line(e):
    return f"- {e['date']} `{e['waste_type']}`" + (f" (Gebiet `{e['area']}`)" if e["area"] else "")


def details(summary, events, limit=200):
    if not events:
        return []
    lines = ["", f"<details><summary>{summary} ({len(events)})</summary>", ""]
    lines += [event_line(e) for e in events[:limit]]
    if len(events) > limit:
        lines.append(f"- … und {len(events) - limit} weitere")
    return lines + ["", "</details>"]


def type_table(events):
    per_type = Counter(e["waste_type"] for e in events)
    return ["| Abfallart | Termine |", "|---|---|"] + [f"| `{t}` | {n} |" for t, n in sorted(per_type.items())]


def update_body(gemeinde, region, config, events, excluded, added, removed, has_cache,
                source_url, note, name, role, issue_nr):
    lines = body_head(gemeinde, region, config, source_url, note, name, role, issue_nr)
    lines += ["", "### Änderungen", "", f"{len(added)} neue und {len(removed)} entfallene Regel-Termine."]
    lines += details("Neue Termine", added)
    lines += details("Entfallene Termine", removed)
    lines += ["", "### Termine aus den Regeln", ""] + type_table(events)
    lines += details("Durch Ausnahmen (z.B. Feiertage) entfallene Termine", excluded)
    lines += ["", "### Checkliste", "", "- [ ] Regeln, Feiertage und Ersatzdaten gegen die Quelle prüfen"]
    if has_cache:
        lines.append("- [ ] Die Region hat auch Daten aus einem Skript (`cache`): keine doppelten Termine")
    lines += [
        "- [ ] Kommentare in der Config prüfen (der Editor schreibt die Datei neu)",
        "- [ ] `CHANGELOG.md` und ggf. News",
    ]
    return "\n".join(lines)


def pull_body(gemeinde, region, config, events, excluded, source_url, note, name, role, issue_nr,
              done, open_steps):
    lines = body_head(gemeinde, region, config, source_url, note, name, role, issue_nr)
    lines += ["", "### Termine", ""] + type_table(events)
    lines += details("Durch Ausnahmen (z.B. Feiertage) entfallene Termine", excluded)
    lines += ["", "### Checkliste", ""]
    lines += [f"- [x] {d}" for d in done]
    lines += [f"- [ ] {s}" for s in open_steps]
    lines += [
        "- [ ] Regeln, Feiertage und Ersatzdaten gegen die Quelle prüfen",
        "- [ ] `csv/README.md`: Regionslisten und Abschnitt zur Quelle",
        "- [ ] Tabelle der Regionstypen in `.claude/skills/jahresupdate/SKILL.md`",
        "- [ ] `research/gemeinden.csv` neu erzeugen",
        "- [ ] Stationen (`csv/<region>/<region>_stationen.csv` und `.gitignore`)",
        "- [ ] News-Beitrag",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    create_app().run(port=int(os.environ.get("PORT", "8081")), debug=True)
