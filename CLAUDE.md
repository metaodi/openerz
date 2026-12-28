# OpenERZ

API für Abfuhrtermine (Kalender) und Sammelstellen (Stationen) von Schweizer Gemeinden,
mit Webseite unter `docs/` (Quarto). Node-API in `lib/`, Datenaufbereitung in Python (`openerzpy/`, `csv/`, `uv`).

## Daten

- Pro Region gibt es eine Config `config/regions/<region>.yml`. Aus ihnen stammt auch die Regionsliste der API.
- Die Config enthält auch die Metadaten der Region (Pflicht: `name`, `canton`, `bfs`; optional `area_label`,
  `area_type: street|zip`, `places`). API (`/api/regions.json`), Webseite, PDF-Kalender, Editor und
  `research/build_*.py` lesen sie von dort; es gibt keine separaten Listen mehr in `app.js` oder `lib/`.
- Feiertage pro Kanton stehen in `config/holidays.yml` (PDF-Kalender und Regel-Editor). Weichen die Feiertage einer
  Region vom Kanton ab (z.B. reformierte Bezirke des Aargaus ohne Fronleichnam,
  reformierte Freiburger Gemeinden wie Murten), ersetzt die Liste `holidays` der
  Region-Config (Namen aus `holidays.yml`) die des Kantons. In `exclude` (oben oder pro Sammlung) steht `holidays`
  für alle Feiertage der Region im Zeitraum, weitere Daten können dazukommen (z.B. `[holidays, 2027-10-02]`).
  Ersatztermine pro Sammlung mit `holiday_replacement` (Regel wie `next day`/`previous friday`/`none`, festes Datum,
  oder Zuordnung `default`/Feiertagsname/Feiertagsdatum, siehe `config/example.yml`); sie gelten nur für Termine, die
  auf einen ausgeschlossenen Feiertag fallen. Regeln überspringen Sonntage und Feiertage, ein festes Datum gilt immer,
  auch wenn es selbst ausgeschlossen ist (z.B. Sa 2.1. für Neujahr trotz Berchtoldstag). Einzelne Ersatzdaten können
  weiterhin explizit im `schedule` stehen.
- `generate_csvs.sh` führt zuerst `csv/<region>/<region>.py` aus (falls vorhanden).
  Danach hängt es für jede Config mit `status: done` die Termine aus den Regeln an (`generate_from_config.py`).
  Kommt eine Abfallart aus Skript **und** Regel, dürfen sich die Daten nicht überschneiden, sonst entstehen Duplikate.
- `cache/<region>.csv` enthält nur die Ausgabe des Skripts, nicht die Regeltermine.
  Bei `status: done` kopiert das Skript nur den Cache. Mit `OPENERZ_REFRESH=1` wird neu geladen.
- Regionen mit sehr vielen Gebieten (Strassen, z.B. `luzern`) cachen die Termine pro Tour (`area` = Tour) und die
  Zuordnung Gebiet -> Tour separat (`cache: areas`, `cache/<region>_areas.csv`). Das Skript schreibt dann zusätzlich
  `<region>_tours.csv` und `<region>_areas.csv`; `compare_data.py` vergleicht diese statt `<region>.csv`.
  Auf der Webseite brauchen solche Regionen `area_type: street` in der Config (Strasse muss gewählt werden).
- Stationen: `csv/<region>/<region>_stationen.csv`, Spalten
  `"region","zip","name","oil","glass","metal","textile","cans","scrap_metal","paper","cardboard","organic","pet","batteries","plastic","description"`
  (Booleans als `True`/`False`). Die Spalten ab `cans` dürfen leer sein oder fehlen: leer heisst «unbekannt» (API: `null`), `False` nur
  setzen, wenn die Quelle die Annahme ausschliesst bzw. eine vollständige Liste führt. `metal` ist der Oberbegriff: `True`, sobald `cans`
  (Alu, Dosen, Weissblech) oder `scrap_metal` (Altmetall) `True` ist. Arten: `lib/station_types.js` und `openerzpy/stations.py`.
  `export_parquet.js` liest sie für jede Region aus der Config. `csv/**/*.csv` ist gitignored, deshalb braucht
  **jede Stationen-Datei eine Ausnahme in `.gitignore`** (`!csv/<region>/<region>_stationen.csv`).
