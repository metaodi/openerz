"""
OpenERZ submit service: accepts suggestions for new municipalities from the website.

Endpoints:
  GET  /isalive    health check
  GET  /config     settings the website needs (captcha site key, upload limit)
  GET  /gemeinden  known municipalities and their status (from research/gemeinden.csv)
  POST /preview    validate a region config (YAML) and return the generated dates
  POST /issue      create a GitHub issue for a new municipality (optionally with a PDF)

The service never merges anything: it only creates issues (and stores uploaded PDFs on a
separate branch that is never merged). See submit/README.md for the configuration.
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
from collections import defaultdict, deque
from datetime import date, datetime, timezone

import requests
import yaml
from flask import Flask, jsonify, request
from schema import SchemaError

from openerzpy.parse.parse_config import generate_events, load_config
from submit.github import DryRunGitHub, GitHub, GitHubError

log = logging.getLogger(__name__)

ROOT = os.environ.get("OPENERZ_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCE_TYPES = {
    "ics": "Kalender-Abo oder ICS-Datei",
    "pdf": "PDF (Abfallkalender, Merkblatt)",
    "html": "Webseite mit Terminen",
    "app": "App oder Online-Dienst (z.B. entsorglos, anthrazit)",
    "unbekannt": "weiss nicht",
}

ROLES = {
    "einwohner": "Einwohner/in",
    "gemeinde": "Gemeindeverwaltung",
    "andere": "andere",
}

MAX_PDF_BYTES = 10 * 1024 * 1024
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
    """Keep user text from pinging people or closing issues when shown in an issue."""
    text = text.replace("@", "@​")
    return re.sub(r"(?i)\b(close[sd]?|fix(e[sd])?|resolve[sd]?)(\s+#)", r"\1​\3", text)


def quote(text):
    return "\n".join("> " + line for line in neutralize(text).splitlines()) or "> –"


def load_gemeinden(root):
    gemeinden = []
    known_regions = set()
    path = os.path.join(root, "research", "gemeinden.csv")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                gemeinden.append({
                    "name": row["gemeinde"],
                    "kanton": row["kanton"],
                    "plz": row["plz"],
                    "status": row["status"] or "offen",
                    "region": row["openerz_region"] or None,
                    "quelle_url": row["quelle_url"] or None,
                })
                if row["openerz_region"]:
                    known_regions.add(row["openerz_region"])
    # integrated regions outside of the research list (other cantons)
    for config in sorted(glob.glob(os.path.join(root, "config", "regions", "*.yml"))):
        region = os.path.splitext(os.path.basename(config))[0]
        if region not in known_regions:
            gemeinden.append({
                "name": region.replace("-", " ").title(), "kanton": "", "plz": "",
                "status": "integriert", "region": region, "quelle_url": None,
            })
    return gemeinden


def make_github():
    repo = os.environ.get("SUBMIT_REPO", "metaodi/openerz")
    if os.environ.get("SUBMIT_DRY_RUN", "").lower() in ("1", "true", "yes"):
        return DryRunGitHub(repo)
    app_id = os.environ.get("GITHUB_APP_ID")
    key = os.environ.get("GITHUB_APP_PRIVATE_KEY", "").replace("\\n", "\n")
    token = os.environ.get("SUBMIT_GITHUB_TOKEN")
    if (app_id and key) or token:
        return GitHub(repo, app_id=app_id, private_key=key or None, token=token)
    log.warning("No GitHub credentials configured: running in dry-run mode")
    return DryRunGitHub(repo)


def create_app(github=None, root=ROOT, verify_captcha=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_PDF_BYTES + 512 * 1024
    app.json.sort_keys = False  # keep the order of SOURCE_TYPES and ROLES

    gh = github or make_github()
    allowed_origins = env_list(
        "SUBMIT_ALLOWED_ORIGINS", "https://metaodi.ch,http://localhost:4200,http://127.0.0.1:4200"
    )
    labels = env_list("SUBMIT_LABELS", "neue Gemeinde")
    upload_branch = os.environ.get("SUBMIT_UPLOAD_BRANCH", "community-uploads")
    turnstile_site_key = os.environ.get("TURNSTILE_SITE_KEY", "")
    turnstile_secret = os.environ.get("TURNSTILE_SECRET_KEY", "")
    gemeinden = load_gemeinden(root)
    gemeinden_by_name = {g["name"].lower(): g for g in gemeinden}

    issue_limit = RateLimiter(int(os.environ.get("SUBMIT_ISSUES_PER_HOUR", "5")), 3600)
    preview_limit = RateLimiter(60, 60)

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
        return error(f"Die Datei ist zu gross (max. {MAX_PDF_BYTES // (1024 * 1024)} MB).", 413, "pdf")

    @app.get("/isalive")
    def isalive():
        return "ok"

    @app.get("/config")
    def config():
        return jsonify({
            "turnstile_site_key": turnstile_site_key or None,
            "max_pdf_mb": MAX_PDF_BYTES // (1024 * 1024),
            "source_types": SOURCE_TYPES,
            "roles": ROLES,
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
        text = data.get("yaml")
        if not isinstance(text, str) or not text.strip():
            return error("Feld 'yaml' fehlt.")
        if len(text.encode("utf-8")) > MAX_PREVIEW_BYTES:
            return error("Die Konfiguration ist zu gross.")
        try:
            aliases = sum(1 for t in yaml.scan(text) if isinstance(t, yaml.AliasToken))
            if aliases > 50:
                return error("Zu viele YAML-Aliase.")
            config = yaml.safe_load(text)
        except yaml.YAMLError as e:
            return error(f"Ungültiges YAML: {e}", 422)
        if not isinstance(config, dict):
            return error("Die Konfiguration muss ein YAML-Objekt sein.", 422)

        config.setdefault("region", "vorschau")
        try:
            start = date.fromisoformat(str(config.get("start_date")))
            end = date.fromisoformat(str(config.get("end_date")))
        except ValueError:
            return error("start_date und end_date müssen Daten im Format JJJJ-MM-TT sein.", 422)
        if end < start or (end - start).days > MAX_PREVIEW_DAYS:
            return error("Der Zeitraum darf höchstens zwei Jahre umfassen.", 422)
        rules = sum(
            len(c.get("schedule") or []) + len(c.get("exclude") or [])
            for cs in (config.get("collections") or {}).values() if isinstance(cs, list)
            for c in cs if isinstance(c, dict)
        ) + len(config.get("exclude") or [])
        if rules > MAX_PREVIEW_RULES:
            return error("Zu viele Regeln.", 422)

        with tempfile.NamedTemporaryFile("w", suffix=".yml", encoding="utf-8", delete=False) as f:
            yaml.safe_dump(config, f, allow_unicode=True)
            path = f.name
        try:
            load_config(path)  # schema errors before generating anything
            events = []
            for e in generate_events(path):
                events.append({"date": e["col_date"], "waste_type": e["waste_type"], "area": e["area"]})
                if len(events) > MAX_PREVIEW_EVENTS:
                    return error("Die Regeln ergeben zu viele Termine.", 422)
        except SchemaError as e:
            return error(f"Die Konfiguration ist ungültig: {e}", 422)
        except (ValueError, TypeError, KeyError) as e:
            return error(f"Fehler in den Regeln: {e}", 422)
        finally:
            os.unlink(path)
        events.sort(key=lambda e: (e["date"], e["waste_type"], e["area"]))
        return jsonify({"ok": True, "count": len(events), "events": events})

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

        pdf = request.files.get("pdf")
        pdf_bytes = None
        if pdf and pdf.filename:
            pdf_bytes = pdf.read(MAX_PDF_BYTES + 1)
            if len(pdf_bytes) > MAX_PDF_BYTES:
                return too_large(None)
            if not pdf_bytes.startswith(b"%PDF-"):
                return error("Die Datei ist kein PDF.", field="pdf")

        if not source_url and not pdf_bytes and not note:
            return error(
                "Bitte gib einen Link oder ein PDF an, oder beschreibe in der Bemerkung, wo die Termine zu finden sind.",
                field="quelle_url",
            )

        known = gemeinden_by_name.get(gemeinde.lower())
        slug = known["region"] if known and known["region"] else slugify(gemeinde)

        pdf_url = None
        try:
            if pdf_bytes:
                today = datetime.now(timezone.utc).date().isoformat()
                path = f"quellen/{slug}/{today}-{uuid.uuid4().hex[:8]}.pdf"
                gh.ensure_orphan_branch(upload_branch, (
                    "# Hochgeladene Quellen\n\n"
                    "PDFs, die über das Formular auf der OpenERZ-Webseite hochgeladen wurden.\n"
                    "Dieser Branch wird nie gemergt.\n"
                ))
                pdf_url = gh.upload_file(upload_branch, path, pdf_bytes, f"Quelle für {gemeinde} hochladen")

            lines = [
                "_Diese Meldung wurde über das Formular auf der OpenERZ-Webseite erfasst._",
                "",
                f"**Gemeinde:** {neutralize(gemeinde)}",
                f"**Art der Quelle:** {SOURCE_TYPES[source_type]}",
                f"**Link:** {neutralize(source_url) if source_url else '–'}",
            ]
            if pdf_url:
                lines.append(f"**PDF:** [{os.path.basename(pdf_url)}]({pdf_url})")
            if role:
                lines.append(f"**Gemeldet von:** {ROLES[role]}" + (f" ({neutralize(name)})" if name else ""))
            elif name:
                lines.append(f"**Gemeldet von:** {neutralize(name)}")
            lines += ["", "### Bemerkung", "", quote(note) if note else "–", ""]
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

    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    create_app().run(port=int(os.environ.get("PORT", "8081")), debug=True)
