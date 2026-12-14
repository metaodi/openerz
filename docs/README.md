# OpenERZ Website

Quelle der Webseite <https://metaodi.ch/openerz/>, gebaut mit [Quarto](https://quarto.org).
Diese Datei wird nicht mitgerendert.

## Struktur

| Datei / Ordner | Inhalt |
|----------------|--------|
| `_quarto.yml` | Projekt-Konfiguration: Navigation, Footer, Theme |
| `index.qmd` | Startseite: Hero, Termin-App, neueste News, Anleitung, Gemeinden, Beispiele, FAQ |
| `_app.qmd` | Markup der Termin-App, eingebunden in `index.qmd` und die Gemeindeseiten |
| `_gemeinden.py` | Erzeugt vor dem Rendern (`pre-render`) eine Seite pro Gemeinde: `gemeinde/<region>/index.qmd` (nicht in git) |
| `api.qmd` | Dokumentation des API |
| `news.qmd` | News-Übersicht (Quarto-Listing, inkl. RSS-Feed `news.xml`) |
| `news/` | News-Beiträge, ein `.qmd` pro Beitrag |
| `assets/js/app.js` | Termin-App (Filter, Liste, Kalender, Abo-Links), lädt die Daten aus dem API; auf den Gemeindeseiten mit fester Gemeinde |
| `assets/css/app.css` | Stil der Termin-App und der Startseite |
| `assets/karte/` | Karten (Schweiz, je Kanton) und Suchindex aller Gemeinden, erzeugt mit `research/build_karte.py` |
| `assets/theme.scss`, `assets/theme-dark.scss` | Farben des Quarto-Themes (hell/dunkel) |

## Gemeindeseiten

Jede Region hat eine eigene Seite `gemeinde/<region>/` (z.B. <https://metaodi.ch/openerz/gemeinde/kloten/>),
gedacht als Link von der Website der Gemeinde. Sie zeigt nur diese Gemeinde: die Termin-App ohne Gemeindesuche
(`#app-config` mit `data-region`, die Auswahl wird nicht für die Startseite gespeichert), den nächsten Termin pro
Abfallart, die Regeln in Worten, die Sammelstellen, die Quelle (`quelle_url` aus `research/gemeinden.csv`) und
einen Link zum Kopieren für die Gemeinde. Dazu kommt die Übersicht `gemeinde/index.html` mit allen Gemeindeseiten
nach Kanton (statische Links, auch für Suchmaschinen); auf der Startseite hat jeder Eintrag der Liste «Alle Gemeinden
mit Daten» einen Link «Seite →».

`_gemeinden.py` erzeugt die Seiten bei jedem `quarto render`/`quarto preview` aus `config/regions/*.yml`
(braucht `uv`). Die Regeln in Worten kommen aus `openerzpy/summary.py`: Das Muster (jeden Montag, jede zweite
Woche, erster Samstag im Monat …) wird aus den Terminen jeder Regel abgeleitet und nur verwendet, wenn es genau
diese Termine ergibt, sonst stehen die Daten da. Vergangene Regeln und Feiertage fallen weg, deshalb baut der
Workflow die Seite auch wöchentlich neu. Ausprobieren für eine Region:

```bash
uv run python -c "from openerzpy.summary import summarize; import pprint; pprint.pprint(summarize('config/regions/kloten.yml'))"
```

Alle Seiten zu rendern dauert einige Minuten. Für eine einzelne Seite: `quarto render gemeinde/kloten/index.qmd`.

## News-Beitrag schreiben

1. `news/_vorlage.qmd` kopieren nach `news/JJJJ-MM-TT-kurzer-titel.qmd`.
2. Titel, Beschreibung, Datum und Kategorie ausfüllen (`Neue Daten`, `Neue Gemeinde`, `Webseite`, `API`).
3. `draft: true` entfernen (oder auf `false` setzen), sobald der Beitrag erscheinen soll.
4. Committen und nach `main` mergen – der Beitrag erscheint auf der Startseite, unter `/news.html` und im RSS-Feed.

## Neue Gemeinde

Die Gemeinden kommen mit Namen, Beschreibung der Gebiete und Dörfern aus dem API (`/api/regions.json`),
gepflegt werden sie in den Configs `config/regions/<region>.yml`.

Auf der Karte und in der Suche erscheint eine neue Gemeinde automatisch als verfügbar, sobald das API sie
liefert und ihr Regionsname dem Gemeindenamen entspricht (z.B. `staefa` für Stäfa). Weicht der Name ab
(z.B. `stgallen`), in `research/build_karte.py` bzw. `research/build_gemeinden.py` die BFS-Nummer
eintragen und die Karten neu erzeugen:

```bash
uv run --with shapely --with requests --with pyyaml research/build_karte.py
```

Neu erzeugen ist sonst nur nötig, wenn sich Gemeindegrenzen ändern (Fusionen). Die Karte wird
selbst gehostet und braucht keinen externen Kartendienst; die Standortbestimmung läuft komplett im Browser.

## Lokal ansehen

```bash
cd docs
quarto preview
```

Gegen ein lokal laufendes API testen: `?api=http://localhost:8080` an die URL der Startseite anhängen
(nur `localhost`/`127.0.0.1` sind erlaubt).

## Deployment

Der Workflow `.github/workflows/website.yml` rendert die Seite bei jedem Push auf `main` (Änderungen in `docs/`)
und veröffentlicht sie auf GitHub Pages. Dafür muss unter *Settings → Pages → Build and deployment* als
Quelle **GitHub Actions** eingestellt sein.