- Änderungen an `cache/` oder `config/regions/` auf `main` lösen das Deployment auf fly.io aus.
- Der Workflow `refresh_data.yml` lädt alle Skript-Regionen neu und schlägt Cache-Updates als PR vor (geplante Läufe
  machen nur das). Manuell lässt sich der Download mit `script_regions` auf einzelne Skripte beschränken (Name von
  `csv/<name>/<name>.py`, z.B. `zimmerberg`, nicht die Region `adliswil`); der PR kommt dann auf `data-update-<namen>`.
  Heikle Quellen (viele Anfragen, 429, schon einmal gesperrt) bekommen in `.github/refresh_intervals.yml` einen
  Mindestabstand in Tagen (z.B. `zeba: 30`); `refresh_schedule.py` liest den letzten erfolgreichen Job
  `Download <skript>` aus der Run-Historie und überspringt das Skript sonst. Übersteuern mit `script_regions` oder
  `ignore_intervals`. Ein solches Skript darf bei genutztem Cache (`status: done`) keine Anfrage an die Quelle machen. Nur bei manuellem Start mit `scope` `rules` oder `both`: Für Regel-Regionen (ohne `cache:`), deren
  `end_date` in weniger als 120 Tagen liegt, prüft Claude die Quellen
  (URLs in den Config-Kommentaren, `quelle_url` in `research/gemeinden.csv`) und eröffnet pro Region mit neuen Daten
  ein Issue (Label `neue-quelldaten`, `check_sources.py`, Workload Identity Federation über die
  Variablen `ANTHROPIC_FEDERATION_RULE_ID`/`ANTHROPIC_ORGANIZATION_ID`, alternativ Secret `ANTHROPIC_API_KEY`).
- Die Webseite hat pro Region eine Seite `docs/gemeinde/<region>/` (erzeugt von `docs/_gemeinden.py` als Quarto-`pre-render`,
  nicht in git) mit den Regeln in Worten aus `openerzpy/summary.py` (Muster aus den Terminen abgeleitet und geprüft).
  Das Markup der Termin-App steht in `docs/_app.qmd` (Startseite und Gemeindeseiten). Doku in `docs/README.md`.
- `submit/` ist ein eigener Python-Dienst (fly-App `openerz-submit`) für das Formular `docs/mitmachen.qmd`.
  Er erstellt Issues und für den Regel-Editor `docs/editor.qmd` Pull Requests (`community/*`). Doku in `submit/README.md`.
  PRs aus dem Editor schreiben die Config neu: Kommentare stehen danach oben in der Datei.

## Befehle

```bash
npm run lint
uv run validate_config.py
npm test                                            # gegen die Parquet-Fixtures in test/fixtures
./generate_csvs.sh && node export_parquet.js --out <dir>   # Ende-zu-Ende, danach mit DATA_DIR=<dir> abfragen
uv run generate_from_config.py -c config/regions/<r>.yml -o csv/<r>/<r>.csv --status=done
```

Ende-zu-Ende-Abfrage ohne Server: `process.env.DATA_DIR=<dir>`, `liftOff()` aus `lib/server`,
dann `server.inject({method: 'GET', url: '/api/calendar.json?region=…'})` bzw. `/api/stations.json?region=…`.

## Neue Gemeinde integrieren (Checkliste)

1. **Termine** – eine von drei Varianten:
   - **Regel-Config** (PDF/Website mit einfachen Regeln): nur `config/regions/<region>.yml`, siehe `config/example.yml`.
   - In jedem Fall die Metadaten (`name`, `canton`, `bfs`, ggf. `area_label`, `area_type`, `places`) direkt nach `region:` eintragen.
     Die BFS-Nummer steht in `research/gemeinden.csv`.
   - **Skript** `csv/<region>/<region>.py` (ICS, Open Data, i-web-Tabelle) plus Config mit `cache: calendar: cache/<region>.csv`.
     Den Cache mit `compare_data.write_cache(...)` schreiben (stabiles Format).
   - **i-web-Tabelle + Regeln** (z.B. `uetikon`, `wallisellen`, `schoefflisdorf`):
     - `openerzpy.parse_iweb.parse_abfallsammlung()` liest die Tabelle, die nur Termine ab heute enthält.
     - `cache.merge_with_cache()` übernimmt die älteren Termine aus dem Cache.
     - Kommt eine Abfallart aus Tabelle **und** Regel (z.B. Grüngut im Winter aus der Tabelle, im Sommer aus der Regel),
       muss sie in `source_types` stehen. Sonst verwirft der Merge ihre vergangenen Termine.
2. **Stationen**: `csv/<region>/<region>_stationen.csv` anlegen **und** die Ausnahme in `.gitignore` ergänzen. Quellen:
   - i-web: `/abfallorte` (Tabelle `icmsTable-abfallstandortList`, Abfallarten auf der Detailseite `/_rte/abfallstandort/<id>`);
   - sonst Sammelstellen-Seite, Abfallkalender oder Merkblatt.
   Nur Orte mit mindestens einer der Arten aufnehmen (siehe oben, neue Arten miterfassen, soweit die Quelle sie nennt),
   keine Verkaufsstellen, die nur PET oder Batterien zurücknehmen. Adresse kommt in `description`.
