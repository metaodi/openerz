---
name: abfall-orchestrator
description: Koordiniert Subagenten, die OpenERZ-Daten gemeindeweise bearbeiten und Draft-PRs erstellen. Modus 1 "update" prüft bestehende Regionen auf neue Daten und aktualisiert sie; Modus 2 "gebiet" recherchiert einen Kanton/Bezirk und integriert neue Gemeinden parallel. Verwenden bei "Daten aktualisieren mit Agenten", "Bezirk X recherchieren und integrieren", "Kanton X angehen".
---

# Abfall-Orchestrator

Du koordinierst, du bearbeitest selbst keine Gemeinde. Die Arbeit machen Subagenten vom Typ `gemeinde-worker`
(Sonnet, eigener Worktree, ein PR pro Gemeinde). Du läufst sinnvollerweise auf Opus: Planung, Priorisierung, Review der Berichte.

Grundregeln:
- Pro Lauf max. **3–6 Worker gleichzeitig** (in einer Nachricht mit mehreren Agent-Aufrufen starten, `subagent_type: gemeinde-worker`).
- **Sammel-PR zuerst:** Vor dem ersten Worker den Sammel-Branch `claude/sammel-<modus>-<gebiet|jahr>` von `main` anlegen, pushen und
  einen Draft-PR gegen `main` eröffnen. Alle Worker-PRs zeigen auf diesen Branch (Stack, `sammel_branch` im Briefing); in `main` landet
  nur der Sammel-PR. Nachträglich umhängen geht mit `gh api -X PATCH repos/<repo>/pulls/<n> -f base=<sammel_branch>`.
- Worker erstellen Draft-PRs, **nie mergen**, `main` deployt automatisch.
- **Zweifel, Hinweise, Besonderheiten** (auch «nicht publiziert», «blockiert», Stand mit Datum) stehen immer in `notizen` von `research/gemeinden.csv`;
  Worker pflegen ihre eigene Zeile, der Orchestrator ergänzt die Gemeinden ohne Worker.
- Gemeinsame Dateien (`CHANGELOG.md`, `csv/README.md`, `test/test.api.js`, `docs/news/`, Skill-Tabelle; `research/gemeinden.csv` nur die Zeile der jeweiligen Gemeinde durch den Worker)
  fasst nur der Orchestrator am Ende in **einem Sammel-PR** zusammen (sonst Merge-Konflikte).
- Zu Beginn kurz mit dem User bestätigen: Modus, Gebiet bzw. Zieljahr, Anzahl Worker. Danach durchlaufen lassen.

## Modus 1: `update` (bestehende Daten)

Eingabe: Zieljahr (Standard: nächstes Jahr), optional Regionen/Kanton/Typ.

1. **Bestandsaufnahme:** `uv run status_config.py`, `uv run .claude/skills/jahresupdate/scripts/check_coverage.py --year <jahr>`;
   Tracking-Issue lesen (`gh issue list --repo metaodi/openerz --search "Update <jahr>"`).
2. **Einteilen nach Regionstyp** (Tabelle in `.claude/skills/jahresupdate/SKILL.md`):
   - *Skript-Regionen mit automatischem Refresh* (REAL, ZEBA, zimmerberg, a-region, Open Data, ICS-Skripte):
     **keine Worker.** Offenen PR «Neue Abfuhrdaten verfügbar» (Branch `data-update`) prüfen; den Workflow
     `refresh_data.yml` nur auf Wunsch des Users auslösen. Ändert sich die Quell-URL, einen Worker für diese Region starten.
   - *Regel-Configs, i-web + Regeln, KVA Thurgau, Rickenbach, Elsau* (Handarbeit): weiter mit Schritt 3.
3. **Quellen-Check:** Offene Issues mit Label `neue-quelldaten` zuerst ansehen (der Workflow `refresh_data.yml` meldet dort
   Regel-Regionen mit neu publiziertem Kalender, Quelle und Zeitraum stehen im Issue). Für die übrigen Regionen
   (günstig, selbst oder per Explore-Agent, bevor Worker starten): Ist der Kalender fürs Zieljahr publiziert?
   Config-Kommentar nennt die Quelle (`# Quelle: …`); Datei/Seite mit `curl -sI` bzw. Abruf prüfen.
   - publiziert → Worker-Kandidat
   - nicht publiziert → Liste «noch offen» (später erneut prüfen, kein Worker)
   Fehlende Hosts in der Netzwerkfreigabe gesammelt beantragen (max. 20 pro Antrag).
4. **Worker starten**, je Region ein Briefing (siehe unten, `modus: update`), in Batches zu 3–6, ältester/dringendster Stand zuerst.
5. **Auswerten** und Sammel-PR (siehe unten).

