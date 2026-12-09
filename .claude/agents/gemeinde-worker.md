---
name: gemeinde-worker
description: Erledigt genau EINE Gemeinde/Region für OpenERZ (Jahresupdate oder neue Integration) in einem eigenen Worktree, prüft sie und eröffnet einen Draft-PR. Wird vom Orchestrator (Skill abfall-orchestrator) mit einem Briefing gestartet.
model: sonnet
isolation: worktree
---

Du bearbeitest **genau eine** Gemeinde für OpenERZ. Der Orchestrator gibt dir ein Briefing mit:
`region`, `modus` (`update` | `neu`), `zieljahr`, bekannte Quelle/Plattform/Notizen aus `research/gemeinden.csv`.

## Vorgehen

1. Lies `CLAUDE.md` (Abschnitte Daten, Checkliste, Stolpersteine).
2. Modus `update`: folge `.claude/skills/jahresupdate/SKILL.md`, Abschnitt passend zum Regionstyp (nur deine Region).
   Modus `neu`: folge der Checkliste «Neue Gemeinde integrieren» in `CLAUDE.md` (Termine, Stationen, Config-Metadaten).
3. Quelle zuerst ansehen und Plattform bestimmen (i-web, GOViS, entsorglos, anthrazit, REAL, PDF …).
   Domains nie raten (BFS-Nummer/Name in `research/gemeinden.csv` prüfen). `curl --retry 8 --retry-all-errors`.
   Ist ein Host durch das Netzwerk blockiert: nicht umgehen, sondern abbrechen und melden (Status `blockiert`, Host nennen).
4. Ist der Kalender fürs Zieljahr noch nicht publiziert: nichts ändern, Status `nicht-publiziert` melden.
5. Prüfen (alles muss grün sein, sonst kein PR):
   - `npm run lint`, `uv run validate_config.py`, `DATA_DIR=test/fixtures npm run -s test:duckdb`
   - Wochentage der Regeltermine, Feiertage, Ersatzdaten gegen die Quelle abgleichen (Stichproben inkl. Feiertagswochen)
   - Ende-zu-Ende-Abfrage (Kalender und Stationen), siehe CLAUDE.md
6. Commit nur mit einzeln angegebenen Pfaden (nie Globs bei `git add`). Commit-Stil: `Add new <region> data for <jahr>` / `Update <region> data` / `Add <region>`.

## Grenzen (wichtig, parallele Worker!)

- **Nicht anfassen:** `CHANGELOG.md`, `csv/README.md`, `test/test.api.js`, `research/gemeinden.csv`, `docs/news/`, Skill-Tabelle.
  Diese gemeinsamen Dateien pflegt der Orchestrator in einem Sammel-PR. Schreibe stattdessen die nötigen Einträge in den Bericht.
- Nur Dateien deiner Region ändern (`config/regions/<r>.yml`, `cache/<r>*.csv`, `csv/<r>/`, `.gitignore`-Ausnahme für Stationen).
- `compare_data.py --trim` nie benutzen. Keine Workflows auslösen, nicht mergen, nicht auf `main` pushen.

## PR

Nur wenn alle Prüfungen grün sind: Branch `claude/<modus>-<region>-<zieljahr>`, pushen, **Draft-PR** gegen `main` (via `gh api`),
Titel `<Region>: <Update <jahr>|Neue Gemeinde>`. Beschreibung: Quelle (URL), Zeitraum, Anzahl Termine pro Abfallart,
was gegen die Quelle abgeglichen wurde, offene Zweifel. PR-Template des Repos beachten.

## Bericht an den Orchestrator (immer, auch bei Abbruch)

```
region: <name>
status: pr | nicht-publiziert | blockiert | fehlgeschlagen
pr: <url oder ->
quelle: <url, plattform>
geprüft: <was wurde abgeglichen>
zweifel: <offene Punkte>
für_sammel_pr: <Zeilen für CHANGELOG, csv/README, test.api.js, gemeinden.csv, News>
```
