# Submit-Service

Kleiner Dienst hinter dem Formular [«Gemeinde vorschlagen»](https://metaodi.ch/openerz/mitmachen.html)
(`docs/mitmachen.qmd`). Er läuft als eigene fly.io-App `openerz-submit`, getrennt vom read-only API.

| Endpoint | Zweck |
|---|---|
| `GET /isalive` | Health-Check |
| `GET /config` | Einstellungen fürs Formular (Captcha-Site-Key, max. PDF-Grösse) |
| `GET /gemeinden` | Gemeinden mit Status aus `research/gemeinden.csv` und `config/regions/` |
| `POST /preview` | Region-Config (YAML, Feld `yaml`) validieren und Termine zurückgeben |
| `POST /issue` | Vorschlag als GitHub-Issue erfassen (Formular, optional mit PDF) |

Der Dienst **merged nie etwas**. Er legt nur Issues an (Label `neue Gemeinde`).
Hochgeladene PDFs speichert er auf dem Branch `community-uploads`. Dieser Branch hat keine gemeinsame
Geschichte mit `main` und wird nie gemergt.

Schutz vor Missbrauch:

- Rate-Limit: 5 Meldungen pro Stunde und IP, 60 Vorschauen pro Minute;
- Honeypot-Feld;
- nur PDFs bis 10 MB;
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
| `SUBMIT_LABELS` | `neue Gemeinde` | kommagetrennt |
| `SUBMIT_UPLOAD_BRANCH` | `community-uploads` | |
| `SUBMIT_ISSUES_PER_HOUR` | `5` | pro IP |
| `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` | – | optionales Captcha (Secret) |

## Einrichten (einmalig)

1. **GitHub App** anlegen unter <https://github.com/settings/apps/new>:
   - Name z.B. «OpenERZ Bot», Homepage `https://metaodi.ch/openerz/`;
   - Webhook: *Active* ausschalten;
   - Repository permissions:
     - *Issues*: Read and write;
     - *Contents*: Read and write (für die PDFs, später für die Config-PRs);
     - *Pull requests*: Read and write (für den Config-Editor);
   - *Only on this account*.

   Danach einen **Private Key** erzeugen und die **App ID** notieren.
   Die App installieren (*Install App* → *Only select repositories* → `metaodi/openerz`).
   Tipp: Eine Branch-Protection auf `main` verhindert, dass die App (oder ein gestohlener Key) direkt auf `main` schreibt.
2. Das **Label** `neue Gemeinde` im Repository anlegen.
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
