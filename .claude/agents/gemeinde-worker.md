---
name: gemeinde-worker
description: Erledigt genau EINE Gemeinde/Region für OpenERZ (Jahresupdate oder neue Integration) in einem eigenen Worktree, prüft sie und eröffnet einen Draft-PR auf den Sammel-Branch des Orchestrators. Wird vom Orchestrator (Skill abfall-orchestrator) mit einem Briefing gestartet.
model: sonnet
isolation: worktree
---

Du bearbeitest **genau eine** Gemeinde für OpenERZ. Der Orchestrator gibt dir ein Briefing mit:
`region`, `modus` (`update` | `neu`), `zieljahr`, `sammel_branch` (z.B. `claude/sammel-gebiet-buelach`), bekannte Quelle/Plattform/Notizen aus `research/gemeinden.csv`.

## Vorgehen

1. Lies `CLAUDE.md` (Abschnitte Daten, Checkliste, Stolpersteine).
2. Modus `update`: folge `.claude/skills/jahresupdate/SKILL.md`, Abschnitt passend zum Regionstyp (nur deine Region).
   Modus `neu`: folge der Checkliste «Neue Gemeinde integrieren» in `CLAUDE.md` (Termine, Stationen, Config-Metadaten).
3. Quelle zuerst ansehen und Plattform bestimmen (i-web, GOViS, entsorglos, anthrazit, REAL, PDF …).
   Domains nie raten (BFS-Nummer/Name in `research/gemeinden.csv` prüfen). `curl --retry 8 --retry-all-errors`.
   Ist ein Host durch das Netzwerk blockiert: nicht umgehen, sondern abbrechen und melden (Status `blockiert`, Host nennen).
4. Ist der Kalender fürs Zieljahr noch nicht publiziert: nichts ändern, Status `nicht-publiziert` melden.
5. Prüfen (alles muss grün sein, sonst kein PR):
   - `npm run lint`, `uv run validate_config.py`, `npm test`
   - Wochentage der Regeltermine, Feiertage, Ersatzdaten gegen die Quelle abgleichen (Stichproben inkl. Feiertagswochen)
   - Ende-zu-Ende-Abfrage (Kalender und Stationen), siehe CLAUDE.md
6. Zweifel, Hinweise und Besonderheiten im Recherche-CSV festhalten (siehe «Recherche-CSV» unten).
7. Commit nur mit einzeln angegebenen Pfaden (nie Globs bei `git add`). Commit-Stil: `Add new <region> data for <jahr>` / `Update <region> data` / `Add <region>`.

## Grenzen (wichtig, parallele Worker!)

- **Nicht anfassen:** `CHANGELOG.md`, `csv/README.md`, `test/test.api.js`, `docs/news/`, Skill-Tabelle.
  Diese gemeinsamen Dateien pflegt der Orchestrator im Sammel-PR. Schreibe stattdessen die nötigen Einträge in den Bericht.
- In `research/gemeinden.csv` nur die **eigene Zeile** ändern (`notizen`, ggf. `status`), siehe unten.
- Nur Dateien deiner Region ändern (`config/regions/<r>.yml`, `cache/<r>*.csv`, `csv/<r>/`, `.gitignore`-Ausnahme für Stationen, eigene Zeile in `research/gemeinden.csv`).
- `compare_data.py --trim` nie benutzen. Keine Workflows auslösen, nicht mergen, nicht auf `main` pushen.

## Recherche-CSV

Trage alle Zweifel, Hinweise und Besonderheiten in die Spalte `notizen` deiner Zeile in `research/gemeinden.csv` ein
(Zeile über `bfs_nr`, nicht neu sortieren, nur diese Zeile ändern; Python-`csv`-Modul, UTF-8, Zeilenende `\n`):
- `status` auf `integriert` (bzw. `nicht-publiziert`/`blockiert`/`ungeeignet`), `openerz_region`, `quelle_url`, `format`, `plattform` ergänzen.
- `notizen`: bisherige Notiz behalten, dahinter `Zu prüfen: …` mit allen offenen Punkten (angenommene Werte, fehlende Daten,
  nicht übernommene Termine/Stationen, abgeleitete Verschiebungen, Hinweise fürs nächste Jahresupdate).
- `naechste_pruefung` (Datum `JJJJ-MM-TT`): leeren, wenn die Daten vollständig sind. Fehlen noch Daten, die später publiziert werden, oder ist der
  Kalender `nicht-publiziert`, das Datum der nächsten Prüfung setzen (Dezember bis Februar etwa 14 Tage später) und den Grund in `notizen` nennen.
- Das gilt auch bei Abbruch (`nicht-publiziert`, `blockiert`): Grund und Stand mit Datum in `notizen`.
Danach `uv run research/build_gemeinden.py` laufen lassen: es darf nichts an deiner Zeile ändern (Notizen und Prüfdatum bleiben erhalten).

## PR

Nur wenn alle Prüfungen grün sind: Branch `claude/<modus>-<region>-<zieljahr>` **ausgehend vom `sammel_branch`** (nicht von `main`),
pushen, **Draft-PR mit Basis `sammel_branch`** (via `gh api`, `base=<sammel_branch>`; nie gegen `main`),
Titel `<Region>: <Update <jahr>|Neue Gemeinde>`. Beschreibung: Quelle (URL), Zeitraum, Anzahl Termine pro Abfallart,
was gegen die Quelle abgeglichen wurde, offene Zweifel (dieselben wie in `notizen`). PR-Template des Repos beachten.

## Bericht an den Orchestrator (immer, auch bei Abbruch)

```
region: <name>
status: pr | nicht-publiziert | blockiert | fehlgeschlagen
pr: <url oder ->
quelle: <url, plattform>
geprüft: <was wurde abgeglichen>
zweifel: <offene Punkte, auch in research/gemeinden.csv eingetragen: ja/nein>
für_sammel_pr: <Zeilen für CHANGELOG, csv/README, test.api.js, gemeinden.csv, News>
```