3. **Nachführen**:
   - Weicht der Regionsname vom Gemeindenamen ab (z.B. `altdorf-ur`, `biel`), die Karte neu erzeugen (Aufruf in
     `research/build_karte.py`), sonst bleibt die Gemeinde dort grau (`test/test.karte.js` prüft das);
   - `csv/README.md`: Regionslisten bei Calendar und Station, dazu ein Abschnitt zur Quelle;
   - `test/test.api.js`: Anzahl und sortierte Liste der Regionen;
   - `CHANGELOG.md`: unter Unreleased → Added;
   - Tabelle der Regionstypen im Skill `.claude/skills/jahresupdate/SKILL.md`;
   - `research/gemeinden.csv` neu erzeugen (`uv run research/build_gemeinden.py`, integrierte Gemeinden aller Kantone werden
     automatisch aufgenommen, die Zuordnung kommt aus `bfs` der Config).
4. **News**: Gibt es in `docs/news/` einen Entwurf (`draft: true`), diesen ergänzen statt einen neuen Beitrag anzulegen.
5. **Prüfen**:
   - Wochentage aller Regeltermine, Feiertage und Ersatzdaten gegen die Quelle abgleichen;
   - Lint, `validate_config`, `npm test`;
   - Ende-zu-Ende-Abfrage von Kalender und Stationen.

## Recherche neuer Gemeinden

- Stand und Notizen pro Gemeinde stehen in `research/gemeinden.csv`, Plattformen und Status in `research/README.md`.
  Eine erste Recherche kann Claude übernehmen: `research_sources.py` bzw. der manuelle Workflow `research_sources.yml`
  (eine Gemeinde, Kanton und/oder Bezirk, fehlende werden aus den swisstopo-Daten ergänzt; Ergebnis als PR, Notiz mit `[Claude <Datum>] … ||` am Anfang von `notizen`).
  Wann eine Gemeinde erneut geprüft werden soll, steht in `naechste_pruefung` (Datum oder leer; auch bei integrierten mit Datenlücken).
  Fällige auflisten: `uv run research_sources.py --faellig --list`.
  Der Fortschritt läuft über Issue #229, eine Checkliste pro Bezirk.
- In der Cloud-Umgebung muss jede Gemeinde-Website in der Netzwerkfreigabe stehen (pro Antrag max. 20 Hosts).
- Häufige Plattformen:
  - **i-web**: Tabellen `/abfalldaten`, `regulaeresammlungen` (Regeltexte), `/abfallorte`;
  - **GOViS**: Dienstleistungen A-Z, `/public/upload/assets/…`, Ereignis-iCalendar;
  - **entsorglos.swiss** (Bezirk Horgen, Unterengstringen): `https://<gemeinde>.entsorglos.swiss/calendar.ics`,
    oft nur als Widget (`widget.js`) auf der Gemeindeseite sichtbar; neue Gemeinden in `zimmerberg.py` ergänzen;
  - **anthrazit-App** (`m.<gemeinde>.ch`, z.B. Schlieren, Schaffhausen): ICS pro Kategorie unter `/appl/ical.php?apid=<id>`;
    das ICS enthält auch ausgefallene Feiertags-Termine, nur die HTML-Seite markiert sie (siehe `schaffhausen.py`), Server drosselt mit 429;
  - **REAL-Abfallkalender** (Kanton Luzern, `csv/real/real.py`): ICS pro Tour, Tour pro Strasse über `?gemid=&strid=`;
  - **recycling-map.ch**: Sammelstellen schweizweit (`/api/collection-points/data`, Gemeinde nur auf der Detailseite);
  - **Contao**, **eventfrog.ch**.
- GOViS-Seiten (z.B. Glattfelden) brechen Verbindungen oft ab: mit `curl --retry 8 --retry-all-errors` arbeiten.
- Domains nicht raten. `niederglatt.ch` ist Niederglatt SG (Oberuzwil), die Gemeinde im Kanton Zürich ist `niederglatt-zh.ch`.
- Mehrere Gemeinden teilen sich PLZ (z.B. 8165) oder einen gemeinsamen Kalender (Schöfflisdorf und Oberweningen).

## Stolpersteine

- `git add` mit Globs wie `csv/*/*_stationen.csv` bricht komplett ab, sobald eine passende Datei gitignored ist,
  und committet dann nichts. Pfade einzeln angeben.
- `compare_data.py --trim` normalisiert alle Caches: nicht für einzelne Regionen verwenden.
- In Regel-Configs kein `exclude` auf oberster Ebene zusammen mit `exclude` pro Sammlung voraussetzen, ohne
  `parse_config.generate_events` zu prüfen (früherer Bug, behoben in #238).