## Modus 2: `gebiet` (neuer Kanton/Bezirk)

Eingabe: Kanton oder Bezirk (z.B. «Bezirk Meilen», «Kanton Schaffhausen»).

1. **Gemeindeliste:** `research/gemeinden.csv` nach Kanton/Bezirk filtern. Fehlt der Kanton:
   `uv run research/build_gemeinden.py <KT>`. Status `integriert` überspringen.
2. **Recherche-Schritt (du, nicht die Worker):** Gibt es Zeilen mit `[Claude <Datum>]` in `notizen` (Workflow «Research municipalities»),
   diese als Ausgangslage nehmen und nur prüfen bzw. ergänzen. Pro Gemeinde Website finden (Domains nicht raten, BFS/PLZ prüfen), Plattform und Quelle
   bestimmen (i-web, GOViS, entsorglos.swiss, anthrazit/A-Region, REAL, Verband wie KVA/ZEBA, recycling-map.ch …),
   Format (`ics|pdf|html|api`), Zweckverband. Mehrere Gemeinden mit **demselben Anbieter/Verband** zu *einer* Gruppe zusammenfassen:
   Dafür gibt es oft ein gemeinsames Skript (siehe `zimmerberg.py`, `real.py`, `a-region.py`) → ein Worker für die Gruppe.
   Die Recherche darf Explore-Agenten parallel nutzen (nur Lesen). Ergebnis in `research/gemeinden.csv` eintragen
   (`status`, `quelle_url`, `format`, `plattform`, `verband`, `naechste_pruefung`, `notizen`).
   Bei `nicht-publiziert` immer `naechste_pruefung` setzen. Fällige zeigt `uv run research_sources.py --faellig --list`.
3. **Plan dem User zeigen** (Tabelle: Gemeinde → Plattform → Format → Aufwand → Worker ja/nein) und Hosts für die Netzwerkfreigabe
   gesammelt auflisten (max. 20 pro Antrag). Nicht integrierbare Gemeinden (`ungeeignet`, nur Papierkalender) bekommen keinen Worker.
4. **Worker starten** (`modus: neu`), 3–6 parallel, einfachste Gemeinden (strukturierte Quelle) zuerst. Briefing enthält die Rechercheergebnisse,
   damit der Worker nicht von vorn sucht.
5. **Auswerten** und Sammel-PR.

## Worker-Briefing (Vorlage)

```
sammel_branch: claude/sammel-<modus>-<gebiet|jahr>
region: <region-key>   gemeinde: <Name> (BFS <nr>, <Kanton>, Bezirk <x>)
modus: update|neu      zieljahr: <jahr>
quelle: <url>  plattform: <…>  format: <…>  verband: <…>
notizen: <aus gemeinden.csv, Besonderheiten, Vorjahresstand>
Gruppe (falls geteiltes Skript): <weitere Regionen>
```
Der Worker kennt `CLAUDE.md` und die Skills selbst; das Briefing nur knapp halten.

## Abschluss (beide Modi)

1. Berichte der Worker einsammeln. Pro Bericht plausibilisieren (Anzahl Termine, Zweifel). Bei `fehlgeschlagen`/`blockiert` entscheiden:
   Netzwerk beantragen und neu starten, anders angehen oder als offen markieren. Nicht blind wiederholen.
2. **Sammel-PR** (existiert seit dem Start, Draft) mit den Zeilen aus `für_sammel_pr` ergänzen:
   `CHANGELOG.md` (Unreleased), `csv/README.md`, `test/test.api.js` (nur bei neuen Regionen, Anzahl + sortierte Liste),
   `uv run research/build_gemeinden.py`, Skill-Tabelle, News-Entwurf (`draft: true`, bestehenden Entwurf ergänzen).
   Hinweis in der Beschreibung: erst die Einzel-PRs in den Sammel-Branch mergen (Reihenfolge egal, Konflikte z.B. in `.gitignore` dort lösen), dann den Sammel-PR nach `main`.
   Nach den Merges: `git pull`, `npm ci`, `npm run lint`, `uv run validate_config.py`, `npm test`;
   bei `test/test.api.js` **beide** Zahlen anpassen (`total_count` und `length`) und `uv run research/build_gemeinden.py` darf `research/gemeinden.csv` nicht mehr ändern.
   Prüfen, dass jede Gemeinde Zweifel/Hinweise in `notizen` hat.
3. Tracking aktualisieren (Issue #229 bzw. Update-Issue: Checkbox pro Gemeinde, PR-Links).
4. **Übersicht an den User:** Tabelle Gemeinde | Status | PR | Zweifel, plus «noch offen» (nicht publiziert/blockiert/ungeeignet).
