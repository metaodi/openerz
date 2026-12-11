# Submit-Service

Kleiner Dienst hinter der Seite [«Gemeinde hinzufügen/ändern»](https://metaodi.ch/openerz/mitmachen.html)
(`docs/mitmachen.qmd`) und dem [Regel-Editor](https://metaodi.ch/openerz/editor.html) (`docs/editor.qmd`). Er läuft als eigene fly.io-App `openerz-submit`, getrennt vom read-only API.

| Endpoint | Zweck |
|---|---|
| `GET /isalive` | Health-Check |
| `GET /config` | Einstellungen fürs Formular (Captcha-Site-Key, Arten der Quelle) |
| `GET /gemeinden` | Gemeinden mit Status aus `research/gemeinden.csv` und `config/regions/` |
| `POST /preview` | Region-Config (YAML, Feld `yaml`) validieren, Termine und durch Ausnahmen entfallene Termine zurückgeben |
| `POST /issue` | Vorschlag als GitHub-Issue erfassen (Formular) |
| `POST /feedback` | allgemeine Rückmeldung (Frage, Problem, Feedback, Idee) als GitHub-Issue erfassen (`docs/feedback.qmd`), Gemeinde optional |
| `GET /feiertage?jahr=2027&kanton=ZH` | Feiertage für den Regel-Editor aus `config/holidays.yml` (`default`: im Kanton vorausgewählt) |
| `GET /regionen/<region>` | aktuelle Config einer Region von GitHub (`main`), mit Kommentaren, für den Regel-Editor |
| `POST /pr` | Pull Request aus dem Regel-Editor: neue Region (`modus: neu`) oder geänderte Regeln (`modus: aendern`) |

Der Dienst **merged nie etwas**. Er legt nur Issues und Pull Requests an:

- Issues aus dem Formular, mit dem Label `neue-gemeinde`;
- PRs aus dem Regel-Editor auf Branches `community/<region>-<id>`:
  - eine neue Region bekommt die Config und die mechanischen Schritte der Checkliste
    (`test/test.api.js`, `CHANGELOG.md`), Label `neue-gemeinde`. Name, Kanton, BFS-Nummer und Gebiete
    stehen in der Config selbst (`name`, `canton`, `bfs`, `area_label`);
  - eine Änderung ersetzt nur die Config (Label `data-update`). Abfallarten aus der Datenquelle (`~`) und `cache`
    lassen sich nicht ändern, reine Skript-Regionen gar nicht. Der PR listet neue und entfallene Termine auf.
Dateien lassen sich bewusst nicht hochladen: Ein PDF-Kalender muss auf der Webseite der Gemeinde verlinkt sein.
Ist der Kalender nicht online, beschreibt man im Formular die Regeln (später im Config-Editor).

Schutz vor Missbrauch:

- Rate-Limit pro IP: 5 Meldungen und 3 Pull Requests pro Stunde, 60 Vorschauen pro Minute;
- Honeypot-Feld;
- Anfragen max. 64 KB;
- CORS nur für `SUBMIT_ALLOWED_ORIGINS`;
- optional Cloudflare Turnstile als Captcha.

## Lokal starten

```bash
uv sync --all-extras
SUBMIT_DRY_RUN=1 uv run python -m submit.app          # http://localhost:8081, schreibt nichts auf GitHub
quarto preview docs --port 4200                          # Formular unter /mitmachen.html
```

Unter `localhost` verwendet das Formular automatisch `http://localhost:8081`. Sonst lässt sich der Dienst mit
`?submit_api=<url>` überschreiben.

Tests: `uv run python -m unittest discover -s test/python`

## Konfiguration

| Variable | Default | |
|---|---|---|
| `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY` | – | GitHub App (Secret), siehe unten |
| `SUBMIT_GITHUB_TOKEN` | – | statt der App ein Token (nur zum Testen) |
| `SUBMIT_DRY_RUN` | – | `1`: nichts schreiben, nur loggen (automatisch ohne Zugangsdaten) |
| `SUBMIT_REPO` | `metaodi/openerz` | |
| `SUBMIT_ALLOWED_ORIGINS` | `https://metaodi.ch` + localhost | kommagetrennt |
| `SUBMIT_LABELS` | `neue-gemeinde` | Labels neuer Gemeinden (Issues und PRs), kommagetrennt |
| `SUBMIT_FEEDBACK_LABELS` | `feedback` | Labels der Rückmeldungen (dazu ein Label pro Art: `frage`, `problem`, …) |
| `SUBMIT_UPDATE_LABELS` | `data-update` | Labels von PRs, die eine Region ändern |
| `SUBMIT_BASE_BRANCH` | `main` | |
| `SUBMIT_PULLS_PER_HOUR` | `3` | pro IP |
| `SUBMIT_ISSUES_PER_HOUR` | `5` | pro IP |
| `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` | – | optionales Captcha (Secret) |

## Einrichten (einmalig)

1. **GitHub App** anlegen unter <https://github.com/settings/apps/new>:
   - Name z.B. «OpenERZ Bot», Homepage `https://metaodi.ch/openerz/`;
   - Webhook: *Active* ausschalten;
   - Repository permissions:
     - *Issues*: Read and write (Formular, Labels);
     - *Contents*: Read and write (Branch mit der Config für den Regel-Editor);
     - *Pull requests*: Read and write (PR aus dem Regel-Editor);
   - *Only on this account*.

   Danach einen **Private Key** erzeugen und die **App ID** notieren.
   Die App installieren (*Install App* → *Only select repositories* → `metaodi/openerz`).
2. Das **Label** `neue-gemeinde` muss im Repository existieren (ist bereits angelegt).
3. **fly-App** anlegen und Secrets setzen:

   ```bash
   flyctl apps create openerz-submit
   flyctl secrets set --app openerz-submit GITHUB_APP_ID=123456 GITHUB_APP_PRIVATE_KEY="$(cat openerz-bot.private-key.pem)"
   ```
4. **Deploy-Token** für GitHub Actions erstellen und als Repository-Secret `FLY_API_TOKEN_SUBMIT` speichern:

   ```bash
   flyctl tokens create deploy -a openerz-submit
   ```

   Danach deployt `.github/workflows/deploy_submit.yml` bei jeder Änderung auf `main`.
   Manuell geht es vom Repository-Root aus:

   ```bash
   flyctl deploy . --config submit/fly.toml --dockerfile submit/Dockerfile --ignorefile submit/Dockerfile.dockerignore --ha=false
   ```
5. Optional ein **Captcha**: Cloudflare Turnstile anlegen und `TURNSTILE_SITE_KEY` und `TURNSTILE_SECRET_KEY`
   als Secrets setzen. Ohne diese Werte zeigt das Formular kein Captcha. Turnstile lädt ein Skript von
   Cloudflare. Das sollte dann auf der Seite erwähnt werden, weil OpenERZ «ohne Tracking» verspricht.

Die Formular-Seite erwartet den Dienst unter `https://openerz-submit.fly.dev`, siehe `data-api` in `docs/mitmachen.qmd`.
Ist er nicht erreichbar, verlinkt das Formular auf die GitHub-Issue-Vorlage `.github/ISSUE_TEMPLATE/neue-gemeinde.yml`.
